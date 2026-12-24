extends Resource
class_name OutputCurve

@export var curve_name: String = "Base engine"
@export var points: PackedVector2Array = PackedVector2Array([
	Vector2(0.0, 0.18),
	Vector2(0.2, 0.52),
	Vector2(0.45, 0.82),
	Vector2(0.7, 1.0),
	Vector2(1.0, 0.78),
])

func sample_output(normalized_rpm: float) -> float:
	var x := clampf(normalized_rpm, 0.0, 1.0)
	if points.is_empty():
		return 0.0
	for i in range(points.size() - 1):
		if x <= points[i + 1].x:
			var width: float = maxf(points[i + 1].x - points[i].x, 0.001)
			return clampf(lerpf(points[i].y, points[i + 1].y, (x - points[i].x) / width), 0.0, 1.0)
	return clampf(points[points.size() - 1].y, 0.0, 1.0)
