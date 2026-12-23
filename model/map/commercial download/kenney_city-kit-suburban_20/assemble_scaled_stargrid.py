"""Scale Stargrid to the City Kit model block and add a few size references."""
import bpy
import os
from mathutils import Vector

BUILD_FILE = r"C:\Users\hanli\AppData\Local\Temp\stargrid_curved_blocks_build\map.blend"
ASSET_FILE = r"C:\Users\hanli\Desktop\workz\speedometer\model\map\commercial download\kenney_city-kit-commercial_2.1\Kenney_City_Kit_All_Models.blend"
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "Stargrid_Curved_Blocks new.blend")
PREVIEW = os.path.join(ROOT, "Stargrid_Curved_Blocks new_preview.png")

bpy.ops.wm.open_mainfile(filepath=BUILD_FILE)
scene = bpy.context.scene
scene.unit_settings.system = 'METRIC'
scene.unit_settings.length_unit = 'METERS'
scene.unit_settings.scale_length = 1.0

# The generator already applies its default 0.2 output scale after Boolean cuts.

asset_names = ['low-detail-building-i', 'low-detail-building-a', 'low-detail-building-wide-a']
with bpy.data.libraries.load(ASSET_FILE, link=False) as (source, target):
    missing = [name for name in asset_names if name not in source.objects]
    if missing:
        raise RuntimeError("Missing scale-reference buildings: " + ", ".join(missing))
    target.objects = asset_names

buildings = bpy.data.collections.new("Scale references | Kenney high-rise models")
scene.collection.children.link(buildings)
destinations = {
    'low-detail-building-i': (-11.34, 4.66, 0.0),
    'low-detail-building-a': (-16.60, 4.66, 0.0),
    'low-detail-building-wide-a': (47.0, 0.0, 0.0),
}
for obj in target.objects:
    if obj is None:
        continue
    buildings.objects.link(obj)
    obj.location = destinations[obj.name]
    obj["scale reference"] = "Kenney City Kit; original asset scale"

# Preserve road PBR colors for a clear preview.
for name, color in [
    ('弯路示例 | 沥青', (0.055, 0.105, 0.135, 1)),
    ('弯路示例 | 人行道', (0.58, 0.56, 0.49, 1)),
    ('弯路示例 | 路缘', (0.76, 0.72, 0.63, 1)),
]:
    material = bpy.data.materials.get(name)
    if material:
        material.diffuse_color = color
        if material.use_nodes:
            shader = material.node_tree.nodes.get('Principled BSDF')
            if shader:
                shader.inputs['Base Color'].default_value = color
                shader.inputs['Roughness'].default_value = 0.88

scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = PREVIEW
scene.render.use_file_extension = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

target_point = Vector((15.5, 0, 2.5))
bpy.ops.object.light_add(type='AREA', location=(15.5, -25, 70))
light = bpy.context.object
light.name = "Scale reference preview light"
light.data.energy = 16000
light.data.shape = 'DISK'
light.data.size = 65

bpy.ops.object.camera_add(location=(15.5, -58, 55))
camera = bpy.context.object
camera.name = "Scaled Stargrid camera"
camera.rotation_euler = (target_point - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 110
scene.camera = camera

for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.region_3d.view_location = (15.5, 0.0, 2.5)
        space.region_3d.view_distance = 85
        space.region_3d.view_perspective = 'ORTHO'
        space.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
        space.shading.type = 'MATERIAL'

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SAVED", OUT, "generator road scale 0.2", "reference buildings", len(buildings.objects))
