extends VehicleBody3D

@export var max_rpm: float = 8000.0
@export var idle_rpm: float = 900.0
@export var rpm_rise_rate: float = 5200.0
@export var rpm_fall_rate: float = 3200.0
@export var automatic_shift_up_rpm: float = 6500.0
@export var automatic_shift_down_rpm: float = 2200.0
@export var vehicle_mass_kg: float = 1200.0
@export var peak_engine_torque_nm: float = 420.0
@export var wheel_radius_m: float = 0.55
@export var final_drive_ratio: float = 3.5
@export_range(0.0, 1.0) var drivetrain_efficiency: float = 0.85
@export var vehicle_force_scale: float = 3.0
@export var weight_spec: VehicleWeightSpec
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
@onready var rear_left: VehicleWheel3D = $wheelRearLeft
@onready var rear_right: VehicleWheel3D = $wheelRearRight

var camera_relative_transform: Transform3D
var side_camera_relative_transform: Transform3D
var side_view_active := false
var engine_rpm := 900.0
var current_gear := 1
var automatic_gears := true
var gear_ratios := [0.0, 3.2, 2.1, 1.5, 1.15, 0.9, 0.75]
# Minimum road speed (km/h) before the automatic gearbox may upshift from
# each gear. This prevents it racing into top gear while the car is parked.
var automatic_upshift_speeds_kmh := [0.0, 18.0, 35.0, 55.0, 80.0, 110.0, 145.0]
var current_steering := 0.0
var engine_torque_nm := 0.0
var wheel_torque_nm := 0.0
var longitudinal_acceleration := 0.0

func _ready() -> void:
	if weight_spec != null:
		vehicle_mass_kg = weight_spec.mass_kg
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

func _physics_process(delta: float) -> void:
	var revving := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)
	var brake_input := Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN) or Input.is_key_pressed(KEY_SPACE)
	var speed_mps := linear_velocity.length()
	var speed_kmh := speed_mps * 3.6
	var gear_ratio: float = float(gear_ratios[current_gear]) if current_gear > 0 else 0.0
	# Couple engine RPM to road speed through the selected gear. At very low
	# speed the clutch slips, so even a tall gear can start the car from rest.
	var wheel_rpm: float = speed_mps / (TAU * wheel_radius_m) * 60.0 * gear_ratio * final_drive_ratio
	var free_rev_target: float = max_rpm if revving else idle_rpm
	var clutch_blend: float = clampf(wheel_rpm / (idle_rpm * 2.0), 0.0, 1.0) if current_gear > 0 else 0.0
	var coupled_rpm: float = maxf(idle_rpm, wheel_rpm)
	var target_rpm: float = lerpf(free_rev_target, coupled_rpm, clutch_blend)
	var rpm_rate := rpm_rise_rate if revving else rpm_fall_rate
	engine_rpm = move_toward(engine_rpm, target_rpm, rpm_rate * delta)

	if automatic_gears:
		if revving and engine_rpm >= automatic_shift_up_rpm and current_gear < gear_ratios.size() - 1 and speed_kmh >= automatic_upshift_speeds_kmh[current_gear]:
			_change_gear(current_gear + 1)
		elif engine_rpm <= automatic_shift_down_rpm and current_gear > 1:
			_change_gear(current_gear - 1)

	var curve_output: float = curve_chart.output_curve.sample_output(engine_rpm / max_rpm)
	var clutch_engagement: float = lerpf(0.3, 1.0, clutch_blend) if current_gear > 0 else 0.0
	engine_torque_nm = peak_engine_torque_nm * curve_output if revving else 0.0
	wheel_torque_nm = engine_torque_nm * gear_ratio * final_drive_ratio * drivetrain_efficiency * clutch_engagement
	var total_drive_force_n: float = wheel_torque_nm / maxf(wheel_radius_m, 0.01)
	# VehicleBody3D distributes engine_force only to wheels marked as traction.
	# Sending it through the body avoids losing half the torque when one wheel
	# is temporarily not in contact with the ground.
	# VehicleBody3D.engine_force is the final actuator, matching the old
	# working controller's engine_force = throttle * engine_power path.
	engine_force = total_drive_force_n * vehicle_force_scale
	longitudinal_acceleration = engine_force / maxf(mass, 1.0)
	brake = 80.0 if brake_input else 0.0

	var steer_input := float(Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)) - float(Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT))
	current_steering = move_toward(current_steering, steer_input * steering_limit, steering_speed * delta)
	steering = current_steering
	_update_camera()
	_update_dashboard()

func _update_camera() -> void:
	if follow_camera == null:
		return
	follow_camera.global_transform = global_transform * camera_relative_transform
	side_camera.global_transform = global_transform * side_camera_relative_transform

func _update_dashboard() -> void:
	var p := global_position
	status_label.text = "质量：%.0f kg\n位置：X %.2f   Y %.2f   Z %.2f\n速度：%.1f km/h   C：侧视" % [vehicle_mass_kg, p.x, p.y, p.z, linear_velocity.length() * 3.6]
	rpm_label.text = "转速  %4.0f rpm" % engine_rpm
	gear_label.text = "挡位  %s" % ("N" if current_gear == 0 else str(current_gear))
	mode_label.text = "自动挡" if automatic_gears else "手动挡"
	rpm_bar.value = engine_rpm
	curve_chart.set_normalized_rpm(engine_rpm / max_rpm)
	drivetrain_label.text = "发动机扭矩：%.0f N·m\n车轮扭矩：%.0f N·m\n传入车身驱动力：%.0f N\n估算加速度：%.2f m/s²\n车速：%.1f km/h\n后轮接地：左%s 右%s" % [engine_torque_nm, wheel_torque_nm, engine_force, longitudinal_acceleration, linear_velocity.length() * 3.6, "是" if rear_left.is_in_contact() else "否", "是" if rear_right.is_in_contact() else "否"]

func _change_gear(next_gear: int) -> void:
	current_gear = next_gear
