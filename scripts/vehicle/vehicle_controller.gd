extends VehicleBody3D

@export var max_rpm: float = 8000.0
@export var idle_rpm: float = 900.0
@export var rpm_rise_rate: float = 5200.0
@export var rpm_fall_rate: float = 3200.0
@export var automatic_shift_up_rpm: float = 6500.0
@export var automatic_shift_down_rpm: float = 2200.0
@export_enum("X7 Base", "X7 Sport") var vehicle_profile_id: int = 0
const WATTS_PER_HP := 745.699872
const AIR_DENSITY_KG_M3 := 1.225
@export var steering_limit: float = 0.42
@export var steering_speed: float = 2.5

@onready var follow_camera: Camera3D = get_parent().get_node("Camera3D")
@onready var side_camera: Camera3D = get_parent().get_node("SideCamera3D")
@onready var status_label: Label = get_parent().get_node("HUD/StatusPanel/StatusLabel")
@onready var rpm_label: Label = get_parent().get_node("HUD/DashboardPanel/DashboardContent/RpmLabel")
@onready var gear_label: Label = get_parent().get_node("HUD/DashboardPanel/DashboardContent/GearLabel")
@onready var mode_label: Label = get_parent().get_node("HUD/DashboardPanel/DashboardContent/ModeLabel")
@onready var rpm_bar: ProgressBar = get_parent().get_node("HUD/DashboardPanel/DashboardContent/RpmBar")
@onready var curve_chart = get_parent().get_node("HUD/OutputCurveChart")
@onready var drivetrain_label: Label = get_parent().get_node("HUD/DrivetrainPanel/DrivetrainLabel")
@onready var front_left: VehicleWheel3D = $wheelFrontLeft
@onready var front_right: VehicleWheel3D = $wheelFrontRight
@onready var rear_left: VehicleWheel3D = $wheelRearLeft
@onready var rear_right: VehicleWheel3D = $wheelRearRight

var camera_relative_transform: Transform3D
var side_camera_relative_transform: Transform3D
var side_view_active := false
var engine_rpm := 900.0
var current_gear := 1
var automatic_gears := true
var gear_ratios: PackedFloat64Array
var current_steering := 0.0
var engine_torque_nm := 0.0
var wheel_torque_nm := 0.0
var air_drag_n := 0.0
var previous_velocity := Vector3.ZERO
var net_force_n := 0.0
var active_profile: VehicleProfileSpec
var vehicle_mass_kg := 1200.0
var peak_engine_torque_nm := 420.0
var wheel_radius_m := 0.55
var final_drive_ratio := 3.5
var drivetrain_efficiency := 0.85
var drive_layout := 1

func _ready() -> void:
	_apply_vehicle_profile()
	mass = vehicle_mass_kg
	freeze = false
	engine_force = 0.0
	brake = 0.0
	follow_camera.make_current()
	# Keep the camera's editor-authored pose relative to the car, including
	# its viewing direction, and carry that pose along as the car moves.
	camera_relative_transform = global_transform.affine_inverse() * follow_camera.global_transform
	side_camera_relative_transform = Transform3D(Basis(Vector3.UP, PI / 2.0), Vector3.ZERO) * camera_relative_transform
	_update_camera()

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo and event.keycode == KEY_C:
		side_view_active = not side_view_active
		if side_view_active:
			side_camera.make_current()
		else:
			follow_camera.make_current()
	elif event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_E and not automatic_gears:
			_change_gear(mini(current_gear + 1, gear_ratios.size() - 1))
		elif event.keycode == KEY_Q and not automatic_gears:
			_change_gear(maxi(current_gear - 1, 0))
		elif event.keycode == KEY_M:
			automatic_gears = not automatic_gears

func _apply_air_drag() -> void:
	# 静止空气，固定迎风面积。只对水平速度施加阻力。
	var velocity := Vector3(linear_velocity.x, 0.0, linear_velocity.z)
	var drag_factor := 0.5 * AIR_DENSITY_KG_M3 * active_profile.drag_coefficient * active_profile.frontal_area_m2
	air_drag_n = drag_factor * velocity.length_squared()
	if air_drag_n > 0.0:
		apply_central_force(-velocity.normalized() * air_drag_n)

