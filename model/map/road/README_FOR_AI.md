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
