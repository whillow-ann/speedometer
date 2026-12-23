import bpy, os, bmesh
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
ob=next((o for o in bpy.data.objects if o.type=='MESH' and o.name=='Prototype | Circular Seat Tree Planter'),None)
if ob:
    bm=bmesh.new();bm.from_mesh(ob.data)
    ids={i for i,m in enumerate(ob.data.materials) if m and m.name=='Plant | Warm Stone'}
    faces=[f for f in bm.faces if f.material_index in ids]
    verts={v for f in faces for v in f.verts}
    for v in verts:
        v.co.x*=.65;v.co.y*=.65;v.co.z=.11+(v.co.z-.11)*.8
    bm.to_mesh(ob.data);ob.data.update();bm.free()
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Resized the source planter seat to match the compact generated versions.')



