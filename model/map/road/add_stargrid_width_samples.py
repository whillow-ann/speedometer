"""Append a second, distant sample made from the Suburban Stargrid curves."""

import bpy
import importlib.util
from pathlib import Path


ROAD_DIR = Path(__file__).resolve().parent
DEMO_BLEND = ROAD_DIR / "Stargrid_Lane_Count_Demo.blend"
TEMPLATE_BLEND = ROAD_DIR.parent / "commercial download" / "kenney_city-kit-suburban_20" / "Stargrid_Curved_Blocks new.blend"
GENERATOR_FILE = ROAD_DIR / "generate_lane_road.py"
NETWORK_OFFSET = (450.0, 0.0, 0.0)
NETWORK_SCALE = 0.5

# Each source curve has its own road width and lane count.
SAMPLES = {
    "A": (1, 2.5),
    "B": (6, 2.8),
    "C": (8, 3.1),
    "D": (4, 3.4),
    "E": (2, 3.7),
    "F": (3, 4.0),
    "G": (4, 4.3),
}
# The wider B/C crossing needs room for both far-side curbs and approach lines.
# (endpoint index, adjacent point index, additional length in world meters)
APPROACH_EXTENSIONS = {"B": (-1, -2, 27.0), "C": (0, 1, 17.0)}

bpy.ops.wm.open_mainfile(filepath=str(DEMO_BLEND))
spec = importlib.util.spec_from_file_location("stargrid_lane_generator", GENERATOR_FILE)
lane_generator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lane_generator)

curve_collection_name = "Stargrid Curves | Variable Lane Width | Far Sample"
road_collection_name = "Stargrid Roads | Variable Lane Width | Far Sample"
label_collection_name = "Labels | Variable Lane Width | Far Sample"
crosswalk_collection_name = "Crosswalks | Variable Lane Width | Far Sample"


def get_collection(name):
    collection = bpy.data.collections.get(name)
    if collection is None:
        collection = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(collection)
    return collection


curve_collection = get_collection(curve_collection_name)
road_collection = get_collection(road_collection_name)
label_collection = get_collection(label_collection_name)
crosswalk_collection = get_collection(crosswalk_collection_name)

# Re-running this file replaces only its own added sample collections.
for collection in (curve_collection, road_collection, label_collection, crosswalk_collection):
    for obj in list(collection.objects):
        bpy.data.objects.remove(obj, do_unlink=True)

with bpy.data.libraries.load(str(TEMPLATE_BLEND), link=False) as (source, target):
    curve_names = [
        name for name in source.objects
        if name.startswith("弯曲道路 ") and "（可编辑曲线）" in name
    ]
    target.objects = curve_names

source_curves = [obj for obj in target.objects if obj is not None and obj.type == "CURVE"]
source_curves.sort(key=lambda obj: obj.name)
if len(source_curves) < len(SAMPLES):
    raise RuntimeError(f"Expected at least {len(SAMPLES)} source curves, found {len(source_curves)}")

labels = []
source_curves.sort(key=lambda obj: obj.name)
curve_info = {}
for curve_obj in source_curves:
    letter = next((key for key in SAMPLES if curve_obj.name.startswith(f"弯曲道路 {key}（")), None)
    if letter is None:
        continue
    lanes, lane_width = SAMPLES[letter]
    curve_collection.objects.link(curve_obj)
    curve_obj.scale = (NETWORK_SCALE, NETWORK_SCALE, NETWORK_SCALE)
    curve_obj.location = NETWORK_OFFSET
    if letter in APPROACH_EXTENSIONS:
        end, neighbor, length = APPROACH_EXTENSIONS[letter]
        points = curve_obj.data.splines[0].bezier_points
        direction = (points[end].co - points[neighbor].co).normalized()
        points[end].co += direction * (length / NETWORK_SCALE)
    curve_obj["lane_count"] = lanes
    curve_obj["lane_width"] = lane_width
    curve_obj["source_curve"] = "Stargrid Curved Blocks new.blend"
    bpy.context.view_layer.update()
    curve_info[curve_obj.name] = (letter, lanes, lane_width)

assemblies = lane_generator.build_lane_network(
    [curve for curve in source_curves if curve.name in curve_info]
)
for curve_obj in source_curves:
    if curve_obj.name not in curve_info:
        continue
    letter, lanes, lane_width = curve_info[curve_obj.name]
    assembly = assemblies[curve_obj.name]
    prefix = f"Stargrid | {letter} | {lanes} lane(s) | {lane_width:.1f} m/lane"
    assembly["road"].name = prefix + " | carriageway"
    assembly["sidewalks"][0].name = prefix + " | sidewalk left"
    assembly["sidewalks"][1].name = prefix + " | sidewalk right"
    if assembly["lane_markings"] is not None:
        assembly["lane_markings"].name = prefix + " | lane markings"
    for road_part in assembly["all"]:
        road_collection.objects.link(road_part)
        for old_collection in list(road_part.users_collection):
            if old_collection != road_collection:
                old_collection.objects.unlink(road_part)
    if assembly.get("crosswalk") is not None:
        crosswalk_obj = assembly["crosswalk"]
        crosswalk_collection.objects.link(crosswalk_obj)
        for old_collection in list(crosswalk_obj.users_collection):
            if old_collection != crosswalk_collection:
                old_collection.objects.unlink(crosswalk_obj)

    # Keep source Bezier paths available in the Outliner, but out of the way.
    curve_obj.hide_render = True
    curve_obj.hide_set(True)
    labels.append((letter, lanes, lane_width, assembly["road"]))

legend_mat = lane_generator.get_material("Stargrid | Label", (0.08, 0.18, 0.25))
legend_data = bpy.data.curves.new("Legend | Variable lane widths", type="FONT")
legend_data.body = "STARGRID CURVES | VARIABLE WIDTH"
legend_data.size = 2.0
legend_data.materials.append(legend_mat)
legend = bpy.data.objects.new("Title | Variable lane widths", legend_data)
label_collection.objects.link(legend)
legend.location = (310.0, 65.0, 0.4)

for index, (letter, lanes, lane_width, road_obj) in enumerate(labels):
    text_data = bpy.data.curves.new(f"Legend | {letter}", type="FONT")
    text_data.body = f"{letter}  |  {lanes} lane(s)  |  {lane_width:.1f} m each"
    text_data.size = 2.0
    text_data.materials.append(legend_mat)
    text_obj = bpy.data.objects.new(f"Legend | {letter}", text_data)
    label_collection.objects.link(text_obj)
    text_obj.location = (310.0, 56.0 - index * 5.0, 0.4)

# Refresh the embedded copy, so the demo file contains the latest per-curve width input.
embedded = bpy.data.texts.get("generate_lane_road.py")
if embedded is None:
    embedded = bpy.data.texts.new("generate_lane_road.py")
else:
    embedded.clear()
embedded.write(GENERATOR_FILE.read_text(encoding="utf-8"))

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            region = area.spaces.active.region_3d
            region.view_distance = 390.0
            region.view_location = (310.0, -20.0, 0.0)
            region.view_perspective = "ORTHO"

bpy.ops.wm.save_as_mainfile(filepath=str(DEMO_BLEND))
print(f"Added {len(labels)} variable-width Stargrid roads to {DEMO_BLEND}")
