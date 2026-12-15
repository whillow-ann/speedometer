import bpy

path=bpy.path.abspath('//map.blend')
bpy.ops.wm.open_mainfile(filepath=path)
obj=bpy.data.objects.get('辅助 | 道路凹形横截面')
if obj and obj.type=='CURVE':
    obj.data.dimensions='3D'
    obj.data.resolution_u=1
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=path)
