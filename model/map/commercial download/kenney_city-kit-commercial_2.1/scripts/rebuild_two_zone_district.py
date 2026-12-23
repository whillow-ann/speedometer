import bpy, os, math, random
from mathutils import Vector, Matrix

random.seed(126)
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
plot=bpy.data.collections.get('District | 10x10 Overall')
if plot is None:
    plot=bpy.data.collections.new('District | 10x10 Overall')
    scene.collection.children.link(plot)
plot.name='District | 10x10 Overall'

def remove_tree(col):
    for child in list(col.children):
        remove_tree(child)
        bpy.data.collections.remove(child)
    for obj in list(col.objects):
        bpy.data.objects.remove(obj,do_unlink=True)
remove_tree(plot)

def new_col(name,parent):
    c=bpy.data.collections.new(name); parent.children.link(c); return c
low_region=new_col('Region A | Low-Poly | 6x6m',plot)
std_region=new_col('Region B | Standard | 2m Border',plot)
low_copies=new_col('Low-Poly Buildings | Random Fill',low_region)
std_copies=new_col('Standard Buildings | Random Fill',std_region)

def material(name,color):
    m=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color=color
    return m
mat_low=material('District Surface | Low-Poly Zone',(0.22,0.31,0.23,1))
mat_std=material('District Surface | Standard Zone',(0.30,0.29,0.24,1))

plot_x,plot_y=90.0,0.0
low_cells={(x,y) for x in range(2,8) for y in range(2,8)}
outer_cells={(x,y) for x in range(10) for y in range(10) if (x,y) not in low_cells}

def create_surface(name,cells,mat,parent):
    verts=[]; faces=[]
    for x,y in sorted(cells,key=lambda p:(p[1],p[0])):
        i=len(verts)
        verts.extend([(x,y,0),(x+1,y,0),(x+1,y+1,0),(x,y+1,0)])
        faces.append((i,i+1,i+2,i+3))
    me=bpy.data.meshes.new(name+' | 1m cells'); me.from_pydata(verts,[],faces); me.materials.append(mat); me.update()
    ob=bpy.data.objects.new(name,me); parent.objects.link(ob); ob.location=(plot_x,plot_y,-0.02)
    ob['cell_size_m']=1; ob['cell_count']=len(cells)
    return ob
create_surface('Ground | Inner Low-Poly 6x6',low_cells,mat_low,low_region)
create_surface('Ground | Outer Standard Ring 2m',outer_cells,mat_std,std_region)

def assets(prefix):
    result=[]
    for c in bpy.data.collections:
        if not c.get('source_file') or not c.name.lower().startswith(prefix): continue
        objs=[o for o in c.objects if o.type=='MESH' and not o.name.startswith('Grid | ')]
        source_grid=next((o for o in c.objects if o.type=='MESH' and o.name.startswith('Grid | ')),None)
        pts=[o.matrix_world@Vector(v) for o in objs for v in o.bound_box]
        if not pts: continue
        if source_grid:
            gp=[source_grid.matrix_world@Vector(v) for v in source_grid.bound_box]
            w=max(p.x for p in gp)-min(p.x for p in gp); h=max(p.y for p in gp)-min(p.y for p in gp)
        else:
            w=max(p.x for p in pts)-min(p.x for p in pts); h=max(p.y for p in pts)-min(p.y for p in pts)
        result.append((c,objs,source_grid,max(1,math.ceil(w-1e-6)),max(1,math.ceil(h-1e-6))))
    return result

low_pool=assets('low-detail-building')
std_pool=assets('building-')

def fill_region(pool,valid_cells,parent,label):
    occupied=set(); placed=0
    while True:
        empty=list(valid_cells-occupied)
        if not empty: break
        candidates=[]
        for ax,ay in empty:
            for entry in pool:
                _,_,_,w,h=entry
                for rot in (0,1):
                    rw,rh=(w,h) if rot==0 else (h,w)
                    target={(x,y) for x in range(ax,ax+rw) for y in range(ay,ay+rh)}
                    if target<=valid_cells and not (target&occupied):
                        candidates.append((entry,rot,rw,rh,target,ax,ay))
        if not candidates: break
        # Choose the largest currently placeable footprint globally to avoid
        # fragmenting the remaining region into unusable strips.
        max_area=max(c[2]*c[3] for c in candidates)
        choices=[c for c in candidates if c[2]*c[3]>=max_area-1]
        entry,rot,rw,rh,target,ax,ay=random.choice(choices)
        src_col,src_objs,src_grid,_,_=entry
        pts=[o.matrix_world@Vector(v) for o in src_objs for v in o.bound_box]
        pivot=Vector(((min(p.x for p in pts)+max(p.x for p in pts))*.5,
                      (min(p.y for p in pts)+max(p.y for p in pts))*.5,
                      min(p.z for p in pts)))
        rotmat=Matrix.Rotation(rot*math.pi/2,4,'Z')
        around=Matrix.Translation(pivot)@rotmat@Matrix.Translation(-pivot)
        dst=bpy.data.collections.new(f'{label} Building {placed+1:02d} | {src_col.name}')
        parent.children.link(dst)
        duplicates=[]; transformed=[]
        for src in src_objs:
            ob=src.copy(); ob.data=src.data; dst.objects.link(ob)
            ob.matrix_world=around@src.matrix_world
            duplicates.append(ob)
            transformed.extend(ob.matrix_world@Vector(v) for v in ob.bound_box)
        grid_copy=None
        if src_grid:
            grid_copy=src_grid.copy(); grid_copy.data=src_grid.data; dst.objects.link(grid_copy)
            grid_copy.matrix_world=around@src_grid.matrix_world
            transformed_grid=[grid_copy.matrix_world@Vector(v) for v in grid_copy.bound_box]
        else:
            transformed_grid=transformed
        minx=min(p.x for p in transformed_grid); miny=min(p.y for p in transformed_grid); minz=min(p.z for p in transformed_grid)
        delta=Vector((plot_x+ax-minx,plot_y+ay-miny,-0.01-minz))
        for ob in duplicates: ob.location+=delta
        if grid_copy: grid_copy.location+=delta
        # Merge the building and its bottom grid into one mesh object.
        bpy.ops.object.select_all(action='DESELECT')
        for ob in duplicates: ob.select_set(True)
        if grid_copy: grid_copy.select_set(True)
        bpy.context.view_layer.objects.active=duplicates[0]
        if len(duplicates)+(1 if grid_copy else 0)>1:
            bpy.ops.object.join()
        dst['region_type']=label; dst['source_asset']=src_col.name
        dst['grid_footprint_m']=f'{rw} x {rh}'; dst['rotation_z_degrees']=rot*90
        occupied.update(target); placed+=1
    return placed,len(occupied)

nlow,clow=fill_region(low_pool,low_cells,low_copies,'Low-Poly')
nstd,cstd=fill_region(std_pool,outer_cells,std_copies,'Standard')
scene['district_layout']='10x10m overall; central 6x6m low-poly; 2m outer border standard buildings only'
scene['district_fill_counts']=f'low-poly {nlow} buildings/{clow} cells; standard {nstd} buildings/{cstd} cells'

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_location=(plot_x+5,plot_y+5,2)
            area.spaces.active.region_3d.view_distance=21
            area.spaces.active.region_3d.view_perspective='PERSP'
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Created inner low-poly region: {nlow} buildings on {clow}/36 cells; outer standard region: {nstd} buildings on {cstd}/64 cells.')



