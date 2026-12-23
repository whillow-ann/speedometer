import bpy, os, math, random
from mathutils import Vector, Matrix

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
scene.name='Blockforge | City Block Generation'
scene['block_fill_algorithm']='Blockforge'

specs=[('District | 10x10 Overall',240,0),('District Block 02 | Full 10x10',253,0),('District Block 03 | Full 10x10',266,0),('District Block 04 | Full 10x10',240,13),('District Block 05 | Full 10x10',253,13)]

def descendants(c):
    for q in c.children:
        yield q
        yield from descendants(q)

def group_named(block,fragment):
    return next((c for c in descendants(block) if fragment in c.name),None)

def mesh_bounds(objects):
    pts=[o.matrix_world@Vector(v) for o in objects if o.type=='MESH' for v in o.bound_box]
    if not pts:return None
    return (min(p.x for p in pts),min(p.y for p in pts),max(p.x for p in pts),max(p.y for p in pts),min(p.z for p in pts))

def source_pool(category):
    result=[]
    for source in category.children:
        if not source.get('source_file'):continue
        all_meshes=[o for o in source.objects if o.type=='MESH']
        models=[o for o in all_meshes if 'Grid' not in o.name and 'grid' not in o.name.lower()]
        # Use the model together with its base grid for every building category.
        # Standard buildings can overhang their visible mesh footprint; the grid
        # is the intended ground-contact footprint and must drive packing/pivoting.
        measure=all_meshes
        b=mesh_bounds(measure)
        if not b:continue
        w=max(1,int(math.ceil((b[2]-b[0])-1e-5)));h=max(1,int(math.ceil((b[3]-b[1])-1e-5)))
        result.append((source,models,w,h,b))
    return result

standard_pool=source_pool(bpy.data.collections['Building Types | Standard'])
low_pool=source_pool(bpy.data.collections['Building Types | Low Detail'])
maze_examples=bpy.data.collections.get('Generated Plant Examples | Two Each')
maze_source=next((c for c in maze_examples.children if c.name.startswith('Generated | Manual Maze 2x2 Instance')),None) if maze_examples else None
maze_model=[o for o in maze_source.objects if o.type=='MESH' and 'Grid' not in o.name] if maze_source else []
maze_bounds=mesh_bounds(maze_model)
detail_pool=[]
if maze_examples:
    for source in maze_examples.children:
        if source is maze_source or source.get('grid_dimensions_m')!='1 x 1' or source.get('asset_class')!='Generated Instance':continue
        models=[o for o in source.objects if o.type=='MESH' and 'Grid' not in o.name and 'grid' not in o.name.lower()]
        b=mesh_bounds(models)
        if models and b:detail_pool.append((source,models,b))
if not standard_pool:raise RuntimeError('No standard building sources found.')
if not low_pool:raise RuntimeError('No low-detail building sources found.')
if not maze_source or not maze_model or not maze_bounds:raise RuntimeError('Generated 2x2 maze instance was not found.')
if len(detail_pool)<4:raise RuntimeError('Need at least four generated 1 x 1 Details assets.')

grid_a=bpy.data.materials.get('Grid Tile | A') or bpy.data.materials.new('Grid Tile | A')
grid_b=bpy.data.materials.get('Grid Tile | B') or bpy.data.materials.new('Grid Tile | B')
grid_a.diffuse_color=(.20,.24,.29,1);grid_b.diffuse_color=(.24,.28,.33,1)

def clear_generated_group(group):
    if not group:return
    for child in list(group.children):
        bpy.data.collections.remove(child,do_unlink=True)
    for obj in list(group.objects):
        bpy.data.objects.remove(obj,do_unlink=True)

