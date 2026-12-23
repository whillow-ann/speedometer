import bpy, os, math, bmesh
from mathutils import Vector
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
non=bpy.data.collections['Details | Non-Generated Planting']
sample_root=bpy.data.collections['Generated Plant Examples | Two Each']

def material(name,color):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name);m.diffuse_color=color;return m
leaves=[material('Plant | Deep Green',(.16,.29,.16,1)),material('Plant | Leaf Green',(.24,.39,.20,1)),material('Plant | Leaf Light',(.34,.48,.25,1))]
bark=material('Plant | Bark',(.34,.22,.13,1))

# Shrink the gray seat ring and earth well together on the prototype mesh shared by its instance.
seat=next((o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('Prototype | Circular Seat Tree Planter')),None)
if seat:
    bm=bmesh.new();bm.from_mesh(seat.data)
    for matname in ('Plant | Warm Stone','Plant | Earth'):
        ids={i for i,m in enumerate(seat.data.materials) if m and m.name==matname}
        verts={v for f in bm.faces if f.material_index in ids for v in f.verts}
        for v in verts:v.co.x*=.75;v.co.y*=.75
    bm.to_mesh(seat.data);seat.data.update();bm.free()

class Build:
    def __init__(self):self.v=[];self.f=[];self.mi=[];self.mats=[]
    def slot(self,m):
        if m not in self.mats:self.mats.append(m)
        return self.mats.index(m)
    def add(self,v,f,m):
        base=len(self.v);self.v.extend(v);self.f.extend([tuple(base+i for i in q) for q in f]);self.mi.extend([self.slot(m)]*len(f))
    def box(self,c,s,m,angle=0):
        x,y,z=c;hx,hy,hz=[v/2 for v in s];raw=[(-hx,-hy,-hz),(hx,-hy,-hz),(hx,hy,-hz),(-hx,hy,-hz),(-hx,-hy,hz),(hx,-hy,hz),(hx,hy,hz),(-hx,hy,hz)]
        co=math.cos(angle);si=math.sin(angle);v=[(x+a*co-b*si,y+a*si+b*co,z+d) for a,b,d in raw]
        self.add(v,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)
    def ico(self,c,r,m):
        x,y,z=c;rx,ry,rz=r;ph=(1+5**.5)/2;raw=[(-1,ph,0),(1,ph,0),(-1,-ph,0),(1,-ph,0),(0,-1,ph),(0,1,ph),(0,-1,-ph),(0,1,-ph),(ph,0,-1),(ph,0,1),(-ph,0,-1),(-ph,0,1)]
        v=[]
        for a,b,d in raw:l=(a*a+b*b+d*d)**.5;v.append((x+rx*a/l,y+ry*b/l,z+rz*d/l))
        f=[(0,11,5),(0,5,1),(0,1,7),(0,7,10),(0,10,11),(1,5,9),(5,11,4),(11,10,2),(10,7,6),(7,1,8),(3,9,4),(3,4,2),(3,2,6),(3,6,8),(3,8,9),(4,9,5),(2,4,11),(6,2,10),(8,6,7),(9,8,1)]
        self.add(v,f,m)
    def cone(self,c,r,h,m,n=7):
        x,y,z=c;v=[(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),z-h/2) for i in range(n)]+[(x,y,z+h/2)]
        self.add(v,[tuple(range(n-1,-1,-1))]+[(i,(i+1)%n,n) for i in range(n)],m)
    def cyl(self,c,r,h,m,n=6):
        x,y,z=c;v=[]
        for zz in (z-h/2,z+h/2):v += [(x+r*math.cos(2*math.pi*i/n),y+r*math.sin(2*math.pi*i/n),zz) for i in range(n)]
        f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        for i in range(n):j=(i+1)%n;f.append((i,j,n+j,n+i))
        self.add(v,f,m)
    def object(self,name,col,loc=(0,0,0)):
        me=bpy.data.meshes.new(name+' | Joined Mesh');me.from_pydata(self.v,[],self.f)
        for m in self.mats:me.materials.append(m)
        me.update()
        ob=bpy.data.objects.new(name,me);col.objects.link(ob);ob.location=loc
        for p,i in zip(me.polygons,self.mi):p.material_index=i
        ob['asset_class']='Non-Generated Prototype';return ob

