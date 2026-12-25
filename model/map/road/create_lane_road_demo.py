"""Build the Stargrid lane-count demo from the existing curved Stargrid path."""

import bpy
import importlib.util
from pathlib import Path
from mathutils import Vector


ROAD_DIR = Path(__file__).resolve().parent
TEMPLATE_BLEND = ROAD_DIR.parent / "commercial download" / "kenney_city-kit-suburban_20" / "Stargrid_Curved_Blocks new.blend"
GENERATOR_FILE = ROAD_DIR / "generate_lane_road.py"
OUTPUT_BLEND = ROAD_DIR / "Stargrid_Lane_Count_Demo.blend"
TEMPLATE_CURVE_NAME = "弯曲道路 A（可编辑曲线）"
CURVE_SCALE = 0.22
LAYOUT = {
    1: Vector((0.0, 0.0, 0.0)),
    2: Vector((70.0, 0.0, 0.0)),
    3: Vector((0.0, -70.0, 0.0)),
    4: Vector((70.0, -70.0, 0.0)),
}


bpy.ops.wm.open_mainfile(filepath=str(TEMPLATE_BLEND))
template_curve = bpy.data.objects.get(TEMPLATE_CURVE_NAME)
if template_curve is None or template_curve.type != "CURVE":
    raise RuntimeError(f"Missing template curve: {TEMPLATE_CURVE_NAME}")
template_spline = template_curve.data.splines[0]
if template_spline.type != "BEZIER":
    raise RuntimeError("The Stargrid template curve must be a Bezier spline")
is_cyclic = template_spline.use_cyclic_u

control_points = []
for point in template_spline.bezier_points:
    control_points.append((
        tuple(point.co),
        tuple(point.handle_left),
        tuple(point.handle_right),
        point.handle_left_type,
        point.handle_right_type,
    ))
xs = [p[0][0] for p in control_points]
ys = [p[0][1] for p in control_points]
center = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, 0.0))

# Start clean so the new file contains only the four sample roads and their curves.
bpy.ops.wm.read_factory_settings(use_empty=True)
spec = importlib.util.spec_from_file_location("stargrid_lane_generator", GENERATOR_FILE)
lane_generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lane_generator)


def create_collection(name):
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


input_collection = create_collection("Input Curves | unhide to edit")
sample_collection = create_collection("Road Samples | 1 to 4 lanes")
label_collection = create_collection("Lane Count Labels")

for lanes, origin in LAYOUT.items():
    curve_data = bpy.data.curves.new(f"Centerline Data | {lanes} lane", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.resolution_u = 24
    spline = curve_data.splines.new("BEZIER")
    spline.bezier_points.add(len(control_points) - 1)
    spline.use_cyclic_u = is_cyclic
    for target, (co, handle_left, handle_right, left_type, right_type) in zip(spline.bezier_points, control_points):
        target.co = (Vector(co) - center) * CURVE_SCALE
        target.handle_left = (Vector(handle_left) - center) * CURVE_SCALE
        target.handle_right = (Vector(handle_right) - center) * CURVE_SCALE
        target.handle_left_type = left_type
        target.handle_right_type = right_type
    curve_obj = bpy.data.objects.new(f"Centerline | {lanes} lane", curve_data)
    input_collection.objects.link(curve_obj)
    curve_obj.location = origin
    bpy.context.view_layer.update()
    curve_obj.hide_render = True
    curve_obj.hide_set(True)
    if lanes != 1:
        curve_obj["lane_count"] = lanes
    curve_obj["source_path"] = "Copied from Stargrid curved road A"

    assembly = lane_generator.build_lane_road(curve_obj)
    assembly["road"].name = f"Stargrid Road | {lanes} lane" + (" (default)" if lanes == 1 else "")
    assembly["sidewalks"][0].name = f"Stargrid Sidewalk | {lanes} lane | left"
    assembly["sidewalks"][1].name = f"Stargrid Sidewalk | {lanes} lane | right"
    for road_part in assembly["all"]:
        sample_collection.objects.link(road_part)
        for collection in list(road_part.users_collection):
            if collection != sample_collection:
                collection.objects.unlink(road_part)

    label_data = bpy.data.curves.new(f"Label | {lanes} lane", type="FONT")
    label_data.body = f"{lanes} LANE" + (" | DEFAULT" if lanes == 1 else "")
    label_data.size = 2.5
    label_data.extrude = 0.0
    label = bpy.data.objects.new(f"Label | {lanes} lane", label_data)
    label_collection.objects.link(label)
    label.location = (origin.x - 14.0, origin.y + 31.0, 0.35)
    label_data.materials.append(lane_generator.get_material("Stargrid | Label", (0.08, 0.18, 0.25)))

generated_collection = bpy.data.collections.get(lane_generator.ROAD_COLLECTION)
if generated_collection is not None and len(generated_collection.objects) == 0:
    bpy.data.collections.remove(generated_collection)

# Keep all source curves in the Outliner but hidden to keep the sample view clean.
bpy.context.view_layer.objects.active = None
for obj in bpy.context.selected_objects:
    obj.select_set(False)

# Embed the reusable generator in the blend so the lane-count input is available there.
text = bpy.data.texts.load(str(GENERATOR_FILE))
text.name = "generate_lane_road.py"

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 1600
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
if scene.world:
    scene.world.color = (0.05, 0.05, 0.05)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 190.0
            area.spaces.active.region_3d.view_location = (35.0, -35.0, 0.0)
            area.spaces.active.region_3d.view_perspective = "ORTHO"
            area.spaces.active.region_3d.view_rotation = (1.0, 0.0, 0.0, 0.0)
            area.spaces.active.shading.type = "SOLID"
            area.spaces.active.shading.color_type = "MATERIAL"
            area.spaces.active.overlay.show_floor = False
            area.spaces.active.overlay.show_axis_x = False
            area.spaces.active.overlay.show_axis_y = False

bpy.ops.wm.save_as_mainfile(filepath=str(OUTPUT_BLEND))
print(f"Saved lane-count demo: {OUTPUT_BLEND}")
