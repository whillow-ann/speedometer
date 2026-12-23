import bpy
import os
import math
from mathutils import Vector

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend = os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)

materials = []
for name, color in [('Grid Tile | A', (0.20, 0.24, 0.29, 1)), ('Grid Tile | B', (0.24, 0.28, 0.33, 1))]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = color
    materials.append(mat)

count = 0
for col in list(bpy.data.collections):
    if not col.get('source_file') or not col.name.lower().startswith('low-detail'):
        continue
    for obj in list(col.objects):
        if obj.name.startswith('Grid | '):
            bpy.data.objects.remove(obj, do_unlink=True)
    models = [o for o in col.objects if o.type == 'MESH']
    pts = [o.matrix_world @ Vector(corner) for o in models for corner in o.bound_box]
    if not pts:
        continue
    min_x, max_x = min(p.x for p in pts), max(p.x for p in pts)
    min_y, max_y = min(p.y for p in pts), max(p.y for p in pts)
    min_z = min(p.z for p in pts)
    nx = max(1, math.ceil(max_x - min_x - 1e-6)) + 1
    ny = max(1, math.ceil(max_y - min_y - 1e-6)) + 1
    cx, cy = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5
    verts, faces = [], []
    for y in range(ny):
        for x in range(nx):
            i = len(verts)
            verts.extend([(x,y,0),(x+1,y,0),(x+1,y+1,0),(x,y+1,0)])
            faces.append((i,i+1,i+2,i+3))
    mesh = bpy.data.meshes.new(f'{col.name} | {nx}x{ny}m surface')
    mesh.from_pydata(verts, [], faces)
    for mat in materials:
        mesh.materials.append(mat)
    mesh.update()
    tile = bpy.data.objects.new(f'Grid | {nx}m x {ny}m', mesh)
    col.objects.link(tile)
    tile.location = (cx-nx*0.5, cy-ny*0.5, min_z-0.01)
    for i, poly in enumerate(mesh.polygons):
        poly.material_index = ((i % nx) + (i // nx)) % 2
    tile['cell_size'] = '1m x 1m'
    tile['grid_dimensions_m'] = f'{nx} x {ny}'
    tile['model_collection'] = col.name
    count += 1

bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Expanded grids for {count} low-detail models by 1m in each dimension.')



