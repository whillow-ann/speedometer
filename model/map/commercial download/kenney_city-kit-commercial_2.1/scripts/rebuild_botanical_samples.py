import bpy, os, math, bmesh
from mathutils import Vector

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
details=bpy.data.collections['City Details | Accessories']
generated=bpy.data.collections['Details | Generated Assets']
non=bpy.data.collections['Details | Non-Generated Planting']
scene=bpy.context.scene

def getcol(name,parent=None):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent and c.name not in parent.children:parent.children.link(c)
    return c
def delete_tree(c):
    for ch in list(c.children):delete_tree(ch)
    for o in list(c.objects):bpy.data.objects.remove(o,do_unlink=True)
    bpy.data.collections.remove(c)
def material(name,color):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=color;return m

# Clear previous plant examples and old prototypes, preserving imported assets and the two original trees.
sample_root=bpy.data.collections.get('Generated Plant Examples | Two Each')
if sample_root:delete_tree(sample_root)
for c in list(bpy.data.collections):
    if c.name in {'Generated Planting | Source Assets','Generated Tree | Heart Crown'} or c.name.startswith('Generated Sample |'):
        delete_tree(c)
for o in list(non.objects):
    if o.type=='MESH' and o.name not in {'Low-Poly Tree A','Low-Poly Tree B'}:
        bpy.data.objects.remove(o,do_unlink=True)

