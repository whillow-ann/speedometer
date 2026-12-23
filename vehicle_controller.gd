extends VehicleBody3D

@export var engine_power: float = 5000.0
@export var brake_power: float = 80.0
@export var steering_limit: float = 0.42
@export var steering_speed: float = 2.5

@onready var follow_camera: Camera3D = get_parent().get_node("Camera3D")
@onready var side_camera: Camera3D = get_parent().get_node("SideCamera3D")
@onready var status_label: Label = get_parent().get_node("HUD/StatusPanel/StatusLabel")

var current_steering := 0.0
var camera_relative_transform: Transform3D
var side_camera_relative_transform: Transform3D
var side_view_active := false

func _ready() -> void:
	mass = 1200.0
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

func _physics_process(delta: float) -> void:
	var accelerate := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)
	var reverse := Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)
	var steer_left := Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)
	var steer_right := Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)
	var throttle := float(accelerate) - float(reverse)
	var steer_input := float(steer_left) - float(steer_right)
	var should_brake := Input.is_key_pressed(KEY_SPACE)

	# VehicleBody3D distributes drive force to the rear wheels marked as traction wheels.
	engine_force = throttle * engine_power
	brake = brake_power if should_brake else 0.0

	var target_steering := steer_input * steering_limit
	current_steering = move_toward(current_steering, target_steering, steering_speed * delta)
	steering = current_steering
	_update_camera()
	_update_status()

func _update_camera() -> void:
	if follow_camera == null:
		return
	follow_camera.global_transform = global_transform * camera_relative_transform
	side_camera.global_transform = global_transform * side_camera_relative_transform

func _update_status() -> void:
	var p := global_position
	var speed_kmh := linear_velocity.length() * 3.6
	status_label.text = "位置：X %.2f   Y %.2f   Z %.2f\n速度：%.1f km/h\n方向键/WASD驾驶，空格刹车，C切换侧视" % [p.x, p.y, p.z, speed_kmh]
