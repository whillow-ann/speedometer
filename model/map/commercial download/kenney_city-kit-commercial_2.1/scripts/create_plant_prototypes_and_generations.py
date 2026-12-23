import bpy, os, math
from mathutils import Vector

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
details=bpy.data.collections['City Details | Accessories']
generated=bpy.data.collections['Details | Generated Assets']
non=bpy.data.collections['Details | Non-Generated Planting']

def get_col(name,parent=None):
    c=bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent and c.name not in parent.children: parent.children.link(c)
    return c
def remove_tree(col):
    for ch in list(col.children): remove_tree(ch)
    for ob in list(col.objects): bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.collections.remove(col)
def move_obj(ob,dest):
    for c in list(ob.users_collection):
        if c!=dest:c.objects.unlink(ob)
    if ob.name not in dest.objects:dest.objects.link(ob)
def mat(name,color):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=color;return m

# Remove earlier plant drafts and their sample copies; preserve detail props and the two original trees.
for name in ['Generated Planting | Source Assets','Generated Plant Examples | Two Each','Generated Plant Examples | Two Each.001']:
    c=bpy.data.collections.get(name)
    if c:remove_tree(c)
for c in list(bpy.data.collections):
    if c.name.startswith('Generated Sample |'):
        remove_tree(c)
for ob in list(bpy.data.objects):
    if ob.type=='MESH' and (ob.name.startswith('Planting |') or ob.name.startswith('Planted Shrub |') or ob.name.startswith('Shrub |')):
        bpy.data.objects.remove(ob,do_unlink=True)

# Keep the two original trees as source assets without grids.
original_trees=[]
for ob in list(bpy.data.objects):
    if ob.type=='MESH' and ob.name in {'Low-Poly Tree A','Low-Poly Tree B'}:
        move_obj(ob,non);original_trees.append(ob)
        ob['asset_class']='Non-Generated Prototype';ob['includes_bottom_grid']=False

# Regularize the six imported detail props and three individual blank tiles at 1.5m center pitch.
props=sorted([c for c in bpy.data.collections if c.get('source_file') and c.name.startswith('detail-')],key=lambda c:c.name)
for i,c in enumerate(props):
    x=(i%3)*1.5;y=-45-(i//3)*1.5
    meshes=[o for o in c.objects if o.type=='MESH']
    pts=[o.matrix_world@Vector(v) for o in meshes for v in o.bound_box]
    if pts:
        cx=(min(p.x for p in pts)+max(p.x for p in pts))*.5;cy=(min(p.y for p in pts)+max(p.y for p in pts))*.5;z=min(p.z for p in pts)
        d=Vector((x-cx,y-cy,-.01-z))
        for o in c.objects:o.location+=d
for i in range(1,4):
    c=bpy.data.collections.get(f'Detail Blank Cell {i}')
    if c:
        for o in c.objects:o.location=((i-1)*1.5,-48,-.01)

# City-kit-like muted materials for the new low-poly botanical assets.
leaf_dark=mat('Plant | Deep Green',(0.16,.29,.16,1));leaf=mat('Plant | Leaf Green',(.24,.39,.20,1));leaf_light=mat('Plant | Leaf Light',(.34,.48,.25,1))
bark=mat('Plant | Bark',(.34,.22,.13,1));soil=mat('Plant | Earth',(.30,.20,.12,1));stone=mat('Plant | Warm Stone',(.43,.43,.39,1))

class Builder:
    def __init__(self):self.v=[];self.f=[];self.mi=[];self.mats=[]
    def slot(self,m):
        if m not in self.mats:self.mats.append(m)
        return self.mats.index(m)
    def add(self,verts,faces,m):
        base=len(self.v);self.v.extend(verts);self.f.extend([tuple(base+i for i in face) for face in faces]);self.mi.extend([self.slot(m)]*len(faces))
    def box(self,center,size,m):
        x,y,z=center;sx,sy,sz=[a*.5 for a in size]
        v=[(x-sx,y-sy,z-sz),(x+sx,y-sy,z-sz),(x+sx,y+sy,z-sz),(x-sx,y+sy,z-sz),(x-sx,y-sy,z+sz),(x+sx,y-sy,z+sz),(x+sx,y+sy,z+sz),(x-sx,y+sy,z+sz)]
        f=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)];self.add(v,f,m)
    def cylinder(self,center,radius,depth,m,n=8,r_inner=0):
        x,y,z=center;zb=z-depth*.5;zt=z+depth*.5;v=[]
        for r,zz in ((radius,zb),(radius,zt)):
            v.extend([(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),zz) for i in range(n)])
        if r_inner:
            for r,zz in ((r_inner,zt),(r_inner,zb)):
                v.extend([(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),zz) for i in range(n)])
            f=[]
            for i in range(n):j=(i+1)%n;f.extend([(i,j,n+j,n+i),(n+i,n+j,2*n+j,2*n+i),(2*n+i,2*n+j,3*n+j,3*n+i),(3*n+i,3*n+j,j,i)])
        else:
            f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
            for i in range(n):j=(i+1)%n;f.append((i,j,n+j,n+i))
        self.add(v,f,m)
    def cone(self,center,radius,depth,m,n=7):
        x,y,z=center;zb=z-depth*.5;zt=z+depth*.5
        v=[(x+radius*math.cos(2*math.pi*i/n),y+radius*math.sin(2*math.pi*i/n),zb) for i in range(n)]+[(x,y,zt)]
        f=[tuple(range(n-1,-1,-1))]+[(i,(i+1)%n,n) for i in range(n)];self.add(v,f,m)
    def ico(self,center,radii,m):
        x,y,z=center;rx,ry,rz=radii;phi=(1+5**.5)/2
        raw=[(-1,phi,0),(1,phi,0),(-1,-phi,0),(1,-phi,0),(0,-1,phi),(0,1,phi),(0,-1,-phi),(0,1,-phi),(phi,0,-1),(phi,0,1),(-phi,0,-1),(-phi,0,1)]
        v=[]
        for a,b,c in raw:
            l=(a*a+b*b+c*c)**.5;v.append((x+rx*a/l,y+ry*b/l,z+rz*c/l))
        f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
        self.add(v,f,m)
    def heart(self,zbase=0,height=.62,width=.38):
        # A low-poly heart silhouette: tilted-square shoulders, clipped V notch, pointed base.
        outline=[(0,.69),(-.18,1),(-.36,.98),(-.5,.82),(-.48,.63),(0,0),(.48,.63),(.5,.82),(.36,.98),(.18,1)]
        verts=[]
        for y in (-.055,.055):
            verts.extend([(x*width,zbase+z*height,y) for x,z in outline])
        n=len(outline);faces=[]
        for i in range(1,n-1):faces.extend([(0,i,i+1),(n,n+i+1,n+i)])
        for i in range(n):j=(i+1)%n;faces.append((i,j,n+j,n+i))
        self.add(verts,faces,leaf)
    def make(self,name,collection,location=(0,0,0)):
        me=bpy.data.meshes.new(name+' | Low Poly Mesh');me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.update()
        ob=bpy.data.objects.new(name,me);collection.objects.link(ob);ob.location=location
        for p,idx in zip(me.polygons,self.mi):p.material_index=idx
        ob['asset_class']='Non-Generated Prototype';return ob

