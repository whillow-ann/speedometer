import bpy, os
from mathutils import Vector

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
parent=bpy.data.collections.get('Details | Non-Generated Planting')
if parent is None:
    parent=bpy.data.collections.new('Details | Non-Generated Planting')
    bpy.data.collections['City Details | Accessories'].children.link(parent)

# Flatten every plant object into one collection while preserving its mesh/materials.
objects=[]
def collect(col):
    objects.extend(list(col.objects))
    for child in list(col.children): collect(child)
for child in list(parent.children): collect(child)
objects.extend(list(parent.objects))
objects=list(dict.fromkeys(objects))
for child in list(parent.children):
    parent.children.unlink(child)
    if child.users==0: bpy.data.collections.remove(child)
for obj in objects:
    for col in list(obj.users_collection):
        if col!=parent: col.objects.unlink(obj)
    if obj.name not in parent.objects: parent.objects.link(obj)

# Lay the eight separate plant assets out on a regular catalog grid.
spacing=1.5
cols=4
for i,obj in enumerate(sorted(objects,key=lambda o:o.name)):
    if obj.type!='MESH': continue
    bpy.context.view_layer.update()
    pts=[obj.matrix_world@Vector(c) for c in obj.bound_box]
    minz=min(p.z for p in pts)
    cx=(min(p.x for p in pts)+max(p.x for p in pts))*0.5
    cy=(min(p.y for p in pts)+max(p.y for p in pts))*0.5
    target=Vector(((i%cols)*spacing,-50-(i//cols)*spacing,0))
    obj.location += Vector((target.x-cx,target.y-cy,target.z-minz))
    obj['auto_generate']=False
parent['auto_generate']=False
parent['layout']='single flat collection; 1.5m center spacing; 4 columns'

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=(2.25,-50.75,0.5)
            area.spaces.active.region_3d.view_distance=9
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Flattened {len(objects)} non-generated plant assets into one collection with regular spacing.')



