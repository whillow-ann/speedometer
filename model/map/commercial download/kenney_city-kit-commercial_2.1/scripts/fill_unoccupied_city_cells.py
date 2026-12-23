import bpy, os, math, random
from mathutils import Vector, Matrix
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)

block_specs=[('District | 10x10 Overall',240,0),('District Block 02 | Full 10x10',253,0),('District Block 03 | Full 10x10',266,0),('District Block 04 | Full 10x10',240,13),('District Block 05 | Full 10x10',253,13)]
def descendants(c):
    for ch in c.children:
        yield ch
        yield from descendants(ch)
def find(c,fragment):return next((x for x in descendants(c) if fragment in x.name),None)
def bounds(objects):
    pts=[o.matrix_world@Vector(v) for o in objects if o.type=='MESH' for v in o.bound_box]
    if not pts:return None
    return min(p.x for p in pts),min(p.y for p in pts),max(p.x for p in pts),max(p.y for p in pts),min(p.z for p in pts)
def occupy_bbox(mask,b,bx,by):
    if not b:return
    x0=max(0,math.floor(b[0]-bx+1e-5));x1=min(10,math.ceil(b[2]-bx-1e-5))
    y0=max(0,math.floor(b[1]-by+1e-5));y1=min(10,math.ceil(b[3]-by-1e-5))
    for x in range(x0,x1):
        for y in range(y0,y1):mask.add((x,y))

# Small-footprint standard building sources that fit wholly inside a 1m cell.
standard=bpy.data.collections['Building Types | Standard']
pool=[]
for col in standard.children:
    if not col.get('source_file'):continue
    meshes=[o for o in col.objects if o.type=='MESH' and not o.name.startswith('Grid | ')]
    b=bounds(meshes)
    if meshes and b and b[2]-b[0]<=1.1 and b[3]-b[1]<=1.1:
        pool.append((col,meshes))
if not pool:raise RuntimeError('No standard building model small enough to fit a 1m cell.')

mat_a=bpy.data.materials.get('Grid Tile | A') or bpy.data.materials.new('Grid Tile | A')
mat_b=bpy.data.materials.get('Grid Tile | B') or bpy.data.materials.new('Grid Tile | B')
mat_a.diffuse_color=(.20,.24,.29,1);mat_b.diffuse_color=(.24,.28,.33,1)

def make_grid(parent,name,x,y):
    me=bpy.data.meshes.new(name+' | 1m bottom grid')
    me.from_pydata([(-.5,-.5,0),(.5,-.5,0),(.5,.5,0),(-.5,.5,0)],[],[(0,1,2,3)])
    me.materials.append(mat_a);me.materials.append(mat_b);me.update()
    ob=bpy.data.objects.new(name+' | Bottom Grid',me);parent.objects.link(ob);ob.location=(x,y,-.01)
    ob['grid_dimensions_m']='1 x 1';ob['cell_size_m']=1
    return ob

added_total=0;gap_report=[]
for block_i,(name,bx,by) in enumerate(block_specs):
    block=bpy.data.collections[name];occupied=set()
    for frag in ('Low-Poly Buildings | Random Fill','Standard Buildings | Random Fill'):
        group=find(block,frag)
        if group:
            for item in group.children:occupy_bbox(occupied,bounds(list(item.objects)),bx,by)
    corners=find(block,'Corner Details | Four 2x2 Areas')
    if corners:
        for item in descendants(corners):
            if item.get('footprint_m')=='1 x 1' or item.get('cell_position_m'):
                tile=next((o for o in item.objects if o.type=='MESH' and ('Grid' in o.name or 'grid' in o.name.lower())),None)
                if tile:
                    x=round(tile.location.x-bx-.5);y=round(tile.location.y-by-.5)
                    if 0<=x<10 and 0<=y<10:occupied.add((x,y))
    holes=[(x,y) for x in range(10) for y in range(10) if (x,y) not in occupied]
    # Preserve the low-poly core's zoning; any actual missing core cells are reported for safe larger-footprint packing.
    core=[(x,y) for x,y in holes if 2<=x<8 and 2<=y<8]
    outer=[(x,y) for x,y in holes if (x,y) not in core]
    gap_report.append((name,len(core),len(outer)))
    filler_root=find(block,'Standard Buildings | Random Fill')
    if outer and filler_root:
        newroot=bpy.data.collections.new(f'Generated Gap Fill | Block {block_i+1:02d}')
        filler_root.children.link(newroot)
        rng=random.Random(9203+block_i*1543)
        for i,(gx,gy) in enumerate(outer):
            src_col,src_objs=rng.choice(pool);px=bx+gx+.5;py=by+gy+.5
            child=bpy.data.collections.new(f'Gap Building {i+1:02d} | {src_col.name}');newroot.children.link(child)
            angle=math.radians(rng.choice((0,90,180,270)))
            # Fit the source inside a 1m cell, then center it over the cell.
            pts=[o.matrix_world@Vector(v) for o in src_objs for v in o.bound_box]
            cx=(min(p.x for p in pts)+max(p.x for p in pts))*.5;cy=(min(p.y for p in pts)+max(p.y for p in pts))*.5;z=min(p.z for p in pts)
            turn=Matrix.Rotation(angle,4,'Z')
            transform=Matrix.Translation(Vector((px,py,0))) @ turn @ Matrix.Translation(Vector((-cx,-cy,-z)))
            for src in src_objs:
                ob=src.copy();ob.data=src.data;child.objects.link(ob)
                ob.matrix_world=transform @ src.matrix_world
            make_grid(child,f'Gap Building {i+1:02d}',px,py)
            child['asset_class']='Generated Building';child['source_asset']=src_col.name;child['grid_footprint_m']='1 x 1'
            added_total+=1

print('Gaps before fill:',gap_report)
print(f'Added {added_total} 1m standard building instances to unoccupied outer cells.')
bpy.ops.wm.save_as_mainfile(filepath=blend)



