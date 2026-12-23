"""Create only the two curved line layouts used as input to Stargrid."""
import bpy
import os

BUILD_DIR = r"C:\Users\hanli\AppData\Local\Temp\stargrid_curved_blocks_build"
os.makedirs(BUILD_DIR, exist_ok=True)
BASE_FILE = os.path.join(BUILD_DIR, "map.blend")

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.context.scene.unit_settings.system = 'METRIC'
bpy.context.scene.unit_settings.length_unit = 'METERS'
bpy.context.scene.unit_settings.scale_length = 1.0

def make_curve(name, coords):
    data = bpy.data.curves.new(name + " | centerline", 'CURVE')
    data.dimensions = '3D'
    data.resolution_u = 24
    data.bevel_depth = 0.0
    spline = data.splines.new('BEZIER')
    spline.bezier_points.add(len(coords) - 1)
    for point, co in zip(spline.bezier_points, coords):
        point.co = (*co, 0.0)
        point.handle_left_type = 'AUTO'
        point.handle_right_type = 'AUTO'
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj["Stargrid input"] = True
    return obj

# LEFT: three curved centerlines form the three sides of a real, enclosed block.
# Junction centers are about 120–160 m apart; after the 6.4 m road envelopes,
# the triangular block leaves roughly 7,000 m² of usable interior area.
make_curve("弯曲道路 A（可编辑曲线）", [(-160, 112), (-145, 85), (-130, 60), (-98, 4), (-70, -45), (-45, -90), (-30, -116)])
make_curve("弯曲道路 B（可编辑曲线）", [(-112, -112), (-85, -72), (-70, -45), (-30, -11), (0, 28), (30, 55), (58, 81)])
make_curve("弯曲道路 C（可编辑曲线）", [(82, 53), (56, 55), (30, 55), (-30, 56), (-85, 59), (-130, 60), (-165, 64)])

# RIGHT: a four-road block with an approximately 100 x 90 m interior, sized for
# plausible building footprints and streetscape spacing rather than toy scale.
make_curve("弯曲道路 D（可编辑曲线）", [(180, -82), (179, -48), (181, -4), (180, 39), (182, 82)])
make_curve("弯曲道路 E（可编辑曲线）", [(290, -82), (292, -42), (289, 3), (291, 46), (290, 82)])
make_curve("弯曲道路 F（可编辑曲线）", [(150, -50), (192, -49), (238, -51), (282, -49), (320, -50)])
make_curve("弯曲道路 G（可编辑曲线）", [(150, 50), (194, 52), (238, 49), (284, 51), (320, 50)])

# Clear, top-down starting view: this file is the editable centerline stage.
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D':
        area.spaces.active.region_3d.view_distance = 430
        area.spaces.active.region_3d.view_location = (0, 0, 0)
        area.spaces.active.region_3d.view_perspective = 'ORTHO'

bpy.ops.wm.save_as_mainfile(filepath=BASE_FILE)
print("CENTERLINES SAVED", BASE_FILE)