func _physics_process(delta: float) -> void:
	# 速度变化反映上一物理帧全部外力的合力，包含风阻、制动和碰撞。
	net_force_n = mass * (linear_velocity - previous_velocity).dot(global_basis.z.normalized()) / delta
	previous_velocity = linear_velocity
	_apply_air_drag()
	var revving := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)
	var brake_input := Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) or Input.is_key_pressed(KEY_SPACE)
	var speed_mps := absf(linear_velocity.dot(global_basis.z.normalized()))
	var speed_kmh := speed_mps * 3.6
	var gear_ratio: float = float(gear_ratios[current_gear]) if current_gear > 0 else 0.0
	# Couple engine RPM to road speed through the selected gear. At very low
	# speed the clutch slips, so even a tall gear can start the car from rest.
	var wheel_rpm: float = speed_mps / (TAU * wheel_radius_m) * 60.0 * gear_ratio * final_drive_ratio
	var free_rev_target: float = max_rpm if revving else idle_rpm
	var clutch_blend: float = clampf(wheel_rpm / (idle_rpm * 2.0), 0.0, 1.0) if current_gear > 0 else 0.0
	var coupled_rpm: float = clampf(wheel_rpm, idle_rpm, max_rpm)
	var target_rpm: float = lerpf(free_rev_target, coupled_rpm, clutch_blend)
	var rpm_rate := rpm_rise_rate if revving else rpm_fall_rate
	engine_rpm = move_toward(engine_rpm, target_rpm, rpm_rate * delta)

	if automatic_gears:
		var upshift_speed_kmh := _speed_for_engine_rpm(automatic_shift_up_rpm, gear_ratio)
		if revving and engine_rpm >= automatic_shift_up_rpm and current_gear < gear_ratios.size() - 1 and speed_kmh >= upshift_speed_kmh:
			_change_gear(current_gear + 1)
		elif engine_rpm <= automatic_shift_down_rpm and current_gear > 1:
			_change_gear(current_gear - 1)

	# 自动换挡后立即使用新齿比，超出当前挡位红线时停止驱动。
	gear_ratio = gear_ratios[current_gear]
	var over_redline := current_gear > 0 and speed_kmh >= _speed_for_engine_rpm(max_rpm, gear_ratio)
	var curve_output: float = active_profile.engine_spec.torque_curve.sample_output(engine_rpm / max_rpm)
	var clutch_engagement: float = 1.0 if current_gear > 0 else 0.0
	engine_torque_nm = peak_engine_torque_nm * curve_output if revving and not over_redline else 0.0
	wheel_torque_nm = engine_torque_nm * gear_ratio * final_drive_ratio * drivetrain_efficiency * clutch_engagement
	var total_drive_force_n: float = wheel_torque_nm / maxf(wheel_radius_m, 0.01)
	var axle_force_total: float = total_drive_force_n * active_profile.vehicle_force_scale
	var distribution := DriveDistributionSpec.get_layout(drive_layout)
	var front_share: float = distribution[0]
	var rear_share: float = distribution[1]
	# VehicleBody3D applies this value to every traction wheel. The value is
	# deliberately the per-wheel share, not the total axle force.
	engine_force = axle_force_total * maxf(front_share, rear_share)
	brake = 80.0 if brake_input else 0.0

	var steer_input := float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)) - float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT))
	current_steering = move_toward(current_steering, steer_input * steering_limit, steering_speed * delta)
	steering = current_steering
	_update_camera()
	_update_dashboard()

func _apply_drive_layout() -> void:
	var distribution := DriveDistributionSpec.get_layout(drive_layout)
	var front_share: float = distribution[0]
	var rear_share: float = distribution[1]
	$wheelFrontLeft.use_as_traction = front_share > 0.0
	$wheelFrontRight.use_as_traction = front_share > 0.0
	rear_left.use_as_traction = rear_share > 0.0
	rear_right.use_as_traction = rear_share > 0.0
	for wheel in [front_left, front_right, rear_left, rear_right]:
		wheel.wheel_radius = wheel_radius_m
		wheel.wheel_friction_slip = active_profile.wheel_friction_slip
		wheel.wheel_roll_influence = active_profile.wheel_roll_influence
		wheel.suspension_stiffness = active_profile.suspension_stiffness

