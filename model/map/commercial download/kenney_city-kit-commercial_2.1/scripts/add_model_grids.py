import bpy
import os
import math
from mathutils import Vector

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend = os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene

# Remove a previous generated grid set if this script is run again.
old = bpy.data.collections.get('1m Grids | Under Each Model')
if old:
    for obj in list(old.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(old)
grids = bpy.data.collections.new('1m Grids | Under Each Model')
scene.collection.children.link(grids)

materials = []
for name, color in [('Grid Tile | A', (0.20, 0.24, 0.29, 1)), ('Grid Tile | B', (0.24, 0.28, 0.33, 1))]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = color
    materials.append(mat)

for col in list(bpy.data.collections):
    if not col.get('source_file'):
        continue
    objects = list(col.objects)
    mesh_objects = [o for o in objects if o.type == 'MESH']
    points = [o.matrix_world @ Vector(corner) for o in mesh_objects for corner in o.bound_box]
    if not points:
        continue
    min_x, max_x = min(p.x for p in points), max(p.x for p in points)
    min_y, max_y = min(p.y for p in points), max(p.y for p in points)
    min_z = min(p.z for p in points)
    nx = max(1, math.ceil(max_x - min_x - 1e-6))
    ny = max(1, math.ceil(max_y - min_y - 1e-6))
    center_x, center_y = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5
    # Center the rectangular grid on the model's XY bounds.
    floor_z = min_z - 0.01

    verts, faces = [], []
    for y in range(ny):
        for x in range(nx):
            i = len(verts)
            verts.extend([(x, y, 0), (x + 1, y, 0), (x + 1, y + 1, 0), (x, y + 1, 0)])
            faces.append((i, i + 1, i + 2, i + 3))
    mesh = bpy.data.meshes.new(f'{col.name} | {nx}x{ny}m surface')
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(materials[0])
    mesh.materials.append(materials[1])
    mesh.update()
    tile = bpy.data.objects.new(f'Grid | {nx}m x {ny}m', mesh)
    grids.objects.link(tile)
    tile.location = (center_x - nx * 0.5, center_y - ny * 0.5, floor_z)
    for idx, poly in enumerate(mesh.polygons):
        x, y = idx % nx, idx // nx
        poly.material_index = (x + y) % 2
    tile['cell_size'] = '1m x 1m'
    tile['grid_dimensions_m'] = f'{nx} x {ny}'
    tile['model_collection'] = col.name

bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Added {len(grids.objects)} one-meter grid surfaces to {blend}')