def make_grid(collection,name,cx,cy,w,h):
    verts=[];faces=[]
    for y in range(h):
        for x in range(w):
            i=len(verts)
            verts.extend([(x-w/2,y-h/2,0),(x+1-w/2,y-h/2,0),(x+1-w/2,y+1-h/2,0),(x-w/2,y+1-h/2,0)])
            faces.append((i,i+1,i+2,i+3))
    mesh=bpy.data.meshes.new(name+' | Grid Mesh');mesh.from_pydata(verts,[],faces)
    mesh.materials.append(grid_a);mesh.materials.append(grid_b);mesh.update()
    for i,poly in enumerate(mesh.polygons):poly.material_index=(i//w+i%w)%2
    ob=bpy.data.objects.new(name+' | Bottom Grid',mesh);collection.objects.link(ob)
    ob.location=(cx,cy,-.01);ob['grid_footprint_m']=f'{w} x {h}'
    return ob

def duplicate_asset(source_models,source_bounds,collection,cx,cy,angle):
    x0,y0,x1,y1,z0=source_bounds
    pivot_x=(x0+x1)*.5;pivot_y=(y0+y1)*.5
    rot=Matrix.Rotation(math.radians(angle),4,'Z')
    transform=Matrix.Translation(Vector((cx,cy,0))) @ rot @ Matrix.Translation(Vector((-pivot_x,-pivot_y,0)))
    transformed=[transform@(o.matrix_world@Vector(v)) for o in source_models for v in o.bound_box]
    minz=min(p.z for p in transformed)
    transform=Matrix.Translation(Vector((0,0,-minz)))@transform
    for src in source_models:
        ob=src.copy();ob.data=src.data;collection.objects.link(ob);ob.matrix_world=transform@src.matrix_world

def fill_strip(group,block_name,strip_index,bx,by,origin_x,origin_y,seed):
    rng=random.Random(seed)
    width,height=(6,2) if strip_index in (0,1) else (2,6)
    used=[[False for _ in range(width)] for _ in range(height)]
    placements=[];used_sources=set()
    for y in range(height):
        for x in range(width):
            if used[y][x]:continue
            options=[]
            for asset in standard_pool:
                source,models,w,h,b=asset
                for angle,rw,rh in ((0,w,h),(90,h,w)):
                    if rw>width or rh>height or x+rw>width or y+rh>height:continue
                    if all(not used[yy][xx] for yy in range(y,y+rh) for xx in range(x,x+rw)):
                        options.append((asset,angle,rw,rh))
            if not options:raise RuntimeError(f'Cannot fill {block_name} strip {strip_index} at {x},{y}')
            weights=[]
            for asset,angle,rw,rh in options:
                source=asset[0]
                area=rw*rh
                # Balance footprint size with asset novelty; repeated familiar
                # buildings lose probability when another source also fits.
                weight=(1.0+area*.22)*(2.4 if source.name not in used_sources else .35)
                weights.append(weight)
            asset,angle,rw,rh=rng.choices(options,weights=weights,k=1)[0]
            used_sources.add(asset[0].name)
            for yy in range(y,y+rh):
                for xx in range(x,x+rw):used[yy][xx]=True
            placements.append((asset,angle,x,y,rw,rh))
    for i,(asset,angle,x,y,rw,rh) in enumerate(placements,1):
        source,models,sw,sh,b=asset
        tx=bx+origin_x+x+rw*.5;ty=by+origin_y+y+rh*.5
        item=bpy.data.collections.new(f'{block_name} | Strip {strip_index+1} Building {i:02d} | {source.name}')
        group.children.link(item)
        duplicate_asset(models,b,item,tx,ty,angle)
        make_grid(item,f'Strip {strip_index+1} Building {i:02d}',tx,ty,rw,rh)
        item['grid_footprint_m']=f'{rw} x {rh}';item['asset_type']='Generated Standard Building';item['source_asset']=source.name

def build_low_core(group,block_name,block_index,bx,by):
    rng=random.Random(92011+block_index*1571)
    squares=[a for a in low_pool if a[2]==3 and a[3]==3]
    wide=[a for a in low_pool if a[0].name in ('low-detail-building-wide-a','low-detail-building-wide-b')]
    three=[a for a in low_pool if a[2]==3 and a[3]==3]
    # Most blocks use four distinct 3 x 3 assets. A minority mix one 3 x 6
    # tower with two 3 x 3 low-poly buildings for a visibly different core.
    use_wide=block_index in (1,4)
    if use_wide and wide and three:
        asset=rng.choice(wide);source,models,w,h,b=asset
        item=bpy.data.collections.new(f'{block_name} | Core Wide Low Poly | {source.name}')
        group.children.link(item)
        side=rng.choice((0,1));tx=bx+2+(side*3)+1.5;ty=by+5
        duplicate_asset(models,b,item,tx,ty,90)
        make_grid(item,'Core Wide Low Poly',tx,ty,3,6)
        item['grid_footprint_m']='3 x 6';item['asset_type']='Generated Low-Poly Building';item['source_asset']=source.name
        if not three:raise RuntimeError('No 3 x 3 low-detail source available for a mixed core.')
        other=rng.choice(three);source,models,w,h,b=other
        ox=bx+2+((1-side)*3)
        for i in range(2):
            tx=ox+1.5;ty=by+2+i*3+1.5
            child=bpy.data.collections.new(f'{block_name} | Core Low Poly 3x3 {i+1} | {source.name}')
            group.children.link(child);duplicate_asset(models,b,child,tx,ty,rng.choice((0,90,180,270)))
            make_grid(child,f'Core 3x3 Low Poly {i+1}',tx,ty,3,3)
            child['grid_footprint_m']='3 x 3';child['asset_type']='Generated Low-Poly Building';child['source_asset']=source.name
    else:
        if len(squares)<4:raise RuntimeError('Need four 3 x 3 low-detail assets for the core grid.')
        for i,asset in enumerate(rng.sample(squares,4),1):
            source,models,w,h,b=asset;x=(i-1)%2;y=(i-1)//2
            tx=bx+2+x*3+1.5;ty=by+2+y*3+1.5
            item=bpy.data.collections.new(f'{block_name} | Core Low Poly {i:02d} | {source.name}')
            group.children.link(item);duplicate_asset(models,b,item,tx,ty,rng.choice((0,90,180,270)))
            make_grid(item,f'Core Low Poly {i:02d}',tx,ty,3,3)
            item['grid_footprint_m']='3 x 3';item['asset_type']='Generated Low-Poly Building';item['source_asset']=source.name

def add_maze_to_zone(zone,block_name,corner_name,bx,by,corner_x,corner_y,seed):
    clear_generated_group(zone)
    rng=random.Random(seed)
    item=bpy.data.collections.new(f'{block_name} | {corner_name} | Generated Hedge Maze 2x2')
    zone.children.link(item)
    tx=bx+corner_x+1;ty=by+corner_y+1
    duplicate_asset(maze_model,maze_bounds,item,tx,ty,rng.choice((0,90,180,270)))
    make_grid(item,'Generated Hedge Maze 2x2',tx,ty,2,2)
    item['grid_footprint_m']='2 x 2';item['asset_type']='Generated Details';item['source_asset']=maze_source.name

def fill_detail_zone(zone,block_name,corner_name,bx,by,corner_x,corner_y,assets,seed):
    clear_generated_group(zone)
    rng=random.Random(seed)
    for i,(source,models,b) in enumerate(assets):
        cx=corner_x+(i%2);cy=corner_y+(i//2)
        tx=bx+cx+.5;ty=by+cy+.5
        item=bpy.data.collections.new(f'{block_name} | {corner_name} | Detail {i+1:02d} | {source.name}')
        zone.children.link(item)
        duplicate_asset(models,b,item,tx,ty,rng.choice((0,90,180,270)))
        make_grid(item,f'{corner_name} Detail {i+1:02d}',tx,ty,1,1)
        item['footprint_m']='1 x 1';item['asset_class']='Generated City Instance';item['source_detail']=source.name
        item['cell_position_m']=f'{cx},{cy}'

corner_specs=[('SW',0,0),('SE',8,0),('NW',0,8),('NE',8,8)]
maze_rng=random.Random()
maze_plan={(bi,label):maze_rng.random()<0.20 for bi in range(len(specs)) for label,_,_ in corner_specs}
if not any(maze_plan.values()):
    # Keep at least one maze in the five-block city without forcing one per block.
    maze_plan[maze_rng.choice(list(maze_plan))]=True

filled_counts=[]
for block_index,(block_name,bx,by) in enumerate(specs):
    block=bpy.data.collections[block_name]
    low_group=group_named(block,'Low-Poly Buildings | Random Fill')
    standard_group=group_named(block,'Standard Buildings | Random Fill')
    if not low_group or not standard_group:raise RuntimeError(f'Missing building collection in {block_name}')
    clear_generated_group(low_group);clear_generated_group(standard_group)

    build_low_core(low_group,block_name,block_index,bx,by)

    # Keep the four 2 x 2 Details corners intact. Repack the four 2 x 6 edge bands
    # with standard buildings so every non-Details cell has a building and grid.
    strips=[(2,0,0),(2,8,1),(0,2,2),(8,2,3)]
    for ox,oy,si in strips:
        fill_strip(standard_group,block_name,si,bx,by,ox,oy,4403+block_index*791+si*53)

    # Rebuild all corner zones from grid-centered assets. Each corner independently
    # has a 20% maze chance; blocks are allowed to have zero, one, or several mazes.
    corner_root=group_named(block,'Corner Details | Four 2x2 Areas')
    if not corner_root:raise RuntimeError(f'Missing corner Details group in {block_name}')
    maze_corners=[spec for spec in corner_specs if maze_plan[(block_index,spec[0])]]
    detail_zone_index=0
    for label,cx,cy in corner_specs:
        zone=next((c for c in corner_root.children if label+' Corner' in c.name),None)
        if not zone:raise RuntimeError(f'Missing {label} corner in {block_name}')
        if (label,cx,cy) in maze_corners:
            add_maze_to_zone(zone,block_name,label,bx,by,cx,cy,5271+block_index*317)
        else:
            # Keep each corner locally diverse and prevent the prior cross-corner
            # transform drift from leaving holes in one zone and duplicates in another.
            detail_rng=random.Random(80051+block_index*1297+detail_zone_index*71)
            selected_details=detail_rng.sample(detail_pool,4)
            fill_detail_zone(zone,block_name,label,bx,by,cx,cy,
                selected_details,81071+block_index*157+detail_zone_index)
            detail_zone_index+=1
    filled_counts.append((block_name,len(standard_group.children),len(low_group.children),[spec[0] for spec in maze_corners]))

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            r=area.spaces.active.region_3d;r.view_location=(258,7,0);r.view_distance=43;r.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Rebuilt varied city blocks with mixed low-poly footprints, varied standard assets, and independent 20% maze chances per corner:',filled_counts)




