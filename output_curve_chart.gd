extends Control

@export var output_curve: OutputCurve
var normalized_rpm := 0.0

func set_normalized_rpm(value: float) -> void:
	normalized_rpm = clampf(value, 0.0, 1.0)
	queue_redraw()

func _draw() -> void:
	var area := Rect2(Vector2(30, 12), size - Vector2(42, 34))
	if area.size.x <= 0.0 or area.size.y <= 0.0:
		return
	draw_rect(area, Color(0.08, 0.11, 0.14, 0.95), true)
	for i in range(1, 4):
		var y := area.position.y + area.size.y * float(i) / 4.0
		draw_line(Vector2(area.position.x, y), Vector2(area.end.x, y), Color(0.3, 0.36, 0.4), 1.0)
	if output_curve == null or output_curve.points.size() < 2:
		return
	var points := output_curve.points
	var current_segment := 0
	for i in range(points.size() - 1):
		if normalized_rpm >= points[i].x and normalized_rpm <= points[i + 1].x:
			current_segment = i
		var a := Vector2(area.position.x + points[i].x * area.size.x, area.end.y - points[i].y * area.size.y)
		var b := Vector2(area.position.x + points[i + 1].x * area.size.x, area.end.y - points[i + 1].y * area.size.y)
		draw_line(a, b, Color(1.0, 0.78, 0.12) if i == current_segment else Color(0.55, 0.72, 0.86), 3.0)
	var marker := Vector2(area.position.x + normalized_rpm * area.size.x, area.end.y - _sample_curve(normalized_rpm) * area.size.y)
	draw_circle(marker, 5.0, Color(1.0, 0.2, 0.12))
	draw_string(ThemeDB.fallback_font, Vector2(8.0, 20.0), "%s | 区段 %d/%d" % [output_curve.curve_name, current_segment + 1, points.size() - 1])
	draw_string(ThemeDB.fallback_font, Vector2(area.position.x, size.y - 5.0), "RPM →")

func _sample_curve(x: float) -> float:
	var points := output_curve.points
	for i in range(points.size() - 1):
		if x <= points[i + 1].x:
			var width: float = maxf(points[i + 1].x - points[i].x, 0.001)
			return lerpf(points[i].y, points[i + 1].y, (x - points[i].x) / width)
	return points[points.size() - 1].y
