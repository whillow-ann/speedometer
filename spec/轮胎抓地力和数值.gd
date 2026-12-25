extends RefCounted

# 家用胎初始调校。各地形减值与 wheel_friction_slip 同单位，0 表示不扣减。
const DEFAULT_GRIP: float = 1.6
const FAMILY_TIRE = {
	"default_grip": DEFAULT_GRIP,
	"operating_temperature_grip": DEFAULT_GRIP, # 工作温度抓地力
	"dirt_road_loss": 0.0, # 土路
	"default_offroad_loss": 0.0, # 默认越野
	"mud_loss": 0.0, # 泥浆
	"loose_terrain_loss": 0.0, # 松散地形
	"ice_loss": 0.0, # 冰面
}
