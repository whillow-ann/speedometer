import bpy, os, bmesh
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)

# Remove the rejected heart-tree source and its two sample collections.
for c in list(bpy.data.collections):
    if c.name=='Generated Tree | Heart Crown' or c.name.startswith('Generated Sample | Heart Tree'):
        for child in list(c.children):
            for ob in list(child.objects): bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.collections.remove(child)
        for ob in list(c.objects): bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(c)

# Remove only the misplaced bark geometry from the shrub prototypes; retain foliage.
removed=0
for ob in list(bpy.data.objects):
    if ob.type!='MESH' or not ob.name.startswith('Planted Shrub |'):
        continue
    bm=bmesh.new(); bm.from_mesh(ob.data)
    faces=[]
    for face in bm.faces:
        mi=face.material_index
        mat=ob.data.materials[mi] if mi<len(ob.data.materials) else None
        if mat and mat.name=='Low Poly Tree | Bark': faces.append(face)
    if faces:
        bmesh.ops.delete(bm,geom=faces,context='FACES')
        removed+=len(faces)
        bm.to_mesh(ob.data); ob.data.update()
    bm.free()
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Removed rejected heart tree assets and {removed} misplaced trunk faces from shrubs.')