# Reposition existing detail props and the 3 separate blank cells on a shared 1.5m center pitch.
props=sorted([c for c in bpy.data.collections if c.get('source_file') and c.name.startswith('detail-')],key=lambda c:c.name)
for i,c in enumerate(props):
    x=(i%3)*1.5;y=-45-(i//3)*1.5
    pts=[o.matrix_world@Vector(v) for o in c.objects if o.type=='MESH' for v in o.bound_box]
    if pts:
        cx=(min(p.x for p in pts)+max(p.x for p in pts))*.5;cy=(min(p.y for p in pts)+max(p.y for p in pts))*.5;z=min(p.z for p in pts)
        d=Vector((x-cx,y-cy,-.01-z))
        for o in c.objects:o.location+=d
for i in range(1,4):
    c=bpy.data.collections.get(f'Detail Blank Cell {i}')
    if c:
        for o in c.objects:o.location=((i-1)*1.5,-48,-.01)

# Remove old source drafts, then recreate correctly classified prototypes.
for o in list(non.objects):
    if o.name not in {'Low-Poly Tree A','Low-Poly Tree B'}:bpy.data.objects.remove(o,do_unlink=True)
for c in list(non.children):delete_tree(c)
non['asset_class']='Non-Generated Prototypes'

leaf_dark=material('Plant | Deep Green',(.16,.29,.16,1));leaf=material('Plant | Leaf Green',(.24,.39,.20,1));leaf_light=material('Plant | Leaf Light',(.34,.48,.25,1))
bark=material('Plant | Bark',(.34,.22,.13,1));soil=material('Plant | Earth',(.30,.20,.12,1));stone=material('Plant | Warm Stone',(.43,.43,.39,1));soil_edge=material('Plant | Soil Edge',(.22,.15,.10,1))

class MeshBuild:
    def __init__(self):self.v=[];self.f=[];self.mi=[];self.mats=[]
    def slot(self,m):
        if m not in self.mats:self.mats.append(m)
        return self.mats.index(m)
    def add(self,v,f,m):
        base=len(self.v);self.v.extend(v);self.f.extend([tuple(base+i for i in face) for face in f]);self.mi.extend([self.slot(m)]*len(f))
    def box(self,c,s,m):
        x,y,z=c;hx,hy,hz=[a*.5 for a in s]
        v=[(x-hx,y-hy,z-hz),(x+hx,y-hy,z-hz),(x+hx,y+hy,z-hz),(x-hx,y+hy,z-hz),(x-hx,y-hy,z+hz),(x+hx,y-hy,z+hz),(x+hx,y+hy,z+hz),(x-hx,y+hy,z+hz)]
        self.add(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def cyl(self,c,r,h,m,n=8,inner=0):
        x,y,z=c;v=[]
        for rr,zz in ((r,z-h/2),(r,z+h/2)):
            v += [(x+rr*math.cos(2*math.pi*i/n),y+rr*math.sin(2*math.pi*i/n),zz) for i in range(n)]
        if inner:
            for rr,zz in ((inner,z+h/2),(inner,z-h/2)):
                v += [(x+rr*math.cos(2*math.pi*i/n),y+rr*math.sin(2*math.pi*i/n),zz) for i in range(n)]
            f=[]
            for i in range(n):j=(i+1)%n;f += [(i,j,n+j,n+i),(n+i,n+j,2*n+j,2*n+i),(2*n+i,2*n+j,3*n+j,3*n+i),(3*n+i,3*n+j,j,i)]
        else:
            f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
            for i in range(n):j=(i+1)%n;f.append((i,j,n+j,n+i))
        self.add(v,f,m)
    def cone(self,c,r,h,m,n=7):
        x,y,z=c;v=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),z-h/2) for i in range(n)]+[(x,y,z+h/2)]
        self.add(v,[tuple(range(n-1,-1,-1))]+[(i,(i+1)%n,n) for i in range(n)],m)
    def ico(self,c,r,m):
        x,y,z=c;rx,ry,rz=r;phi=(1+5**.5)/2;raw=[(-1,phi,0),(1,phi,0),(-1,-phi,0),(1,-phi,0),(0,-1,phi),(0,1,phi),(0,-1,-phi),(0,1,-phi),(phi,0,-1),(phi,0,1),(-phi,0,-1),(-phi,0,1)]
        v=[]
        for a,b,d in raw:l=(a*a+b*b+d*d)**.5;v.append((x+rx*a/l,y+ry*b/l,z+rz*d/l))
        f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
        self.add(v,f,m)
    def heart(self,cx,cy,zbase,height,width,depth=.11,m=leaf):
        # Heart profile lies in XZ and faces forward along Y; its point and notch are vertical.
        outline=[(0,.68),(-.20,1),(-.38,.98),(-.50,.80),(-.45,.60),(0,0),(.45,.60),(.50,.80),(.38,.98),(.20,1)]
        v=[]
        for y in (cy-depth/2,cy+depth/2):v += [(cx+x*width,y,zbase+z*height) for x,z in outline]
        n=len(outline);f=[]
        for i in range(1,n-1):f += [(0,i,i+1),(n,n+i+1,n+i)]
        for i in range(n):j=(i+1)%n;f.append((i,j,n+j,n+i))
        self.add(v,f,m)
    def obj(self,name,col,loc=(0,0,0),asset_class='Non-Generated Prototype'):
        me=bpy.data.meshes.new(name+' | Joined Mesh');me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.update()
        o=bpy.data.objects.new(name,me);col.objects.link(o);o.location=loc
        for p,i in zip(me.polygons,self.mi):p.material_index=i
        o['asset_class']=asset_class;return o

# Source prototypes: actual planned objects, with no placement tiles.
prototypes=[]
# Seating planter, small single-tree soil bed, and three-tree bed with requested soil dimensions.
b=MeshBuild();b.cyl((0,0,.11),.46,.14,stone,12,.24);b.cyl((0,0,.19),.235,.025,soil,12);b.cyl((0,0,.37),.038,.34,bark,6);b.ico((0,0,.61),(.16,.16,.17),leaf)
prototypes.append(b.obj('Prototype | Circular Seat Tree Planter',non))
b=MeshBuild();b.box((0,0,.018),(.30,.30,.036),soil);b.box((0,0,.038),(.30,.018,.02),soil_edge)
for x,y in [(-.20,-.20),(.20,-.20),(-.20,.20),(.20,.20)]:b.cyl((x,y,.035),.022,.018,stone,6)
b.cyl((0,0,.19),.026,.30,bark,6);b.ico((0,0,.43),(.13,.13,.14),leaf_light)
prototypes.append(b.obj('Prototype | 0.3m Single Tree Soil',non))
b=MeshBuild();b.box((0,0,.018),(.50,.50,.036),soil)
for x,y,s in [(-.12,-.09,.8),(.13,-.08,.9),(0,.14,.75)]:b.cyl((x,y,.15*s+.045),.018,.27*s,bark,6);b.ico((x,y,.32*s),(.075*s,.075*s,.085*s),leaf if s<.85 else leaf_light)
prototypes.append(b.obj('Prototype | 0.5m Three Tree Soil',non))

