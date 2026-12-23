import bpy, os, math, bmesh
from mathutils import Vector
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)

non=bpy.data.collections['Details | Non-Generated Planting']
samples=bpy.data.collections['Generated Plant Examples | Two Each']
maze=next((o for o in non.objects if o.type=='MESH' and 'Hedge Maze' in o.name),None)
if maze is None: raise RuntimeError('Could not find the manually designed hedge maze prototype.')

# Shrink the seat ring again, together with the inner earth circle, on the shared prototype mesh.
seat=next((o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Prototype | Circular Seat Tree Planter')),None)
if seat:
    bm=bmesh.new();bm.from_mesh(seat.data)
    for matname in ('Plant | Warm Stone','Plant | Earth'):
        ids={i for i,m in enumerate(seat.data.materials) if m and m.name==matname}
        verts={v for f in bm.faces if f.material_index in ids for v in f.verts}
        for v in verts:v.co.x*=.8;v.co.y*=.8
    bm.to_mesh(seat.data);seat.data.update();bm.free()

# Replace any prior maze placement while preserving the source model.
for c in list(samples.children):
    if c.name.startswith('Generated | Manual Maze'):
        for child in list(c.children):
            for ob in list(child.objects):bpy.data.objects.remove(ob,do_unlink=True)
            bpy.data.collections.remove(child)
        for ob in list(c.objects):bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(c)

cell=2.0
loc=(0.0,-75.5,0.0)
instance_col=bpy.data.collections.new('Generated | Manual Maze 2x2 Instance')
samples.children.link(instance_col)
copy=maze.copy();copy.data=maze.data;instance_col.objects.link(copy)
copy.location=loc;copy['asset_class']='Generated Instance';copy['source_prototype']=maze.name
verts=[];faces=[]
for y in range(2):
    for x in range(2):
        i=len(verts);verts += [(x-1,y-1,0),(x,y-1,0),(x,y,0),(x-1,y,0)];faces.append((i,i+1,i+2,i+3))
mesh=bpy.data.meshes.new('Manual Maze | 2x2m Bottom Grid');mesh.from_pydata(verts,[],faces)
for name,color in [('Plant | Grid Cell',(.20,.24,.29,1)),('Plant | Grid Alternate',(.24,.28,.33,1))]:
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name);mat.diffuse_color=color;mesh.materials.append(mat)
mesh.update()
for i,p in enumerate(mesh.polygons):p.material_index=i%2
grid=bpy.data.objects.new('Manual Maze | 2x2m Bottom Grid',mesh);instance_col.objects.link(grid);grid.location=(loc[0],loc[1],-.01)
grid['grid_dimensions_m']='2 x 2';grid['cell_size_m']=1
instance_col['asset_class']='Generated Instance';instance_col['grid_dimensions_m']='2 x 2';instance_col['source_prototype']=maze.name

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_location=(1,-74.5,1);area.spaces.active.region_3d.view_distance=9
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Added a generated copy of the manual maze on a centered 2x2m grid and reduced the seat and soil circles by another 20%.')



