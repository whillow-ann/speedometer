import bpy
import os
from mathutils import Vector

BUILD_FILE = r"C:\Users\hanli\AppData\Local\Temp\stargrid_curved_blocks_build\map.blend"
ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "Stargrid_Curved_Blocks.blend")
PREVIEW = os.path.join(ROOT, "Stargrid_Curved_Blocks_preview.png")

bpy.ops.wm.open_mainfile(filepath=BUILD_FILE)

# Keep the file uncluttered: no showcase props, only the input curves and generated roads.
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.region_3d.view_location = (78.0, 0.0, 0.0)
        space.region_3d.view_distance = 430
        space.region_3d.view_perspective = 'ORTHO'
        space.region_3d.view_rotation = Vector((0, -0.22, -1)).to_track_quat('Z', 'Y')
        space.shading.type = 'MATERIAL'

scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 1600
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = PREVIEW
scene.render.use_file_extension = False
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'

for name, color in [
    ('弯路示例 | 沥青', (0.055, 0.105, 0.135, 1)),
    ('弯路示例 | 人行道', (0.58, 0.56, 0.49, 1)),
    ('弯路示例 | 路缘', (0.76, 0.72, 0.63, 1)),
]:
    material = bpy.data.materials.get(name)
    if material:
        material.diffuse_color = color
        material.use_nodes = True
        shader = material.node_tree.nodes.get('Principled BSDF')
        if shader:
            shader.inputs['Base Color'].default_value = color
            shader.inputs['Roughness'].default_value = 0.88

bpy.ops.object.light_add(type='AREA', location=(78, -18, 360))
light = bpy.context.object
light.name = "Preview light"
light.data.energy = 440000
light.data.shape = 'DISK'
light.data.size = 340

bpy.ops.object.camera_add(location=(78, -35, 360))
camera = bpy.context.object
camera.name = "Preview camera"
camera.rotation_euler = (Vector((78, 0, 0)) - camera.location).to_track_quat('-Z', 'Y').to_euler()
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 525
scene.camera = camera

bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("FINAL STARGRID FILE", OUT)
