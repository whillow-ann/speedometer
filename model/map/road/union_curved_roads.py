import bpy

path=bpy.path.abspath('//map.blend')
bpy.ops.wm.open_mainfile(filepath=path)
a=bpy.data.objects.get('弯曲道路 A | 生成网格')
b=bpy.data.objects.get('弯曲道路 B | 生成网格')
if a is None or b is None:
    raise RuntimeError('Could not find both generated road meshes')

# Join intersecting volumes into a single solid so the crossing has no internal
# coincident faces. The editable source curves remain hidden in the scene.
bpy.ops.object.select_all(action='DESELECT')
a.select_set(True); bpy.context.view_layer.objects.active=a
mod=a.modifiers.new('路口并集 | 清理内部重叠面','BOOLEAN')
mod.operation='UNION'; mod.solver='EXACT'; mod.object=b
bpy.context.view_layer.update()
bpy.ops.object.modifier_apply(modifier=mod.name)
a.name='曲折道路交叉 | 合并网格'
bpy.data.objects.remove(b,do_unlink=True)
a.data.update()
bpy.ops.wm.save_as_mainfile(filepath=path)
