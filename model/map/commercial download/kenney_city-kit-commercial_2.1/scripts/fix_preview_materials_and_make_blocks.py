import bpy, os, math
from mathutils import Vector
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene

# Make viewport-only diffuse materials usable in Material Preview while preserving imported texture graphs.
def has_principled_surface(mat):
    if not mat.use_nodes or not mat.node_tree:return False
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    outputs=[n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
    for out in outputs:
        for link in links:
            if link.to_node==out and link.to_socket.name=='Surface' and link.from_node.type=='BSDF_PRINCIPLED':
                return True
    return False

fixed=0
for mat in bpy.data.materials:
    color=tuple(mat.diffuse_color)
    mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    # Leave image-based Kenney materials intact. For flat-color materials,
    # synchronize Principled Base Color with the color already used by Solid view.
    has_image=any(n.type=='TEX_IMAGE' for n in nodes)
    if has_image:continue
    principled=next((n for n in nodes if n.type=='BSDF_PRINCIPLED'),None)
    if principled is None:
        outputs=[n for n in nodes if n.type=='OUTPUT_MATERIAL']
        principled=nodes.new('ShaderNodeBsdfPrincipled');principled.location=(0,0)
        output=next((n for n in outputs if n.is_active_output),None)
        if output is None:output=nodes.new('ShaderNodeOutputMaterial');output.location=(260,0)
        for link in list(links):
            if link.to_node==output and link.to_socket.name=='Surface':links.remove(link)
        links.new(principled.outputs['BSDF'],output.inputs['Surface'])
    elif not principled.inputs['Base Color'].is_linked:
        principled.inputs['Base Color'].default_value=color
    else:
        continue
    principled.inputs['Roughness'].default_value=.82
    fixed+=1

blocks=bpy.data.collections.get('City Blockout | Five Blocks')
if blocks:
    for child in list(blocks.children):
        for obj in list(child.objects):bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.collections.remove(child)
    for obj in list(blocks.objects):bpy.data.objects.remove(obj,do_unlink=True)
else:
    blocks=bpy.data.collections.new('City Blockout | Five Blocks');scene.collection.children.link(blocks)

palette=[('Block | Warm Concrete',(.48,.46,.41,1)),('Block | Sandstone',(.58,.47,.32,1)),('Block | Sage',(.32,.43,.34,1)),('Block | Brick',(.48,.28,.22,1)),('Block | Blue Gray',(.32,.40,.48,1)),('Block | Roof',(.20,.23,.25,1)),('Block | Grid',(.20,.24,.29,1)),('Block | Grid Alternate',(.24,.28,.33,1))]
mats=[]
for name,color in palette:
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=color;mats.append(m)
    if not has_principled_surface(m):
        m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links;n.clear();p=n.new('ShaderNodeBsdfPrincipled');p.inputs['Base Color'].default_value=color;p.inputs['Roughness'].default_value=.82;o=n.new('ShaderNodeOutputMaterial');l.new(p.outputs['BSDF'],o.inputs['Surface'])

class Geo:
    def __init__(self):self.v=[];self.f=[];self.mi=[]
    def box(self,c,s,mi):
        x,y,z=c;hx,hy,hz=[a/2 for a in s];v=[(x-hx,y-hy,z-hz),(x+hx,y-hy,z-hz),(x+hx,y+hy,z-hz),(x-hx,y+hy,z-hz),(x-hx,y-hy,z+hz),(x+hx,y-hy,z+hz),(x+hx,y+hy,z+hz),(x-hx,y+hy,z+hz)]
        faces=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)];base=len(self.v);self.v+=v;self.f += [tuple(base+i for i in q) for q in faces];self.mi += [mi]*6
    def mesh(self,name,col,loc):
        me=bpy.data.meshes.new(name+' | Blockout Mesh');me.from_pydata(self.v,[],self.f)
        for m in mats:me.materials.append(m)
        me.update();ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.location=loc
        for p,i in zip(me.polygons,self.mi):p.material_index=i
        return ob

def make_block(name,index,geo):
    x=120+index*3.0;y=0
    c=bpy.data.collections.new(f'Block {index+1:02d} | {name}');blocks.children.link(c)
    model=geo.mesh(f'Block {index+1:02d} | {name}',c,(x+.0,y+.0,0))
    model['asset_type']='City Blockout';model['footprint_m']='2 x 2';model['includes_bottom_grid']=True
    v=[];f=[]
    for yy in range(2):
        for xx in range(2):
            k=len(v);v += [(xx-1,yy-1,0),(xx,yy-1,0),(xx,yy,0),(xx-1,yy,0)];f.append((k,k+1,k+2,k+3))
    grid=bpy.data.meshes.new(f'Block {index+1:02d} | 2x2m Grid');grid.from_pydata(v,[],f);grid.materials.append(mats[6]);grid.materials.append(mats[7]);grid.update()
    for j,p in enumerate(grid.polygons):p.material_index=j%2
    tile=bpy.data.objects.new(f'Block {index+1:02d} | 1m Cells',grid);c.objects.link(tile);tile.location=(x,y,-.01);tile['grid_dimensions_m']='2 x 2';tile['cell_size_m']=1
    c['asset_type']='City Blockout';c['footprint_m']='2 x 2';c['grid_dimensions_m']='2 x 2'

# Five modular blockout masses with varied, usable city silhouettes.
g=Geo();g.box((0,0,.85),(1.85,1.85,1.7),0);g.box((0,0,1.72),(1.65,1.65,.06),5);make_block('Compact Mid-Rise',0,g)
g=Geo();g.box((0,0,.42),(1.9,1.9,.84),1);g.box((0,0,1.18),(1.42,1.42,.72),2);g.box((0,0,1.57),(1.05,1.05,.06),5);make_block('Stepped Courtyard',1,g)
g=Geo();g.box((0,0,.28),(2,2,.56),3);g.box((-.25,.12,1.12),(1.15,1.15,1.12),0);g.box((-.25,.12,1.71),(1.0,1.0,.06),5);g.box((.58,-.35,.72),(.62,.65,.32),4);make_block('Offset Tower and Annex',2,g)
g=Geo();g.box((0,-.52,.62),(1.9,.86,1.24),4);g.box((-.52,.46,.62),(.86,1.0,1.24),2);g.box((.52,.46,.62),(.86,1.0,1.24),1);g.box((0,0,1.27),(.9,.9,.06),5);make_block('Open Court Block',3,g)
g=Geo();g.box((0,0,.24),(1.95,1.95,.48),0);g.box((-.43,-.20,.78),(1.0,1.22,.60),1);g.box((.37,.22,.92),(1.05,1.05,.88),3);g.box((.37,.22,1.39),(.88,.88,.06),5);make_block('Split Roof Cluster',4,g)

blocks['count']=5;blocks['note']='Five 2x2m modular blockout examples; each has a 1m bottom grid.'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            r=area.spaces.active.region_3d;r.view_location=(126,1,1);r.view_distance=14;r.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Connected Principled materials for {fixed} materials and created five 2x2m city blockouts.')



