extends Resource
class_name EngineCurveSpec

@export var engine_name: String = "X7 Standard"
@export var torque_curve: OutputCurve
@export var gear_ratios: PackedFloat64Array = PackedFloat64Array([0.0, 3.2, 2.1, 1.5, 1.15, 0.9, 0.75])
