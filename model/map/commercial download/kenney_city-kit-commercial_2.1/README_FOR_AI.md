# AI 指南：Kenney City Kit Blender 项目

## 项目文件

- 主 Blender 文件：`Kenney_City_Kit_All_Models.blend`
- 原始 GLB 模型目录：`download files/Models/GLB format/`
- 当前文件使用的 Blender 版本：Blender 5.3
- 所有 `.py` 都是独立脚本，没有嵌入 `.blend` 文件。
- 脚本统一放在 `scripts/` 文件夹中，并从上一级目录查找主 `.blend` 文件。

## 运行脚本

在 PowerShell 中先进入本目录，然后运行：

```powershell
& 'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe' -b --python '.\scripts\map_blocks_by_footprint.py'
```

将 `scripts\map_blocks_by_footprint.py` 替换为 `scripts\` 中要运行的脚本路径。检查类脚本只读取文件并输出报告；编辑类脚本会直接打开并保存 `Kenney_City_Kit_All_Models.blend`。运行编辑脚本前应先备份主文件。

这些脚本记录了项目的多次迭代，**不要按文件名顺序全部运行**。旧脚本可能覆盖或撤销后续改动。

## 当前项目状态

当前 `.blend` 包含 Kenney 原始城市模型、分类后的资产库、植物原型和生成示例，以及五个完整的 10×10 城市地块。每块地包括低模中心区、标准建筑外围、四个 2×2 角落 Details 区和生成迷宫。

当前地块填充算法名为 **Blockforge**：在固定地块中锻造并组合不同占地的建筑和 Details，保留低模中心、标准建筑外围与角落植被的规则。

低模占地尺寸必须包含底座：普通低模建筑为 3×3 米，宽体模型旋转后为 3×6 米。资产目录已整理为统一的六列布局和一致间距。

## 当前主要编辑脚本

| 脚本 | 用途和影响 |
|---|---|
| `scripts/complete_block_footprint_gaps.py` | **Blockforge** 的当前生成脚本。重新生成五块城市地块的建筑与角落 Details。低模占地计算包含底座，建筑组合有变化；每个 2×2 角落独立有 20% 概率放置迷宫，未抽中的角落摆放四个 1×1 Details。每块地允许没有迷宫或有多个迷宫；如果全城 20 个角落都没有抽中，会随机补一个，确保全城至少有一个迷宫。会直接保存主 `.blend`。 |
| `scripts/reorganize_asset_catalog.py` | 以统一六列布局排列原始建筑、配件、植物原型、生成示例和空白格。每个模型与对应格子一起移动，并保存主文件。 |
| `scripts/map_blocks_by_footprint.py` | 只读检查五块地的格子占用情况。当前文件中每块应覆盖 100 格且没有空格。 |

## 城市布局历史脚本

以下脚本记录较早的城市布局方案。除非明确要恢复旧方案，否则不要运行：

| 脚本 | 用途和注意事项 |
|---|---|
| `scripts/populate_city_corner_details.py` | 早期四角 Details 摆放版本；已被 `scripts/complete_block_footprint_gaps.py` 取代。 |
| `scripts/reposition_and_randomize_city_blocks.py` | 早期地块移动和随机朝向处理；已被当前占地感知的生成脚本取代。 |
| `scripts/duplicate_full_city_block_five_times.py` | 从早期地块复制出五块布局。重跑会重建复制结果并可能改变位置。 |
| `scripts/organize_and_build_district.py` | 早期资产分类和 6×6 随机地块生成器；已被当前五块布局取代。 |
| `scripts/rebuild_two_zone_district.py` | 早期双区域地块生成器；已被当前五块布局取代。 |
| `scripts/fill_unoccupied_city_cells.py` | 早期的 1×1 建筑补空脚本；已被 `scripts/complete_block_footprint_gaps.py` 取代。 |
| `scripts/expand_5x3_grid.py` | 将匹配到的 5×3 米格子改为 6×3 米。 |
| `scripts/frame_city_corners.py` | 修改并保存 Blender 打开时的视角，以便框选完整城市地块。 |
| `scripts/frame_district_view.py` | 修改并保存 Blender 打开时的视角，以便框选早期 6×6 地块。 |

## 植物和 Details 脚本

这些文件记录不同阶段的植物和 Details 资产制作。部分脚本会重建或替换已有资产，运行前应先读代码并备份：

| 脚本 | 用途和注意事项 |
|---|---|
| `scripts/rebuild_botanical_samples.py` | 重建早期植物原型与生成示例；该版本不生成迷宫示例。 |
| `scripts/create_plant_prototypes_and_generations.py` | 早期植物原型、生成示例、空白格和底部格子创建脚本，可能替换较新的植物资产。 |
| `scripts/finish_details_generator_catalog.py` | 早期 Details 目录整理、分类和生成示例脚本。 |
| `scripts/refine_details_and_add_plants.py` | 早期植物细化脚本，调整树、空白格和生成示例。 |
| `scripts/add_details_cells_and_trees.py` | 添加三个空白 Details 格和两种非生成低模树。 |
| `scripts/add_five_more_shrubs.py` | 添加五种灌木原型及对应生成格子，并再次调整树池尺寸。 |
| `scripts/add_maze_instance_shrink_seat.py` | 添加 2×2 迷宫生成示例，并调整共享的树池座椅和泥土原型。 |
| `scripts/clean_misplaced_plant_geometry.py` | 清除早期被否决的心形树资产，以及灌木上错位的树干几何。 |
| `scripts/flatten_and_space_plant_assets.py` | 早期的非生成植物归组和目录间距整理脚本。 |
| `scripts/resize_planter_prototype.py` | 调整共享树池原型尺寸。 |
| `scripts/fix_preview_materials_and_make_blocks.py` | 修复材质预览着色器连接，并创建旧版地块占位模型；这些占位模型不属于当前城市布局。 |

## 导入和格子脚本

| 脚本 | 用途和注意事项 |
|---|---|
| `scripts/import_citykit.py` | 从 GLB 源文件重新导入模型并创建 `.blend`。**有破坏性：会先清空当前场景。** 只有要从头导入时才运行。 |
| `scripts/update_citykit_scale_grids.py` | 早期模型缩放和格子重建脚本。 |
| `scripts/add_model_grids.py` | 为模型集合添加格子；会删除并重建自己生成的格子集合。 |
| `scripts/expand_low_detail_grids.py` | 将低模格子的长宽各扩展 1 米。 |

## 只读检查脚本

以下脚本会打开 `.blend` 并输出诊断信息，不保存场景改动：

- `scripts/map_blocks_by_footprint.py`：报告每块 10×10 地块的占用格和空格。
- `scripts/inspect_asset_layout.py`：查看顶层集合及集合层级。
- `scripts/inspect_catalog_items.py`：查看资产、格子和世界坐标边界。
- `scripts/inspect_block_occupancy.py`：查看生成建筑占地和角落 Details 的位置。
- `scripts/inspect_city_layout.py`：查看城市布局信息。
- `scripts/inspect_citykit_dims.py`：查看导入模型尺寸。
- `scripts/inspect_source_dims.py`：检查低模原始资产及底座格子的尺寸。
- `scripts/inspect_details_assets.py`：列出植物和 Details 资产内容。
- `scripts/inspect_material_palette.py`：检查材质分配和颜色。
- `scripts/verify_details_output.py`：检查 Details 输出集合。
- `scripts/verify_plant_classification.py`：检查植物的生成/非生成分类。

## 后续 AI 编辑须知

1. 编辑前先阅读相关脚本并检查当前 `.blend`。除上文标为“当前”的脚本外，其余脚本都应先按历史版本看待。
2. 保留五个城市地块集合、模型与底座格子的对齐，以及 Details 的生成/非生成分类。
3. 计算低模占地时必须把原始 `Grid | ...` 底座纳入尺寸。建筑本体可能小于底座。
4. 每个生成模型及其底部格子应放在同一子集合内、共同居中，并设置正确的 `grid_footprint_m` 属性。
5. 修改城市布局后运行 `scripts/map_blocks_by_footprint.py`；五块地都应显示覆盖 100 格且无空格。
6. 编辑脚本会直接覆盖主 `.blend`。需要可回退的检查点时，先复制备份主文件。

