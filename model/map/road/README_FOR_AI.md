# Stargrid 曲线道路：AI 快速流程

1. 主场景是本目录的 `map.blend`；生成脚本是 `rebuild_curved_mesh.py`。
2. 道路输入必须是 Blender Curve，名称以 `弯曲道路 ` 开头，并带 `可编辑曲线` 或 `交叉曲线`。
3. 把 Bezier 控制点放在 XY 平面；场景单位按 1 Blender unit = 1 米，交叉中心线必须真实相交。
4. 截面尺寸在 `SECTION`；实际车道和两侧人行道的轮廓在 `connect_sections()`。
5. Blender 5.3 用 PowerShell 运行：先进入本目录，再执行 `& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --python '.\rebuild_curved_mesh.py'`。
6. 脚本会打开 `//map.blend`，保留输入曲线并重建所有匹配道路的网格。
7. 曲线按名称排序；每对道路用 Boolean 互相处理车道与人行道，顺序会影响切割方向。
8. 每次 Boolean 前后都会重算法线；若道路消失，先检查闭合网格、面朝向和切刀范围。
9. 生成结果直接保存回 `map.blend`；运行前复制备份。生成器末尾默认将道路与人行道等比缩放 0.2，交叉 Boolean 在原坐标下完成。
10. 不要按文件名批量运行旧脚本；除非明确要做体素融合，否则不要运行 remesh 或 union 脚本。
11. `Stargrid_Lane_Count_Demo.blend` 近处展示 1 至 4 车道。远处三角街区 A、B、C 分别为 1、6、8 车道，四边街区 D、E、F、G 分别为 4、2、3、4 车道。
12. `generate_lane_road.py` 可对选中的 Curve 生成道路；自定义属性 `lane_count` 不设置时默认为 1，`lane_width` 不设置时默认为 3.5 m。
13. 可直接调用 `build_lane_road(curve_obj, lane_count, lane_width)` 输入车道数和单车道宽度；两侧人行道各 1.2 m。
14. `create_lane_road_demo.py` 会从 Suburban Stargrid 示例重建基础对比；`add_stargrid_width_samples.py` 会在远处追加 A–G 曲线和不同宽度的道路。
15. 多车道路网按名称排序，沿整条曲线生成切刀。先生成的车道切后生成的车道和人行道，后生成的道路连同人行道切先生成的人行道。
16. 斑马线连接两端人行道，白条与过街路径局部垂直，条宽 0.15 m，净间距 0.20 m，两端按路缘裁切。
17. 单车道无线，偶数车道正中为实线，其余分隔线均为虚线。默认线宽 0.15 m，虚线画 3 m、空 3 m。路网用 `build_lane_network(curves)` 一起生成，车道线在相交道路的斑马线外留白 0.30 m。
