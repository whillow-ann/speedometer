import bpy

path=bpy.path.abspath('//map.blend')
bpy.ops.wm.open_mainfile(filepath=path)
a=bpy.data.objects.get('弯曲道路 A | 生成网格')
b=bpy.data.objects.get('弯曲道路 B | 生成网格')
old=bpy.data.objects.get('曲折道路交叉 | 合并网格')
if old: bpy.data.objects.remove(old,do_unlink=True)
if not a or not b: raise RuntimeError('Missing source road meshes; regenerate them first')

bpy.ops.object.select_all(action='DESELECT')
a.select_set(True); b.select_set(True); bpy.context.view_layer.objects.active=a
bpy.ops.object.join()
a.name='曲折道路交叉 | 体素融合网格'
a.data.remesh_mode='VOXEL'
a.data.remesh_voxel_size=0.08
a.data.use_remesh_fix_poles=True
bpy.ops.object.voxel_remesh()

asphalt=bpy.data.materials.get('弯路示例 | 沥青')
walk=bpy.data.materials.get('弯路示例 | 人行道')
curb=bpy.data.materials.get('弯路示例 | 路缘')
for m in (asphalt,walk,curb):
    if m and m.name not in [slot.name for slot in a.data.materials]: a.data.materials.append(m)
mat_index={m.name:i for i,m in enumerate(a.data.materials) if m}
for p in a.data.polygons:
    if abs(p.normal.z)<0.45:
        p.material_index=mat_index.get('弯路示例 | 路缘',0)
    elif p.center.z>0.08:
        p.material_index=mat_index.get('弯路示例 | 人行道',0)
    else:
        p.material_index=mat_index.get('弯路示例 | 沥青',0)
a.data.update()

bpy.ops.object.select_all(action='DESELECT'); a.select_set(True); bpy.context.view_layer.objects.active=a
bpy.ops.wm.save_as_mainfile(filepath=path)
