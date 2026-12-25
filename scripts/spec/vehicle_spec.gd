extends Resource
class_name VehicleSpec

@export var vehicle_name: String = "Base Car"
@export var mass: float = 1200.0
@export var engine_force: float = 5000.0
@export var brake_force: float = 80.0
@export_range(0.05, 1.0, 0.01) var steering_limit: float = 0.42
@export var steering_speed: float = 2.5

@export var wheel_radius: float = 0.55
@export var wheel_friction: float = 4.0
@export var wheel_roll_influence: float = 1.0

@export var front_left_position: Vector3 = Vector3(1.0, -0.5, 1.4)
@export var front_right_position: Vector3 = Vector3(-1.0, -0.5, 1.4)
@export var rear_left_position: Vector3 = Vector3(1.0, -0.5, -1.4)
@export var rear_right_position: Vector3 = Vector3(-1.0, -0.5, -1.4)

@export_enum("Front", "Rear", "All") var drive_axle: int = 1
