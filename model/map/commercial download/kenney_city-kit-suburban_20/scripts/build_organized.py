import bpy, os, math
from mathutils import Vector

root = r'C:\Users\hanli\Desktop\workz\speedometer\model\map\commercial download\kenney_city-kit-suburban_20'
src = os.path.join(root, 'download files', 'Models', 'GLB format')
out = os.path.join(root, 'Kenney_City_Kit_Suburban_Organized.blend')

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name != 'Collection': bpy.data.collections.remove(c)
scene = bpy.context.scene
base = bpy.data.collections.get('Collection')
if base:
    bpy.data.collections.remove(base)

categories = {
    '01 Buildings': lambda n: n.startswith('building-'),
    '02 Driveways': lambda n: n.startswith('driveway-'),
    '03 Fences': lambda n: n.startswith('fence'),
    '04 Paths': lambda n: n.startswith('path-'),
    '05 Planters': lambda n: n.startswith('planter'),
    '06 Trees': lambda n: n.startswith('tree-'),
}
cat_cols = {}
for name in categories:
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    cat_cols[name] = c

files = sorted(f for f in os.listdir(src) if f.lower().endswith('.glb'))
# Space each category as rows, with room determined by the largest item in that row.
for cat_idx, (cat, match) in enumerate(categories.items()):
    names = [f for f in files if match(f.lower())]
    row_x, row_y, row_depth = 0.0, 0.0, 0.0
    band_y = -cat_idx * 60.0
    for idx, filename in enumerate(names):
        bpy.ops.import_scene.gltf(filepath=os.path.join(src, filename))
        imported = list(bpy.context.selected_objects)
        item = bpy.data.collections.new(os.path.splitext(filename)[0])
        cat_cols[cat].children.link(item)
        for obj in imported:
            for old in list(obj.users_collection): old.objects.unlink(obj)
            item.objects.link(obj)
        # Bounds from imported world-space geometry
        bpy.context.view_layer.update()
        coords = [obj.matrix_world @ Vector(corner) for obj in imported if obj.type == 'MESH' for corner in obj.bound_box]
        if not coords: continue
        minx, maxx = min(v.x for v in coords), max(v.x for v in coords)
        miny, maxy = min(v.y for v in coords), max(v.y for v in coords)
        minz, maxz = min(v.z for v in coords), max(v.z for v in coords)
        dx, dy = maxx-minx, maxy-miny
        sx, sy = math.ceil(dx + 0.2), math.ceil(dy + 0.2)
        # Pack items from their actual base dimensions; only a small seam remains within each category.
        gap = 0.25
        row_limit = 42.0
        if row_x > 0 and row_x + sx > row_limit:
            row_y -= row_depth + gap
            row_x, row_depth = 0.0, 0.0
        x = row_x + sx / 2
        yy = row_y - sy / 2
        row_x += sx + gap
        row_depth = max(row_depth, sy)
        delta = Vector((x-(minx+maxx)/2, yy-(miny+maxy)/2, -minz))
        for obj in imported: obj.location += delta
        bpy.context.view_layer.update()
        # Single upward-facing quad, sized to ceil(model XY size + 0.2), directly beneath model.
        z = 0.0
        verts = [(-sx/2,-sy/2,z), (sx/2,-sy/2,z), (sx/2,sy/2,z), (-sx/2,sy/2,z)]
        mesh = bpy.data.meshes.new(os.path.splitext(filename)[0] + '_base_mesh')
        mesh.from_pydata(verts, [], [(0,1,2,3)])
        mesh.update()
        pad = bpy.data.objects.new(os.path.splitext(filename)[0] + '_base', mesh)
        item.objects.link(pad)
        pad.location = (x, yy, -0.01)
        # Keep categories separated while models within each category stay closely packed.
        shift_y = band_y
        for obj in item.objects:
            obj.location.y += shift_y
        # name and useful metadata
        pad['base_size_x'] = sx
        pad['base_size_y'] = sy
        pad['model_size_x'] = round(dx, 4)
        pad['model_size_y'] = round(dy, 4)
    # category label via collection name only

scene.render.engine = 'BLENDER_EEVEE'
scene.unit_settings.system = 'METRIC'
# Save with useful viewport framing and all objects visible.
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_distance = 130
        area.spaces.active.region_3d.view_location = (25, -135, 0)
bpy.ops.wm.save_as_mainfile(filepath=out)
print('SAVED', out, 'models', len(files))





