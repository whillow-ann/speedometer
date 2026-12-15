import bpy
from mathutils import Vector

blend_path = bpy.path.abspath('//map.blend')
bpy.ops.wm.open_mainfile(filepath=blend_path)
origin_x = 34.0

def make_mat(name, color):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
    return m

road_mat=make_mat('弯路示例 | 沥青', (0.12,0.15,0.17))
profile_mat=make_mat('弯路示例 | 路面与人行道', (0.52,0.52,0.47))

# Cross section: raised sidewalk ledges on both sides and a lower carriageway.
profile_data=bpy.data.curves.new('弯曲道路横截面（隐藏辅助）','CURVE')
profile_data.dimensions='3D'; profile_data.resolution_u=1
profile_data.fill_mode='NONE'
poly=profile_data.splines.new('POLY')
points=[(-3.2,0.35),(-3.2,0.0),(-2.0,0.0),(-2.0,-0.18),(2.0,-0.18),(2.0,0.0),(3.2,0.0),(3.2,0.35),(3.2,-0.42),(-3.2,-0.42)]
poly.points.add(len(points)-1)
for p, (x,y) in zip(poly.points,points): p.co=(x,y,0,1)
poly.use_cyclic_u=True
profile=bpy.data.objects.new('辅助 | 道路凹形横截面',profile_data)
bpy.context.collection.objects.link(profile)
profile.location=(origin_x,0,-10)
profile.hide_render=True; profile.hide_set(True)

def path_curve(name, coords):
    data=bpy.data.curves.new(name+' | 路径','CURVE'); data.dimensions='3D'; data.resolution_u=16
    spline=data.splines.new('BEZIER'); spline.bezier_points.add(len(coords)-1)
    for bp, co in zip(spline.bezier_points,coords):
        bp.co=co; bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    obj=bpy.data.objects.new(name,data); bpy.context.collection.objects.link(obj)
    obj.location=(origin_x,0,0)
    return obj

# Both roads pass through the same central junction. Edit these paths in Curve mode.
road_a=path_curve('弯曲道路 A（可编辑曲线）', [(-12,-1.2,0),(-7,-0.4,0),(-3,0,0),(0,0,0),(4,0.35,0),(8,1.4,0),(12,2.4,0)])
road_b=path_curve('弯曲道路 B（交叉曲线）', [(0,-12,0),(0,-7,0),(0,-3,0),(0,0,0),(0,4,0),(0,8,0),(0,12,0)])

ng=bpy.data.node_groups.new('曲线道路 | 凹形车道与人行道','GeometryNodeTree')
ng.description='输入道路中心线曲线，沿曲线扫出两侧抬高、车道下沉的横截面。多条曲线可在交叉点相交。'
ng.interface.new_socket(name='几何体',in_out='INPUT',socket_type='NodeSocketGeometry')
ng.interface.new_socket(name='几何体',in_out='OUTPUT',socket_type='NodeSocketGeometry')
nodes=ng.nodes; links=ng.links
gi=nodes.new('NodeGroupInput'); gi.location=(-500,0)
oi=nodes.new('GeometryNodeObjectInfo'); oi.location=(-500,-240); oi.inputs['Object'].default_value=profile; oi.transform_space='ORIGINAL'
ctm=nodes.new('GeometryNodeCurveToMesh'); ctm.location=(-180,0); ctm.inputs['Fill Caps'].default_value=True
links.new(gi.outputs['几何体'],ctm.inputs['Curve'])
links.new(oi.outputs['Geometry'],ctm.inputs['Profile Curve'])
sm=nodes.new('GeometryNodeSetMaterial'); sm.location=(80,0); sm.inputs['Material'].default_value=profile_mat
links.new(ctm.outputs['Mesh'],sm.inputs['Geometry'])
go=nodes.new('NodeGroupOutput'); go.location=(340,0); links.new(sm.outputs['Geometry'],go.inputs['几何体'])

for obj in (road_a,road_b):
    mod=obj.modifiers.new('沿曲线生成道路','NODES'); mod.node_group=ng
    obj.data.materials.append(profile_mat)

# Labels and a visible marker for the new example.
label_data=bpy.data.curves.new('说明文字','FONT'); label_data.body='STARGRID'; label_data.size=0.9
label=bpy.data.objects.new('STARGRID | Curved Road Network',label_data); bpy.context.collection.objects.link(label)
label.location=(origin_x-11,14,0.5); label.data.materials.append(road_mat)

# Make the new pair easy to find, without changing or deleting the existing network.
bpy.ops.object.select_all(action='DESELECT')
road_a.select_set(True); bpy.context.view_layer.objects.active=road_a
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_distance=36
        area.spaces.active.region_3d.view_location=(origin_x,0,0)
        area.spaces.active.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=blend_path)
