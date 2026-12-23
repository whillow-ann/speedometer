import bpy, os, math
from mathutils import Vector

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
details=bpy.data.collections.get('City Details | Accessories')
if details is None:
    details=bpy.data.collections.new('City Details | Accessories'); bpy.context.scene.collection.children.link(details)
dest=bpy.data.collections.get('Details | Blank Cells and Trees')
if dest is None:
    dest=bpy.data.collections.new('Details | Blank Cells and Trees'); details.children.link(dest)
else:
    for obj in list(dest.objects): bpy.data.objects.remove(obj,do_unlink=True)

def getmat(name,color):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=color
    return m
tile_mats=[getmat('Details Grid | A',(0.20,0.24,0.29,1)),getmat('Details Grid | B',(0.24,0.28,0.33,1))]
trunk=getmat('Low Poly Tree | Bark',(0.34,0.22,0.13,1))
foliage=[getmat('Low Poly Tree | Leaf Green',(0.19,0.34,0.19,1)),
         getmat('Low Poly Tree | Leaf Light',(0.27,0.41,0.22,1)),
         getmat('Low Poly Tree | Leaf Shade',(0.14,0.27,0.17,1))]

# Three unoccupied 1m x 1m cells, all contained in the Details collection.
verts=[]; faces=[]
for x in range(3):
    i=len(verts); verts.extend([(x,0,-0.01),(x+1,0,-0.01),(x+1,1,-0.01),(x,1,-0.01)]); faces.append((i,i+1,i+2,i+3))
me=bpy.data.meshes.new('Three empty detail cells | 1m each'); me.from_pydata(verts,[],faces)
for m in tile_mats: me.materials.append(m)
me.update(); blank=bpy.data.objects.new('Details | 3 Empty 1m Cells',me); dest.objects.link(blank)
for i,p in enumerate(me.polygons): p.material_index=i%2
blank.location=(0,-45,0); blank['empty_cells']=3; blank['cell_size_m']=1

def add_cone(name,verts,r1,r2,depth,z,mat,components):
    bpy.ops.mesh.primitive_cone_add(vertices=verts,radius1=r1,radius2=r2,depth=depth,location=(0,0,z),rotation=(0,0,0))
    ob=bpy.context.object; ob.name=name; ob.data.materials.append(mat)
    for p in ob.data.polygons: p.use_smooth=False
    components.append(ob); return ob

def add_ico(name,radius,loc,scale,mat,components):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=radius,location=loc)
    ob=bpy.context.object; ob.name=name; ob.scale=scale; ob.data.materials.append(mat)
    components.append(ob); return ob

def finish_tree(label,components,x):
    # Add an upward-facing, zero-thickness 1m cell directly below the trunk.
    verts=[(-.5,-.5,-.01),(.5,-.5,-.01),(.5,.5,-.01),(-.5,.5,-.01)]
    mesh=bpy.data.meshes.new(label+' | bottom 1m cell'); mesh.from_pydata(verts,[],[(0,1,2,3)])
    for m in tile_mats: mesh.materials.append(m)
    mesh.polygons[0].material_index=0
    tile=bpy.data.objects.new(label+' | Grid',mesh); dest.objects.link(tile); components.append(tile)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in components: ob.select_set(True)
    active=components[0]; bpy.context.view_layer.objects.active=active
    bpy.ops.object.join()
    tree=bpy.context.object; tree.name=label+' | Tree + Bottom Grid'
    dest.objects.link(tree)
    for collection in list(tree.users_collection):
        if collection != dest:
            collection.objects.unlink(tree)
    # Set object origin at the bottom center of its grid.
    bpy.context.scene.cursor.location=(0,0,-0.01)
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    tree.location=(x,-45,0)
    tree['asset_type']='Low-Poly Tree'; tree['includes_bottom_grid']=True; tree['grid_size_m']='1 x 1'
    return tree

# Broad-canopy tree: hexagonal trunk and clustered faceted crowns.
c=[]
add_cone('Tree A | Trunk',6,.12,.08,1.15,.565,trunk,c)
add_ico('Tree A | Crown Center',.48,(0,0,1.55),(1,1,1.05),foliage[0],c)
add_ico('Tree A | Crown Left',.34,(-.22,0,1.72),(.95,.95,1),foliage[1],c)
add_ico('Tree A | Crown Right',.32,(.23,.03,1.78),(1,1,1),foliage[2],c)
tree_a=finish_tree('Low-Poly Tree A',c,5)

# Conifer: stacked low-sided tapered crowns in related greens.
c=[]
add_cone('Tree B | Trunk',6,.11,.07,1.25,.615,trunk,c)
add_cone('Tree B | Lower Crown',7,.48,0,1.05,1.18,foliage[0],c)
add_cone('Tree B | Middle Crown',7,.38,0,.92,1.72,foliage[1],c)
add_cone('Tree B | Upper Crown',7,.28,0,.76,2.18,foliage[2],c)
tree_b=finish_tree('Low-Poly Tree B',c,7)

# Preserve the non-generated status of all details as collection metadata.
details['auto_generate']=False
dest['auto_generate']=False
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=(5,-44,1)
            area.spaces.active.region_3d.view_distance=14
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Added three empty 1m cells and two low-poly tree assets under Details; trees include joined bottom grids.')



