import bpy

path = bpy.path.abspath('//map.blend')
bpy.ops.wm.open_mainfile(filepath=path)

old = bpy.data.node_groups.get('道路网格 | 节点入口')
if old:
    bpy.data.node_groups.remove(old, do_unlink=True)

ng = bpy.data.node_groups.new('道路网格 | 批量道路与路口', 'GeometryNodeTree')
ng.description = '生成规则网格道路。调整道路数量、间距、宽度与人行道高度。'
interface = ng.interface
def socket(name, direction, typ, default=None, minimum=None, maximum=None):
    s = interface.new_socket(name=name, in_out=direction, socket_type=typ)
    if default is not None: s.default_value = default
    if minimum is not None: s.min_value = minimum
    if maximum is not None: s.max_value = maximum
    return s

socket('几何体', 'OUTPUT', 'NodeSocketGeometry')
socket('X方向道路数', 'INPUT', 'NodeSocketInt', 3, 1, 20)
socket('Y方向道路数', 'INPUT', 'NodeSocketInt', 3, 1, 20)
socket('道路间距', 'INPUT', 'NodeSocketFloat', 8.0, 3.0, 30.0)
socket('车道总宽', 'INPUT', 'NodeSocketFloat', 4.0, 2.0, 12.0)
socket('人行道宽', 'INPUT', 'NodeSocketFloat', 1.2, 0.3, 4.0)
socket('人行道高', 'INPUT', 'NodeSocketFloat', 0.35, 0.05, 1.5)
socket('车道下沉', 'INPUT', 'NodeSocketFloat', 0.18, 0.0, 1.0)

n, links = ng.nodes, ng.links
gi = n.new('NodeGroupInput'); gi.location=(-1000, 100)
go = n.new('NodeGroupOutput'); go.location=(1100, 100)

def mathnode(op, a, b, x, y):
    nd=n.new('ShaderNodeMath'); nd.operation=op; nd.location=(x,y)
    if hasattr(a, 'is_output'): links.new(a, nd.inputs[0])
    else: nd.inputs[0].default_value=a
    if hasattr(b, 'is_output'): links.new(b, nd.inputs[1])
    else: nd.inputs[1].default_value=b
    return nd.outputs[0]

def combine(x, y, z, pos):
    nd=n.new('ShaderNodeCombineXYZ'); nd.location=pos
    for i,v in enumerate((x,y,z)):
        if hasattr(v, 'is_output'): links.new(v, nd.inputs[i])
        else: nd.inputs[i].default_value=v
    return nd.outputs[0]

def meshgrid(count_socket, span_socket, pos):
    g=n.new('GeometryNodeMeshGrid'); g.location=pos
    g.inputs['Vertices Y'].default_value=1
    links.new(count_socket,g.inputs['Vertices X'])
    links.new(span_socket,g.inputs['Size X'])
    return g.outputs['Mesh']

def meshgrid2(nx_socket, ny_socket, sx_socket, sy_socket, pos):
    g=n.new('GeometryNodeMeshGrid'); g.location=pos
    links.new(sx_socket,g.inputs['Size X']); links.new(sy_socket,g.inputs['Size Y'])
    links.new(nx_socket,g.inputs['Vertices X']); links.new(ny_socket,g.inputs['Vertices Y'])
    return g.outputs['Mesh']

def instanced(grid, dims, offset, material, pos):
    cube=n.new('GeometryNodeMeshCube'); cube.location=(pos[0]-220,pos[1]-180)
    links.new(dims,cube.inputs['Size'])
    tr=n.new('GeometryNodeTransform'); tr.location=(pos[0],pos[1]-180)
    links.new(cube.outputs['Mesh'],tr.inputs['Geometry'])
    links.new(offset,tr.inputs['Translation'])
    sm=n.new('GeometryNodeSetMaterial'); sm.location=(pos[0]+190,pos[1]-180)
    sm.inputs['Material'].default_value=material
    links.new(tr.outputs['Geometry'],sm.inputs['Geometry'])
    ins=n.new('GeometryNodeInstanceOnPoints'); ins.location=(pos[0]+410,pos[1])
    links.new(grid,ins.inputs['Points']); links.new(sm.outputs['Geometry'],ins.inputs['Instance'])
    return ins.outputs['Instances']

spacing=gi.outputs['道路间距']
nx, ny=gi.outputs['X方向道路数'],gi.outputs['Y方向道路数']
spanx=mathnode('MULTIPLY', mathnode('SUBTRACT',nx,1,-800,500),spacing,-610,500)
spany=mathnode('MULTIPLY', mathnode('SUBTRACT',ny,1,-800,350),spacing,-610,350)
lengthx=mathnode('ADD',spanx,spacing,-420,500)
lengthy=mathnode('ADD',spany,spacing,-420,350)
gridx=meshgrid(nx,spanx,(-390,50))
gridy=meshgrid(ny,spany,(-390,-100))
rotate=n.new('GeometryNodeTransform'); rotate.location=(-120,-120)
links.new(gridy,rotate.inputs['Geometry'])
rotate.inputs['Rotation'].default_value[2]=1.57079632679
gridy=rotate.outputs['Geometry']