# Non-generated heart topiary source, correctly oriented with a connected short stem.
b=MeshBuild();b.cyl((0,0,.07),.022,.14,bark,6);b.heart(0,0,.14,.36,.28)
heart_proto=b.obj('Prototype | Upright Heart Topiary',non);prototypes.append(heart_proto)

# A practical 2x2m serpentine hedge-maze prototype, kept for the user's manual layout.
b=MeshBuild();b.box((0,0,.018),(2,2,.036),soil)
hh=.34;th=.12
for cx,cy,sx,sy in [(-.5,.94,1,th),(.5,.94,1,th),(-.94,0,th,2),(.94,0,th,2),(-.48,-.40,th,1.05),(.25,-.12,1.10,th),(.50,.40,th,.92),(-.23,.57,.92,th)]:b.box((cx,cy,.04+hh/2),(sx,sy,hh),leaf_dark)
maze_proto=b.obj('Prototype | 2m Hedge Maze | Manual Layout',non);prototypes.append(maze_proto)

# Five decorative shrub source shapes; spherical, square and clustered forms have stems built into the mesh.
shrub_specs=[('Round',True),('Cylinder',False),('Square',True),('Cone',False),('Cluster',True)]
shrubs=[]
for name,stem in shrub_specs:
    b=MeshBuild()
    if stem:b.cyl((0,0,.065),.018,.13,bark,6)
    if name=='Round':b.ico((0,0,.18),(.12,.12,.105),leaf_light)
    elif name=='Cylinder':b.cyl((0,0,.14),.115,.24,leaf,10)
    elif name=='Square':b.box((0,0,.14),(.23,.23,.22),leaf_light)
    elif name=='Cone':b.cone((0,0,.14),.13,.24,leaf,7)
    else:
        b.ico((-.07,0,.15),(.10,.10,.10),leaf);b.ico((.07,0,.17),(.11,.11,.11),leaf_light);b.ico((0,.06,.15),(.10,.10,.10),leaf_dark)
    o=b.obj(f'Prototype | {name} Decorative Shrub',non);shrubs.append(o);prototypes.append(o)