func _apply_vehicle_profile() -> void:
	active_profile = VehicleProfileCatalog.get_profile(vehicle_profile_id)
	vehicle_mass_kg = active_profile.mass_kg
	peak_engine_torque_nm = active_profile.peak_engine_torque_nm
	wheel_radius_m = active_profile.wheel_radius_m
	final_drive_ratio = active_profile.final_drive_ratio
	drivetrain_efficiency = active_profile.drivetrain_efficiency
	drive_layout = active_profile.drive_layout
	gear_ratios = active_profile.engine_spec.gear_ratios
	curve_chart.output_curve = active_profile.engine_spec.torque_curve
	_apply_drive_layout()

func _update_camera() -> void:
	if follow_camera == null:
		return
	follow_camera.global_transform = global_transform * camera_relative_transform
	side_camera.global_transform = global_transform * side_camera_relative_transform

func _update_dashboard() -> void:
	var p := global_position
	status_label.text = "质量：%.0f kg\n位置：X %.2f   Y %.2f   Z %.2f\n速度：%.1f km/h   C：侧视" % [vehicle_mass_kg, p.x, p.y, p.z, linear_velocity.length() * 3.6]
	var power_hp := engine_torque_nm * engine_rpm * TAU / (60.0 * WATTS_PER_HP)
	rpm_label.text = "转速  %4.0f rpm  ·  %.1f hp" % [engine_rpm, power_hp]
	gear_label.text = "挡位  %s" % ("N" if current_gear == 0 else str(current_gear))
	mode_label.text = "自动挡" if automatic_gears else "手动挡"
	rpm_bar.value = engine_rpm
	curve_chart.set_normalized_rpm(engine_rpm / max_rpm)
	var distribution := DriveDistributionSpec.get_layout(drive_layout)
	var grounded_force := 0.0
	var contacts := PackedStringArray()
	for wheel: VehicleWheel3D in [front_left, front_right, rear_left, rear_right]:
		var grounded := wheel.is_in_contact()
		contacts.append("是" if grounded else "否")
		if grounded and wheel.use_as_traction:
			grounded_force += wheel.engine_force
	var throttle_on := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)
	drivetrain_label.text = "\n".join([
		"%s  ·  %s" % [active_profile.profile_name, active_profile.engine_spec.engine_name],
		"油门 %s   挡比 %.3f   刹车 %.1f" % ["开" if throttle_on else "关", gear_ratios[current_gear], brake],
		"扭矩  发动机 %.0f  /  轮轴 %.0f N·m" % [engine_torque_nm, wheel_torque_nm],
		"单轮分配 前 %.2f 后 %.2f  ·  指令 %.0f N" % [distribution[0], distribution[1], engine_force],
		"前轮请求力  左 %.0f  右 %.0f N" % [front_left.engine_force, front_right.engine_force],
		"后轮请求力  左 %.0f  右 %.0f N" % [rear_left.engine_force, rear_right.engine_force],
		"接地  前左/右 %s/%s  后左/右 %s/%s" % [contacts[0], contacts[1], contacts[2], contacts[3]],
		"接地轮请求 %.0f N  ·  风阻 %.0f N" % [grounded_force, air_drag_n],
		"车身纵向净力（估算）  %.0f N" % net_force_n,
		"速度 XYZ  %.2f / %.2f / %.2f m/s" % [linear_velocity.x, linear_velocity.y, linear_velocity.z],
		"纵向加速度 %.2f m/s²  ·  %.1f km/h" % [net_force_n / mass, linear_velocity.length() * 3.6],
		"冻结 %s  睡眠 %s  红线 %.1f km/h" % ["是" if freeze else "否", "是" if sleeping else "否", _speed_for_engine_rpm(max_rpm, gear_ratios[-1])],
	])

func _change_gear(next_gear: int) -> void:
	current_gear = next_gear

func _speed_for_engine_rpm(rpm: float, ratio: float) -> float:
	if ratio <= 0.0:
		return 0.0
	var wheel_revolutions_per_second := rpm / 60.0 / (ratio * final_drive_ratio)
	return wheel_revolutions_per_second * TAU * wheel_radius_m * 3.6
