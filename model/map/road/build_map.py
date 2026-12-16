import bpy
from mathutils import Vector

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

def mat(name, color):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = (*color, 1)
    return m

asphalt = mat('车行道 | 深灰沥青', (0.105, 0.125, 0.145))
sidewalk = mat('人行道 | 暖灰石材', (0.58, 0.56, 0.49))
curb = mat('路缘石 | 浅石色', (0.78, 0.75, 0.66))
ground_mat = mat('底色 | 柔和绿灰', (0.22, 0.29, 0.25))
marking = mat('标线 | 米白', (0.92, 0.88, 0.72))

def box(name, loc, scale, material, bevel=0.04):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o = bpy.context.object; o.name = name; o.dimensions = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if material: o.data.materials.append(material)
    if bevel:
        mod = o.modifiers.new('柔化边缘', 'BEVEL'); mod.width = bevel; mod.segments = 2
        o.modifiers.new('加权法线', 'WEIGHTED_NORMAL')
    return o

box('展示底板', (0, 0, -0.29), (22, 22, 0.5), ground_mat, 0.18)
road_z = 0.03
road = box('路面 | 中央路口', (0, 0, road_z), (6.2, 6.2, 0.18), asphalt, 0.035)
for d in (-1, 1):
    box('路面 | 南北道路', (0, d*6, road_z), (6.2, 7, 0.18), asphalt, 0.025)
    box('路面 | 东西道路', (d*6, 0, road_z), (7, 6.2, 0.18), asphalt, 0.025)

side_z = 0.28
for d in (-1, 1):
    for s in (-1, 1):
        box('人行道 | 南北路侧', (s*3.65, d*6, side_z), (1.1, 7, 0.48), sidewalk, 0.07)
        box('人行道 | 东西路侧', (d*6, s*3.65, side_z), (7, 1.1, 0.48), sidewalk, 0.07)
        box('人行道 | 路口转角', (s*3.65, d*3.65, side_z), (1.1, 1.1, 0.48), sidewalk, 0.07)
        box('路缘 | 南北', (s*3.08, d*6, 0.13), (0.16, 7, 0.22), curb, 0.025)
        box('路缘 | 东西', (d*6, s*3.08, 0.13), (7, 0.16, 0.22), curb, 0.025)

for sign in (-1, 1):
    for i in range(7):
        x = -2.35 + i*0.78; y = -2.35 + i*0.78
        box('人行横道标线', (x, sign*4.05, 0.132), (0.48, 1, 0.018), marking, 0.015)
        box('人行横道标线', (sign*4.05, y, 0.132), (1, 0.48, 0.018), marking, 0.015)

# Real Geometry Nodes entry group on the road mesh, ready to extend.
ng = bpy.data.node_groups.new('道路网格 | 节点入口', 'GeometryNodeTree')
ng.interface.new_socket(name='几何体', in_out='INPUT', socket_type='NodeSocketGeometry')
ng.interface.new_socket(name='几何体', in_out='OUTPUT', socket_type='NodeSocketGeometry')
inp = ng.nodes.new('NodeGroupInput'); inp.location = (-220, 0)
out = ng.nodes.new('NodeGroupOutput'); out.location = (180, 0)
ng.links.new(inp.outputs['几何体'], out.inputs['几何体'])
ng.description = '道路网格节点组入口。场景将车行道、人行道和路缘分层展示。'
mod = road.modifiers.new('Geometry Nodes | 道路网格入口', 'NODES'); mod.node_group = ng

def label(name, body, loc, size):
    cu = bpy.data.curves.new(name, 'FONT'); cu.body = body; cu.size = size
    ob = bpy.data.objects.new(name, cu); bpy.context.collection.objects.link(ob)
    ob.location = loc; ob.data.materials.append(marking)
label('标题', 'ROAD  /  JUNCTION', (-8.8, 9, 0), 0.62)
label('副标题', 'LOWER CARRIAGEWAY  •  RAISED SIDEWALK', (-8.8, 8.25, 0), 0.22)

bpy.ops.object.camera_add(location=(13, -16, 22))
cam = bpy.context.object; cam.name = '展示相机'
cam.rotation_euler = (Vector((0,0,0))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type = 'ORTHO'; cam.data.ortho_scale = 26; bpy.context.scene.camera = cam
bpy.ops.object.light_add(type='AREA', location=(1, -3, 15))
light = bpy.context.object; light.name = '大面积柔光'; light.data.energy = 2400; light.data.shape = 'DISK'; light.data.size = 12
light.rotation_euler = (Vector((0,0,0))-light.location).to_track_quat('-Z','Y').to_euler()

scene = bpy.context.scene; scene.render.engine = 'CYCLES'; scene.cycles.samples = 32
scene.render.resolution_x = 1400; scene.render.resolution_y = 1400
scene.render.resolution_percentage = 100; scene.render.image_settings.file_format = 'PNG'
scene.world.color = (0.12, 0.12, 0.12); scene.view_settings.view_transform = 'AgX'
bpy.ops.object.select_all(action='DESELECT'); road.select_set(True); bpy.context.view_layer.objects.active = road
for area in bpy.context.screen.areas:
    if area.type == 'VIEW_3D': area.spaces.active.region_3d.view_perspective = 'CAMERA'
bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath('//map.blend'))