# Arrange all source prototypes compactly, with the original two trees following them.
for i,o in enumerate(prototypes):
    o.location=((i%4)*1.25,-57-(i//4)*1.25,0)
    o['includes_bottom_grid']=False
for i,o in enumerate([bpy.data.objects.get('Low-Poly Tree A'),bpy.data.objects.get('Low-Poly Tree B')]):
    if o:
        for c in list(o.users_collection):
            if c!=non:c.objects.unlink(o)
        if o.name not in non.objects:non.objects.link(o)
        o.location=(2.5+i*1.25,-60,0);o['asset_class']='Non-Generated Prototype';o['includes_bottom_grid']=False

# Clean old generated samples only, leaving the blank tile and imported detail collections.
sample_root=getcol('Generated Plant Examples | Two Each',generated)
for c in list(sample_root.children):delete_tree(c)

grid_a=material('Plant | Grid Cell',(.20,.24,.29,1));grid_b=material('Plant | Grid Alternate',(.24,.28,.33,1))
def add_grid(col,name,loc,w=1,h=1):
    verts=[];faces=[]
    for y in range(int(h)):
        for x in range(int(w)):
            i=len(verts);verts += [(x-w/2,y-h/2,0),(x+1-w/2,y-h/2,0),(x+1-w/2,y+1-h/2,0),(x-w/2,y+1-h/2,0)];faces.append((i,i+1,i+2,i+3))
    me=bpy.data.meshes.new(name+' | Bottom Grid');me.from_pydata(verts,[],faces);me.materials.append(grid_a);me.materials.append(grid_b);me.update()
    for i,p in enumerate(me.polygons):p.material_index=(i%int(w)+i//int(w))%2
    ob=bpy.data.objects.new(name+' | 1m Grid',me);col.objects.link(ob);ob.location=(loc[0],loc[1],-.01);ob['grid_dimensions_m']=f'{w} x {h}';ob['cell_size_m']=1
    return ob
def generated_asset(name,builder,loc,w=1,h=1):
    c=bpy.data.collections.new(name);sample_root.children.link(c)
    o=builder.obj(name,c,(loc[0],loc[1],0),'Generated Instance');o['prototype_source']='Details | Non-Generated Planting'
    add_grid(c,name,loc,w,h);c['asset_class']='Generated Instance';c['grid_dimensions_m']=f'{w} x {h}'
    return c

def generated_from_prototype(source,name,loc,w=1,h=1):
    c=bpy.data.collections.new(name);sample_root.children.link(c)
    ob=source.copy();ob.data=source.data;c.objects.link(ob);ob.location=(loc[0],loc[1],0);ob.scale=(1,1,1)
    ob['asset_class']='Generated Instance';ob['generated_example']=True
    add_grid(c,name,loc,w,h);c['asset_class']='Generated Instance';c['source_prototype']=source.name;c['grid_dimensions_m']=f'{w} x {h}'
    return c

# Purposeful 1x1 generated compositions with plants truly centered on their cells.
def seat_variant(variant=0):
    b=MeshBuild();n=12 if variant==0 else 8
    # Compact, sit-able ring with a restrained tree well.
    b.cyl((0,0,.075),.23,.09,stone,n,.13);b.cyl((0,0,.125),.125,.02,soil,12)
    b.cyl((0,0,.32),.028,.30,bark,6);b.ico((0,0,.53),(.13,.13,.14),leaf)
    if variant: # radial seat divisions add visible craftsmanship
        for i in range(8):
            a=2*math.pi*i/8;b.box((.18*math.cos(a),.18*math.sin(a),.128),(.05,.022,.015),stone)
    return b
seat_proto=bpy.data.objects['Prototype | Circular Seat Tree Planter']
single_proto=bpy.data.objects['Prototype | 0.3m Single Tree Soil']
triple_proto=bpy.data.objects['Prototype | 0.5m Three Tree Soil']
# Reduce both concentric circles on the reusable prototype; generated instances share this mesh.
bm=bmesh.new();bm.from_mesh(seat_proto.data)
for material_name,factor in [('Plant | Warm Stone',.77),('Plant | Earth',.77)]:
    ids={i for i,m in enumerate(seat_proto.data.materials) if m and m.name==material_name}
    verts={v for f in bm.faces if f.material_index in ids for v in f.verts}
    for v in verts:v.co.x*=factor;v.co.y*=factor
bm.to_mesh(seat_proto.data);seat_proto.data.update();bm.free()
# Remove the unwanted raised strip through the center of the single-tree soil.
bm=bmesh.new();bm.from_mesh(single_proto.data)
ids={i for i,m in enumerate(single_proto.data.materials) if m and m.name=='Plant | Soil Edge'}
faces=[f for f in bm.faces if f.material_index in ids]
if faces:bmesh.ops.delete(bm,geom=faces,context='FACES')
bm.to_mesh(single_proto.data);single_proto.data.update();bm.free()
generated_from_prototype(seat_proto,'Generated | Compact Ring Seat Tree Planter',(0,-65))

def single_soil(variant=0):
    b=MeshBuild();b.box((0,0,.018),(.30,.30,.036),soil)
    if variant:
        for x,y in [(-.20,-.20),(.20,-.20),(-.20,.20),(.20,.20)]:b.cyl((x,y,.035),.022,.018,stone,6)
    b.cyl((0,0,.19),.025,.30,bark,6);b.ico((0,0,.43),(.13,.13,.14),leaf_light)
    return b
generated_from_prototype(single_proto,'Generated | Single Tree 0.3m Soil Bed',(1.35,-65))

def triple_soil(variant=0):
    b=MeshBuild();b.box((0,0,.018),(.50,.50,.036),soil)
    positions=[(-.13,-.08),(.13,-.08),(0,.14)] if variant==0 else [(-.14,.12),(.14,.10),(0,-.14)]
    for i,(x,y) in enumerate(positions):
        h=[.24,.29,.22][(i+variant)%3];b.cyl((x,y,.04+h/2),.016,h,bark,6);b.ico((x,y,.06+h),(.065,.065,.075),leaf if i%2 else leaf_light)
    return b
generated_from_prototype(triple_proto,'Generated | Three Tree 0.5m Soil Bed',(2.7,-65))

# One 1x1 heart-topiary composition: three connected stems, three distinct canopy heights.
def heart_trio():
    b=MeshBuild()
    # Three upright heart crowns at three heights, with only a short stem visible.
    for x,y,h,w in [(-.22,-.06,.18,.23),(0,.08,.24,.29),(.22,-.06,.205,.25)]:
        b.cyl((x,y,.024),.014,.048,bark,6)
        b.heart(x,y,.048,h,w,.09,leaf_light if h==.24 else leaf)
    return b
generated_asset('Generated | Three-Height Heart Topiary Trio',heart_trio(),(4.05,-65))

# Five different, deliberately composed shrub treatments; several carry centered stems.
def shrub_design(kind,variant=0):
    b=MeshBuild()
    # Five new, distinct low-poly planting patterns that use most of their 1m cell.
    if kind=='Round':
        # Six rounded plants in a floral ring with a raised center crown.
        for i in range(6):
            a=i*math.tau/6
            b.ico((.28*math.cos(a),.28*math.sin(a),.115),(.105,.105,.10),[leaf,leaf_light,leaf_dark][i%3])
        b.ico((0,0,.21),(.11,.11,.14),leaf_light)
    elif kind=='Cylinder':
        # Broad 2x2 parterre, alternating square and rounded clipped shrubs.
        for i,(x,y) in enumerate([(-.22,-.22),(.22,-.22),(-.22,.22),(.22,.22)]):
            if i%2:b.ico((x,y,.17),(.13,.13,.13),leaf_light)
            else:b.box((x,y,.145),(.25,.25,.23),leaf if i==0 else leaf_dark)
    elif kind=='Square':
        # A winding clipped hedge line with round marker shrubs at each turn.
        for x,y,z in [(-.30,-.24,.14),(-.12,-.24,.14),(-.12,-.05,.14),(.08,-.05,.14),(.08,.15,.14),(.28,.15,.14)]:
            b.box((x,y,z),(.16,.14,.22),leaf if x<0 else leaf_dark)
        for x,y in [(-.30,.02),(.28,-.18)]:b.ico((x,y,.11),(.085,.085,.085),leaf_light)
    elif kind=='Cone':
        # A diagonal trio of miniature conifers with broad low fillers.
        for i,(x,y,h,r) in enumerate([(-.25,-.22,.30,.095),(0,0,.38,.12),(.25,.22,.32,.10)]):
            b.cone((x,y,h/2),r,h,leaf_dark if i==1 else leaf,7)
        for x,y in [(-.27,.20),(.24,-.20)]:b.ico((x,y,.08),(.075,.075,.07),leaf_light)
    else:
        # Layered crescent: clustered round crowns in a low-to-high arc.
        for x,y,r,z,m in [(-.31,-.18,.09,.10,leaf_dark),(-.19,.04,.11,.13,leaf),(-.04,.22,.12,.16,leaf_light),(.14,.20,.11,.14,leaf),(.29,.02,.10,.12,leaf_dark),(.32,-.22,.085,.10,leaf_light)]:
            b.ico((x,y,z),(r,r,r),m)
    return b
shrub_names=['Round','Cylinder','Square','Cone','Cluster']
shrub_slots=[(0,-71),(1.5,-71),(3,-71),(4.5,-71),(6,-71)]
for kind,loc in zip(shrub_names,shrub_slots):
    generated_asset(f'Generated | New {kind} Shrub Composition',shrub_design(kind,0),loc)

# Explicitly keep the maze as a manual prototype and omit generated maze samples.
maze_proto['asset_class']='Non-Generated Prototype | Manual Layout'
non['asset_class']='Non-Generated Prototypes';generated['asset_class']='Generated Instances'
details['auto_generate']=False;sample_root['auto_generate']=False

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_location=(3,-68,1);area.spaces.active.region_3d.view_distance=14
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Rebuilt plant catalog: three matched generated planting items, a 1x1 three-heart topiary, and five distinct composed shrub arrays. No generated maze; all samples include centered grids.')



