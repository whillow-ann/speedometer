extends RefCounted
class_name VehicleProfileCatalog

const PROFILES: Array[VehicleProfileSpec] = [
	preload("res://spec/profiles/x7_base.tres"),
	preload("res://spec/profiles/x7_sport.tres"),
]

static func get_profile(index: int) -> VehicleProfileSpec:
	return PROFILES[clampi(index, 0, PROFILES.size() - 1)]
