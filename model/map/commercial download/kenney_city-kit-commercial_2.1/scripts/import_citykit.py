import bpy
import os
import math
from mathutils import Vector

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
source = os.path.join(root, 'download files', 'Models', 'GLB format')
out = os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
files = sorted(f for f in os.listdir(source) if f.lower().endswith('.glb'))

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for col in list(bpy.data.collections):
    if col.name != 'Collection':
        bpy.data.collections.remove(col)
scene = bpy.context.scene
base = bpy.data.collections.get('Collection')
if base:
    base.name = 'City Kit | All Models'

columns = 8
spacing = 12.0
for i, filename in enumerate(files):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(source, filename))
    imported = list(set(bpy.data.objects) - before)
    if not imported:
        continue
    name = os.path.splitext(filename)[0]
    collection = bpy.data.collections.new(name)
    scene.collection.children.link(collection)
    for obj in imported:
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        collection.objects.link(obj)
    bpy.context.view_layer.update()
    points = []
    for obj in imported:
        if obj.type == 'MESH':
            points.extend(obj.matrix_world @ Vector(corner) for corner in obj.bound_box)
    if points:
        mins = Vector((min(p.x for p in points), min(p.y for p in points), min(p.z for p in points)))
        maxs = Vector((max(p.x for p in points), max(p.y for p in points), max(p.z for p in points)))
        center = (mins + maxs) * 0.5
        target = Vector(((i % columns) * spacing, -(i // columns) * spacing, 0))
        delta = target - Vector((center.x, center.y, mins.z))
        for obj in imported:
            obj.location += delta
    collection['source_file'] = filename

scene['asset_pack'] = 'Kenney City Kit Commercial 2.1'
scene['layout'] = f'{len(files)} GLB models, {columns} columns, {spacing:g} unit spacing'
bpy.ops.wm.save_as_mainfile(filepath=out)
print(f'Imported {len(files)} GLB files; saved {out}')