# Remove all old botanical prototypes, then rebuild the source set cleanly in one collection.
for o in list(non.objects):
    if o.type=='MESH' and o not in original_trees:bpy.data.objects.remove(o,do_unlink=True)
for c in list(non.children):
    remove_tree(c)
non['asset_class']='Non-Generated Prototypes'

sources=[]
# Three real planting examples, as reusable prototypes without grids.
b=Builder();b.cylinder((0,0,.07),.46,.14,stone,12,.25);b.cylinder((0,0,.145),.245,.025,soil,12);b.cylinder((0,0,.39),.045,.48,bark,6);b.ico((0,0,.68),(.18,.18,.20),leaf)
sources.append(b.make('Prototype | Circular Seat Tree Planter',non))
b=Builder();b.box((0,0,.02),(.78,.78,.04),soil);b.cylinder((0,0,.28),.04,.48,bark,6);b.ico((0,0,.56),(.17,.17,.18),leaf_light)
sources.append(b.make('Prototype | Small Soil Plot Single Tree',non))
b=Builder();b.box((0,0,.02),(1.8,1.8,.04),soil)
for x,y,s in [(-.48,-.35,.8),(.42,-.34,.9),(.0,.42,.78)]:b.cylinder((x,y,.23),.035,.42,bark,6);b.ico((x,y,.48),(.14*s,.14*s,.15*s),leaf)
sources.append(b.make('Prototype | Large Grove Soil Plot',non))

# A maze source: square 2m hedge garden with one continuous serpentine route.
b=Builder();b.box((0,0,.018),(2,2,.036),soil)
hedge_h=.34;wall=.13
# perimeter walls with an entry at south and exit at north, plus interior turns.
for cx,cy,sx,sy in [(-.5,.94,1,wall),(.5,.94,1,wall),(-.94,0,wall,2),(.94,0,wall,2),(-.48,-.40,wall,1.05),(.25,-.12,1.10,wall),(.50,.40,wall,.92),(-.23,.57,.92,wall)]:
    b.box((cx,cy,.04+hedge_h/2),(sx,sy,hedge_h),leaf_dark)
# leave north edge and south edge gaps for entry/exit
sources.append(b.make('Prototype | 2m Square Hedge Maze',non))

# Heart-tree prototype; three height levels will be produced from this non-generated asset.
b=Builder();b.cylinder((0,0,.12),.035,.24,bark,6);b.heart(.24,.42,.34)
heart_source=b.make('Prototype | Heart Topiary Tree',non);sources.append(heart_source)

