# 车辆配置速查

## 在 Godot 里切换

选择主场景中的 `VehicleBody3D`，在 Inspector 的 `Vehicle Profile Id` 下拉框切换配置，然后运行场景。脚本会整套应用车辆质量、发动机扭矩、轮胎半径与摩擦、主减速比、动力分配和输出曲线；右下角会显示当前车辆与曲线名称。

## 当前配置

| Enum | Profile 文件 | 车辆 | 重量 | 轮胎半径 | 动力分配 | 输出曲线 |
| --- | --- | --- | ---: | ---: | --- | --- |
| `X7 Base` | `spec/profiles/x7_base.tres` | X7 | 1200 kg | 0.3331 m | 后驱 | `spec/engines/x7_standard.tres`（X7 Standard，引擎曲线和挡位齿比） |
| `X7 Sport` | `spec/profiles/x7_sport.tres` | X7 | 1120 kg | 0.55 m | 后驱 | `spec/engines/x7_sport.tres`（Sport 引擎曲线和挡位齿比） |

## X7 Base 的 X7 Standard 引擎

手动和自动换挡共用五个前进挡，齿比依次为 3.483、2.015、1.391、1.000、0.806。数组开头的 0 表示空挡。主减速比为 4.10。

全油门时，5000 rpm 对应峰值扭矩 294.22 N·m，6500 rpm 对应 279.36 N·m，约 255 hp。仪表按发动机扭矩 × 转速 × 2π ÷ 60 ÷ 745.7 计算瞬时机械马力。曲线文件 `spec/throttle_curve.tres` 的横坐标为转速除以 8000，纵坐标为扭矩除以峰值。除两处标定点外，其余点为游戏近似值。

标准版的物理半径取缩小后的轮胎模型外半径 0.3331 m，传动效率为 85%，驱动力倍率为 1。悬挂刚度设为 35。Sport 保留原来的三倍驱动力。

## 空气阻力

主场景的车辆用 Replace 将线性阻尼设为 0。风阻沿水平速度的反方向施加，大小为 0.5 × 1.225 × Cd × 迎风面积 × 水平速度²，速度单位为 m/s。当前不区分来风角度。

X7 Base 用估算的风阻系数 0.34 模拟跳灯升起，迎风面积取 1.79 m²。两项可在车辆配置的 `drag_coefficient` 和 `frontal_area_m2` 调整。

仪表的风阻显示阻力大小，纵向加速度由相邻物理帧的速度变化计算，正值表示沿车头方向加速。

## 文件分工

- `spec/profiles/*.tres`：一辆车的一整套可切换参数。新增车型或调校时复制一份 profile，再在脚本 enum 和 `vehicle_profile_catalog.gd` 中登记。
- `spec/engines/*.tres`：引擎配置，同时保存扭矩曲线和各挡齿比。
- `spec/*.tres`：可复用的曲线、重量及模板数据。
- `scripts/spec/drive_distribution.gd` 保存静态动力布局数组，前驱 `[0.5, 0.0]`、后驱 `[0.0, 0.5]`、四驱 `[0.25, 0.25]`。每项分别代表前轴和后轴的单轮比例。
- `scripts/vehicle/`：车辆控制脚本。
- `scripts/spec/`：配置资源类型和 profile 目录。
- `scripts/ui/`：HUD 曲线绘制等界面脚本。
- `docs/`：中文维护说明。

改输出曲线时编辑对应曲线资源；改重量或轮胎参数时编辑 profile。运行时右下角的配置名和曲线名用于确认当前选中内容。
