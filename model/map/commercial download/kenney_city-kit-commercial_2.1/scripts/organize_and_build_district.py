import bpy, os, math, random
from mathutils import Vector, Matrix

random.seed(26)
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend = os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene = bpy.context.scene

def get_or_create(name, parent=None):
    col = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if parent and col.name not in parent.children:
        parent.children.link(col)
    elif not parent and col.name not in scene.collection.children:
        scene.collection.children.link(col)
    return col

# Organize the source library into two clearly separated building categories.
standard = get_or_create('Building Types | Standard')
low = get_or_create('Building Types | Low Detail')
props = get_or_create('City Details | Accessories')
standard_cols, low_cols, prop_cols = [], [], []
for col in list(bpy.data.collections):
    if not col.get('source_file'):
        continue
    name = col.name.lower()
    if name.startswith('low-detail-building'):
        low_cols.append(col)
    elif name.startswith('building-'):
        standard_cols.append(col)
    else:
        prop_cols.append(col)

def arrange(cols, start_x, y):
    x = start_x
    for col in sorted(cols, key=lambda c: c.name):
        objs = list(col.objects)
        mesh_objs = [o for o in objs if o.type == 'MESH']
        pts = [o.matrix_world @ Vector(corner) for o in mesh_objs for corner in o.bound_box]
        if not pts:
            continue
        minx, maxx = min(p.x for p in pts), max(p.x for p in pts)
        miny, maxy = min(p.y for p in pts), max(p.y for p in pts)
        minz = min(p.z for p in pts)
        dx, dy = maxx-minx, maxy-miny
        centerx, centery = (minx+maxx)*.5, (miny+maxy)*.5
        target = Vector((x+dx*.5, y, 0))
        delta = Vector((target.x-centerx, target.y-centery, -minz))
        for obj in objs:
            obj.location += delta
        # Parent each model collection into its category collection.
        if col.name not in standard.children and col.name not in low.children and col.name not in props.children:
            (low if col in low_cols else standard if col in standard_cols else props).children.link(col)
        if col in standard_cols:
            x += dx + 2.0
        elif col in low_cols:
            x += dx + 2.0
        else:
            x += dx + 1.0

arrange(standard_cols, 0, 0)
arrange(low_cols, 0, -18)
arrange(prop_cols, 0, -32)

# Rebuild the 6 x 6 plot and its randomized, grid-snapped building copies.
plot = get_or_create('6x6 Random Plot')
for child in list(plot.children):
    bpy.data.collections.remove(child)
for obj in list(plot.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
plot_x, plot_y = 90.0, 0.0
verts, faces = [], []
for y in range(6):
    for x in range(6):
        i=len(verts); verts.extend([(x,y,0),(x+1,y,0),(x+1,y+1,0),(x,y+1,0)]); faces.append((i,i+1,i+2,i+3))
mesh=bpy.data.meshes.new('6x6 plot | 1m cells'); mesh.from_pydata(verts,[],faces)
mat=bpy.data.materials.get('District Plot | Grid') or bpy.data.materials.new('District Plot | Grid')
mat.diffuse_color=(0.16,0.20,0.17,1); mesh.materials.append(mat); mesh.update()
base=bpy.data.objects.new('Plot Surface | 6m x 6m | 1m cells',mesh); plot.objects.link(base); base.location=(plot_x,plot_y,0)
base['dimensions_m']='6 x 6'; base['cell_size_m']=1

# Build a pool of building assets (exclude accessory details).
pool=[]
for col in standard_cols+low_cols:
    models=[o for o in col.objects if o.type=='MESH' and not o.name.startswith('Grid | ')]
    pts=[o.matrix_world@Vector(c) for o in models for c in o.bound_box]
    if not pts: continue
    w=max(p.x for p in pts)-min(p.x for p in pts); d=max(p.y for p in pts)-min(p.y for p in pts)
    pool.append((col,models, max(1,math.ceil(w-1e-6)), max(1,math.ceil(d-1e-6))))

occupied=[[False]*6 for _ in range(6)]
placed=0
while not all(occupied[y][x] for y in range(6) for x in range(6)):
    empty=[(x,y) for y in range(6) for x in range(6) if not occupied[y][x]]
    random.shuffle(empty)
    did_place=False
    for ax,ay in empty:
        candidates=[]
        for asset in pool:
            _,_,w,d=asset
            for rot in (0,1):
                rw,rh=(w,d) if rot==0 else (d,w)
                if ax+rw<=6 and ay+rh<=6 and all(not occupied[yy][xx] for yy in range(ay,ay+rh) for xx in range(ax,ax+rw)):
                    candidates.append((asset,rot,rw,rh))
        if not candidates: continue
        # Prefer larger footprints, with random variation and a mix of both types.
        max_area=max(c[2]*c[3] for c in candidates)
        near=[c for c in candidates if c[2]*c[3]>=max_area-1]
        asset,rot,rw,rh=random.choice(near)
        col,models,w,d=asset
        dupcol=bpy.data.collections.new(f'Plot Building {placed+1:02d} | {col.name}')
        plot.children.link(dupcol)
        copies=[]
        points=[o.matrix_world@Vector(c) for o in models for c in o.bound_box]
        pivot=Vector(((min(p.x for p in points)+max(p.x for p in points))*.5,
                      (min(p.y for p in points)+max(p.y for p in points))*.5,
                      min(p.z for p in points)))
        angle=rot*math.pi/2
        R=Matrix.Rotation(angle,4,'Z')
        transform=Matrix.Translation(pivot) @ R @ Matrix.Translation(-pivot)
        transformed=[]
        for src in models:
            ob=src.copy(); ob.data=src.data; dupcol.objects.link(ob)
            ob.matrix_world=transform @ src.matrix_world
            copies.append(ob)
            transformed.extend(ob.matrix_world@Vector(c) for c in ob.bound_box)
        minx=min(p.x for p in transformed); miny=min(p.y for p in transformed); minz=min(p.z for p in transformed)
        delta=Vector((plot_x+ax-minx, plot_y+ay-miny, -minz))
        for ob in copies: ob.location += delta
        dupcol['asset_type']='Low Detail' if col in low_cols else 'Standard'
        dupcol['grid_footprint_m']=f'{rw} x {rh}'
        dupcol['rotation_z_degrees']=rot*90
        for yy in range(ay,ay+rh):
            for xx in range(ax,ax+rw): occupied[yy][xx]=True
        placed+=1; did_place=True; break
    if not did_place:
        break

scene['district_plot']='6m x 6m, 1m cell grid, randomized building footprints'
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Organized {len(standard_cols)} standard and {len(low_cols)} low-detail buildings; placed {placed} buildings in 6x6 plot.')