# Five shrub prototypes; three include a centered, connected trunk/stem.
shrub_specs=[('Round',True),('Cylinder',False),('Square',True),('Cone',False),('Cluster',True)]
shrub_sources=[]
for name,has_stem in shrub_specs:
    b=Builder()
    if has_stem:b.cylinder((0,0,.07),.022,.14,bark,6)
    if name=='Round':b.ico((0,0,.20),(.13,.13,.12),leaf_light)
    elif name=='Cylinder':b.cylinder((0,0,.16),.13,.28,leaf,10)
    elif name=='Square':b.box((0,0,.16),(.25,.25,.25),leaf_light)
    elif name=='Cone':b.cone((0,0,.16),.14,.28,leaf,7)
    else:
        b.ico((-.08,0,.17),(.11,.11,.11),leaf);b.ico((.08,0,.19),(.12,.12,.12),leaf_light);b.ico((0,.07,.17),(.11,.11,.11),leaf_dark)
    o=b.make('Prototype | '+name+' Decorative Shrub',non);shrub_sources.append(o);sources.append(o)

# Source prototypes arranged in a simple regular 1.5m catalog grid, without placement tiles.
for i,o in enumerate(sources):
    o.location=((i%4)*1.5,-57-(i//4)*1.5,0)
    o['asset_class']='Non-Generated Prototype';o['includes_bottom_grid']=False
for i,o in enumerate(original_trees):
    o.location=((i+2)*1.5,-60,0)

# Remove prior generated plant-sample folders and clear obsolete heart entries.
for c in list(bpy.data.collections):
    if c.name.startswith('Generated Sample |') or c.name.startswith('Generated Plant Examples') or c.name=='Generated Tree | Heart Crown':
        remove_tree(c)
for c in list(generated.children):
    if c.name.startswith('Generated Planting') or c.name.startswith('Generated Plant Examples'):
        remove_tree(c)

gridmat=mat('Plant | Grid Cell',(.20,.24,.29,1));gridmat2=mat('Plant | Grid Alternate',(.24,.28,.33,1))
def make_grid(name,w,h,loc,collection):
    verts=[];faces=[]
    nx,ny=int(w),int(h)
    for y in range(ny):
        for x in range(nx):
            i=len(verts);verts.extend([(x-w/2,y-h/2,0),(x+1-w/2,y-h/2,0),(x+1-w/2,y+1-h/2,0),(x-w/2,y+1-h/2,0)]);faces.append((i,i+1,i+2,i+3))
    me=bpy.data.meshes.new(name+' | '+str(nx)+'x'+str(ny)+'m Grid');me.from_pydata(verts,[],faces);me.materials.append(gridmat);me.materials.append(gridmat2);me.update()
    for i,p in enumerate(me.polygons):p.material_index=(i%nx+i//nx)%2
    ob=bpy.data.objects.new(name+' | Bottom Grid',me);collection.objects.link(ob);ob.location=(loc[0],loc[1],-.01)
    ob['cell_size_m']=1;ob['grid_dimensions_m']=f'{nx} x {ny}';return ob

sample_root=get_col('Generated Plant Examples | Two Each',generated)
def sample(source,name,loc,w=1,h=1,scale=1):
    c=bpy.data.collections.new(name);sample_root.children.link(c)
    obj=source.copy();obj.data=source.data.copy();c.objects.link(obj)
    obj.scale=(scale,scale,scale);obj.location=(loc[0],loc[1],0)
    make_grid(name,w,h,loc,c)
    c['asset_class']='Generated Instance';c['source_prototype']=source.name;c['grid_dimensions_m']=f'{w} x {h}'
    obj['asset_class']='Generated Instance'
    return c

# Three distinct heart-tree sizes; all sit centered on individual 1m cells.
for i,(height,scale) in enumerate([('Small',.75),('Medium',1.0),('Tall',1.25)]):
    sample(heart_source,f'Generated Heart Tree | {height}',(i*1.5,-65),1,1,scale)

# Two centered examples of each planting arrangement, including the 2m grove and maze grids.
plant_specs=[(sources[0],'Seat Planter',1,1),(sources[1],'Single Tree Soil Plot',1,1),(sources[2],'Three Tree Grove',2,2),(sources[3],'2m Hedge Maze',2,2)]
for r,(src,label,w,h) in enumerate(plant_specs):
    pitch=max(w,h)+.7
    for variant in range(2):
        sample(src,f'Generated {label} | {variant+1}',(variant*pitch,-68-r*3),w,h)

# Two examples of every decorative shrub; height remains around half a small tree.
for r,src in enumerate(shrub_sources):
    for variant in range(2):
        sample(src,f'Generated {src.name.replace("Prototype | ","")} | {variant+1}',(variant*1.5,-81-r*1.5),1,1)

sample_root['auto_generate']=False;generated['auto_generate']=False;non['auto_generate']=False
generated['spacing']='1.5m cell centers for 1m assets; 2m assets use larger spacing'
details['auto_generate']=False

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=(4,-73,1)
            area.spaces.active.region_3d.view_distance=21
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Created {len(sources)+len(original_trees)} non-generated source prototypes and 21 generated samples with bottom grids; regularized 6 details and 3 blank cells.')