width=gi.outputs['车道总宽']; sw=gi.outputs['人行道宽']; sh=gi.outputs['人行道高']; drop=gi.outputs['车道下沉']
roadmat=bpy.data.materials.get('车行道 | 深灰沥青')
walkmat=bpy.data.materials.get('人行道 | 暖灰石材')
roadheight=0.16
# Cube dimensions and translations are separate so the road top aligns at -drop.
def make_surface(grid, dx, dy, height, z, material, y, offset_x=0, offset_y=0):
    dims=combine(dx,dy,height,(0,y-180))
    trans=combine(offset_x,offset_y,z,(0,y-80))
    return instanced(grid,dims,trans,material,(200,y))

# Road surface uses a thin slab whose top is exactly the lowered road level.
road_z=mathnode('MULTIPLY',drop,-1,-200,-850)
road_center=mathnode('SUBTRACT',road_z,roadheight/2,0,-850)
objects=[]
one=mathnode('SUBTRACT',ny,1,-390,-1350)
one_x=mathnode('SUBTRACT',nx,1,-390,-1550)
interval_y_span=mathnode('MULTIPLY',mathnode('MAXIMUM',mathnode('SUBTRACT',ny,2,-390,-1450),0,-200,-1450),spacing,-10,-1450)
interval_x_span=mathnode('MULTIPLY',mathnode('MAXIMUM',mathnode('SUBTRACT',nx,2,-390,-1650),0,-200,-1650),spacing,-10,-1650)
interval_y=meshgrid2(nx,one,spanx,interval_y_span,(-390,-1800))
interval_x=meshgrid2(one_x,ny,interval_x_span,spany,(-390,-1950))
junctions=meshgrid2(nx,ny,spanx,spany,(-390,-2150))
segment_length=mathnode('SUBTRACT',spacing,width,-10,-1000)
# Between-junction road pieces meet junction squares edge-to-edge. No boolean
# union is needed, and both road directions stay present without coplanar overlap.
objects.append(make_surface(interval_y,width,segment_length,roadheight,road_center,roadmat,250))
objects.append(make_surface(interval_x,segment_length,width,roadheight,road_center,roadmat,50))
objects.append(make_surface(junctions,width,width,roadheight,road_center,roadmat,-50))

# Raised sidewalk pieces only between intersections. The crossing-width gap is
# left open, then four corner platforms fill each junction quadrant.
halfroad=mathnode('MULTIPLY',width,0.5,-390,-1050)
halfsw=mathnode('MULTIPLY',sw,0.5,-390,-1200)
offset=mathnode('ADD',halfroad,halfsw,-200,-1050)
walkcenter=mathnode('MULTIPLY',sh,0.5,-200,-1200)
for sign,y in ((-1,-150), (1,-350)):
    off=mathnode('MULTIPLY',offset,sign,-10,y-150)
    segment=mathnode('SUBTRACT',mathnode('SUBTRACT',spacing,width,-200,y-220),mathnode('MULTIPLY',sw,2,-200,y-280),-10,y-220)
    objects.append(make_surface(interval_y,sw,segment,sh,walkcenter,walkmat,y,off))
    objects.append(make_surface(interval_x,segment,sw,sh,walkcenter,walkmat,y-220,0,off))

# Four raised sidewalk corners around each crossing, outside the road footprint.
corner_size=combine(sw,sw,sh,(-10,-2150))
for sx in (-1,1):
    for sy in (-1,1):
        ox=mathnode('MULTIPLY',offset,sx,190,-2200+sx*70+sy*30)
        oy=mathnode('MULTIPLY',offset,sy,190,-2200+sx*70+sy*30)
        corner=make_surface(junctions,sw,sw,sh,walkcenter,walkmat,-850+sx*80+sy*25,ox,oy)
        objects.append(corner)

join=n.new('GeometryNodeJoinGeometry'); join.location=(850,100)
for geom in objects: links.new(geom,join.inputs['Geometry'])
links.new(join.outputs['Geometry'],go.inputs['几何体'])

# Apply the procedural network to a dedicated host; keep the presentation model nearby.
host=bpy.data.objects.get('道路网格生成器')
if host is None:
    mesh=bpy.data.meshes.new('道路网格生成器输入')
    host=bpy.data.objects.new('道路网格生成器',mesh)
    bpy.context.collection.objects.link(host)
host.location=(0,0,0)
for md in list(host.modifiers): host.modifiers.remove(md)
modifier=host.modifiers.new('批量道路网格', 'NODES'); modifier.node_group=ng

# Put the generator near the original demo so it is visible in the saved file.
host.location=(0,0,0)
for ob in bpy.context.scene.objects:
    if ob != host: ob.hide_set(True)
bpy.ops.object.select_all(action='DESELECT'); host.select_set(True); bpy.context.view_layer.objects.active=host
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_distance=32
        area.spaces.active.region_3d.view_location=(12,0,0)
        area.spaces.active.region_3d.view_perspective='ORTHO'

bpy.ops.wm.save_as_mainfile(filepath=path)