def design(index):
    b=Build()
    if index==0:
        # Diamond parterre: four rotated clipped blocks around a soft central crown.
        for x,y,a,m in [(-.22,-.20,.78,leaves[0]),(.22,-.20,-.78,leaves[1]),(-.22,.20,-.78,leaves[1]),(.22,.20,.78,leaves[0])]:b.box((x,y,.15),(.23,.14,.22),m,a)
        b.ico((0,0,.19),(.11,.11,.13),leaves[2])
    elif index==1:
        # S-shaped planting line alternating compact cones and broad leaf clusters.
        for x,y in [(-.30,-.20),(-.15,-.05),(0,.10),(.15,.23),(.30,.08)]:
            if len(b.v)%2:b.cone((x,y,.15),.085,.28,leaves[0])
            else:b.ico((x,y,.13),(.10,.09,.10),leaves[1])
        b.cyl((-.30,-.20,.06),.018,.12,bark)
    elif index==2:
        # Cross-shaped parterre: four pairs of clipped spheres around a central gap.
        for x,y in [(-.27,0),(-.19,0),(.19,0),(.27,0),(0,-.27),(0,-.19),(0,.19),(0,.27)]:
            b.ico((x,y,.115),(.065,.065,.09),leaves[(len(b.v)//12)%3])
    elif index==3:
        # Three small topiary standards, staggered in height, with visible short stems.
        for x,y,h,r in [(-.23,-.12,.25,.085),(0,.13,.34,.105),(.23,-.10,.28,.09)]:
            b.cyl((x,y,.055),.014,.11,bark)
            b.ico((x,y,.11+h/2),(r,r,h/2),leaves[(len(b.v)//12)%3])
    else:
        # Five alternating clipped domes sweep diagonally across the cell.
        for i,(x,y) in enumerate([(-.30,-.25),(-.15,-.10),(0,.05),(.15,.20),(.30,.32)]):
            b.ico((x,y,.13 if i%2 else .16),(.085,.085,.11 if i%2 else .13),leaves[i%3])
        b.box((-.06,-.02,.025),(.66,.035,.05),leaves[0],.78)
    return b

names=['Diamond Parterre','S-curve Mixed Border','Cross Flower Bed','Triple Mini Topiary','Diagonal Dome Rhythm']
grid_a=material('Plant | Grid Cell',(.20,.24,.29,1));grid_b=material('Plant | Grid Alternate',(.24,.28,.33,1))
for i,name in enumerate(names):
    x=i*1.5;prototype=design(i).object('Prototype | New Shrub '+name,non,(x,-62,0));prototype['includes_bottom_grid']=False
    c=bpy.data.collections.new('Generated | New Shrub '+name);sample_root.children.link(c)
    model=prototype.copy();model.data=prototype.data;c.objects.link(model);model.location=(x,-72.5,0);model['asset_class']='Generated Instance'
    v=[];f=[]
    for yy in range(1):
        for xx in range(1):
            j=len(v);v.extend([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)]);f.append((j,j+1,j+2,j+3))
    me=bpy.data.meshes.new(name+' | Bottom Grid');me.from_pydata(v,[],f);me.materials.append(grid_a);me.materials.append(grid_b);me.update()
    tile=bpy.data.objects.new(name+' | 1m Bottom Grid',me);c.objects.link(tile);tile.location=(x,-72.5,-.01);tile['grid_dimensions_m']='1 x 1';tile['cell_size_m']=1
    c['asset_class']='Generated Instance';c['source_prototype']=prototype.name;c['grid_dimensions_m']='1 x 1'

sample_root['auto_generate']=False;non['asset_class']='Non-Generated Prototypes'
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':area.spaces.active.region_3d.view_location=(3,-70.5,1);area.spaces.active.region_3d.view_distance=14
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Added five new shrub prototypes and matching generated grid instances; reduced both planter circles again.')



