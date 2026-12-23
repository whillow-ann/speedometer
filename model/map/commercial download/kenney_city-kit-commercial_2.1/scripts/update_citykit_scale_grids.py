import bpy
import os
import math
from mathutils import Vector

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend = os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene

# Remove old standalone grid collection and any older grid objects in model collections.
old = bpy.data.collections.get('1m Grids | Under Each Model')
if old:
    for obj in list(old.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(old)
for col in list(bpy.data.collections):
    if not col.get('source_file'):
        continue
    for obj in list(col.objects):
        if obj.name.startswith('Grid | '):
            bpy.data.objects.remove(obj, do_unlink=True)

materials = []
for name, color in [('Grid Tile | A', (0.20, 0.24, 0.29, 1)), ('Grid Tile | B', (0.24, 0.28, 0.33, 1))]:
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.diffuse_color = color
    materials.append(mat)

for col in list(bpy.data.collections):
    if not col.get('source_file'):
        continue
    mesh_objects = [o for o in col.objects if o.type == 'MESH']
    if not mesh_objects:
        continue

    # Consolidate low-detail models so their object origin can be set precisely.
    if col.name.lower().startswith('low-detail'):
        bpy.ops.object.select_all(action='DESELECT')
        for obj in mesh_objects:
            obj.select_set(True)
        bpy.context.view_layer.objects.active = mesh_objects[0]
        if len(mesh_objects) > 1:
            bpy.ops.object.join()
        model = bpy.context.view_layer.objects.active
        bpy.context.view_layer.update()
        pts = [model.matrix_world @ Vector(corner) for corner in model.bound_box]
        pivot = Vector(((min(p.x for p in pts) + max(p.x for p in pts)) * 0.5,
                        (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5,
                        min(p.z for p in pts)))
        bpy.context.scene.cursor.location = pivot
        bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
        model.scale = model.scale * 2.0
        model['scaled_from_low_detail'] = True
        bpy.context.view_layer.update()
        mesh_objects = [model]

    points = [o.matrix_world @ Vector(corner) for o in mesh_objects for corner in o.bound_box]
    min_x, max_x = min(p.x for p in points), max(p.x for p in points)
    min_y, max_y = min(p.y for p in points), max(p.y for p in points)
    min_z = min(p.z for p in points)
    nx = max(1, math.ceil(max_x - min_x - 1e-6))
    ny = max(1, math.ceil(max_y - min_y - 1e-6))
    center_x, center_y = (min_x + max_x) * 0.5, (min_y + max_y) * 0.5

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
    col.objects.link(tile)
    tile.location = (center_x - nx * 0.5, center_y - ny * 0.5, min_z - 0.01)
    for idx, poly in enumerate(mesh.polygons):
        poly.material_index = ((idx % nx) + (idx // nx)) % 2
    tile['cell_size'] = '1m x 1m'
    tile['grid_dimensions_m'] = f'{nx} x {ny}'
    tile['model_collection'] = col.name

bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Updated low-detail scales and recreated per-model grids.')



