extends VehicleBody3D

@export var spec: VehicleSpec

@onready var front_left: VehicleWheel3D = $WheelFrontLeft
@onready var front_right: VehicleWheel3D = $WheelFrontRight
@onready var rear_left: VehicleWheel3D = $WheelRearLeft
@onready var rear_right: VehicleWheel3D = $WheelRearRight

var current_steering := 0.0

func _ready() -> void:
	if spec == null:
		push_error("VehicleTemplateController needs a VehicleSpec resource.")
		set_physics_process(false)
		return
	_apply_spec()

func _apply_spec() -> void:
	mass = spec.mass
	front_left.position = spec.front_left_position
	front_right.position = spec.front_right_position
	rear_left.position = spec.rear_left_position
	rear_right.position = spec.rear_right_position

	for wheel in [front_left, front_right, rear_left, rear_right]:
		wheel.rotation = Vector3.ZERO
		wheel.wheel_radius = spec.wheel_radius
		wheel.wheel_friction_slip = spec.wheel_friction
		wheel.wheel_roll_influence = spec.wheel_roll_influence

	front_left.use_as_steering = true
	front_right.use_as_steering = true
	rear_left.use_as_steering = false
	rear_right.use_as_steering = false

	var front_drive := spec.drive_axle == 0 or spec.drive_axle == 2
	var rear_drive := spec.drive_axle == 1 or spec.drive_axle == 2
	front_left.use_as_traction = front_drive
	front_right.use_as_traction = front_drive
	rear_left.use_as_traction = rear_drive
	rear_right.use_as_traction = rear_drive

func _physics_process(delta: float) -> void:
	var accelerate := Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP)
	var reverse := Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN)
	var steer_left := Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT)
	var steer_right := Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT)
	var throttle := float(accelerate) - float(reverse)
	var steer_input := float(steer_left) - float(steer_right)

	engine_force = throttle * spec.engine_force
	brake = spec.brake_force if Input.is_key_pressed(KEY_SPACE) else 0.0

	var target_steering := steer_input * spec.steering_limit
	current_steering = move_toward(current_steering, target_steering, spec.steering_speed * delta)
	steering = current_steering
