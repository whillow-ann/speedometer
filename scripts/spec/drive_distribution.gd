extends RefCounted
class_name DriveDistributionSpec

# Each pair is [per-front-wheel share, per-rear-wheel share].
const FRONT: PackedFloat64Array = [0.5, 0.0]
const REAR: PackedFloat64Array = [0.0, 0.5]
const ALL: PackedFloat64Array = [0.25, 0.25]

static func get_layout(layout: int) -> PackedFloat64Array:
	match layout:
		0: return FRONT
		2: return ALL
		_: return REAR
