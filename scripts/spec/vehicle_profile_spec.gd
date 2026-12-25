extends Resource
class_name VehicleProfileSpec

const TireSpecs = preload("res://spec/轮胎抓地力和数值.gd")
const BodySpecs = preload("res://spec/车体参数.gd")

@export var profile_name: String = "X7 Base"
@export var vehicle_name: String = "X7"
@export var mass_kg: float = 1200.0
@export_range(0.0, 2.0, 0.01) var drag_coefficient: float = 0.31
@export_range(0.0, 10.0, 0.01) var frontal_area_m2: float = 1.79
@export var peak_engine_torque_nm: float = 420.0
@export var vehicle_force_scale: float = 1.0
@export var wheel_radius_m: float = 0.55
@export var wheel_friction_slip: float = TireSpecs.FAMILY_TIRE.default_grip
@export_range(0.0, 1.0, 0.01) var wheel_roll_influence: float = BodySpecs.X7_STANDARD.wheel_roll_influence
@export_range(0.0, 1.0, 0.005) var suspension_height_m: float = BodySpecs.X7_STANDARD.suspension_height_m
@export var suspension_stiffness: float = BodySpecs.X7_STANDARD.suspension_stiffness
@export var final_drive_ratio: float = 3.5
@export_range(0.0, 1.0) var drivetrain_efficiency: float = 0.85
@export_enum("Front", "Rear", "All") var drive_layout: int = 1
@export var engine_spec: EngineCurveSpec
