extends Control

const TORQUE_COLOR := Color(0.55, 0.78, 1.0)
const POWER_COLOR := Color(1.0, 0.24, 0.22)
const ACTIVE_COLOR := Color(1.0, 0.78, 0.12)

@export var output_curve: OutputCurve
var normalized_rpm := 0.0
var _cached_points := PackedVector2Array()
var _cached_size := Vector2.ZERO
var _power_line := PackedVector2Array()
var _power_peak := 0.0

func set_normalized_rpm(value: float) -> void:
	normalized_rpm = clampf(value, 0.0, 1.0)
	queue_redraw()

func _plot(area: Rect2, x: float, y: float) -> Vector2:
	return area.position + Vector2(clampf(x, 0.0, 1.0), 1.0 - clampf(y, 0.0, 1.0)) * area.size

func _build_power_line(area: Rect2) -> void:
	_cached_size = size
	_cached_points = output_curve.points.duplicate()
	_power_line.clear()
	_power_peak = 0.0
	# 归一化后，峰值扭矩、最大转速和马力换算常数约掉，只需计算 x × 扭矩比例。
	for i in range(_cached_points.size() - 1):
		var left := _cached_points[i].x
		var right := _cached_points[i + 1].x
		var steps := maxi(1, ceili((right - left) * area.size.x))
		for j in range(0 if i == 0 else 1, steps + 1):
			var x := lerpf(left, right, float(j) / steps)
			var power := x * output_curve.sample_output(x)
			_power_peak = maxf(_power_peak, power)
			_power_line.append(Vector2(x, power))
	_power_peak = maxf(_power_peak, 0.000001)
	for i in range(_power_line.size()):
		var point := _power_line[i]
		_power_line[i] = _plot(area, point.x, point.y / _power_peak)

func _draw() -> void:
	var area := Rect2(Vector2(8, 24), size - Vector2(16, 48))
	if area.size.x <= 0.0 or area.size.y <= 0.0:
		return
	draw_rect(Rect2(Vector2.ZERO, size), Color(0.08, 0.11, 0.14, 0.95))
	for i in range(5):
		var y := float(i) / 4.0
		draw_line(_plot(area, 0, y), _plot(area, 1, y), Color(0.3, 0.36, 0.4))
	if output_curve == null or output_curve.points.size() < 2:
		return
	var points := output_curve.points
	if _cached_size != size or _cached_points != points:
		_build_power_line(area)
	var segment := 0
	while segment < points.size() - 2 and normalized_rpm > points[segment + 1].x:
		segment += 1
	for i in range(points.size() - 1):
		var a := _plot(area, points[i].x, points[i].y)
		var b := _plot(area, points[i + 1].x, points[i + 1].y)
		draw_line(a, b, ACTIVE_COLOR if i == segment else TORQUE_COLOR, 2.0, true)
	draw_polyline(_power_line, POWER_COLOR, 2.0, true)
	var torque := output_curve.sample_output(normalized_rpm)
	draw_circle(_plot(area, normalized_rpm, torque), 3.5, ACTIVE_COLOR)
	draw_circle(_plot(area, normalized_rpm, normalized_rpm * torque / _power_peak), 3.5, POWER_COLOR)
	var font := ThemeDB.fallback_font
	var title := "%s   ·   区段 %d/%d" % [output_curve.curve_name, segment + 1, points.size() - 1]
	draw_string(font, Vector2(8, 16), title, HORIZONTAL_ALIGNMENT_LEFT, area.size.x, 13)
	var baseline := size.y - 6.0
	draw_string(font, Vector2(8, baseline), "扭矩 N·m", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, TORQUE_COLOR)
	draw_string(font, Vector2(100, baseline), "马力 hp", HORIZONTAL_ALIGNMENT_LEFT, -1, 12, POWER_COLOR)
	draw_string(font, Vector2(size.x - 58, baseline), "RPM →", HORIZONTAL_ALIGNMENT_LEFT, -1, 12)
