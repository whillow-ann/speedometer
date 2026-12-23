import bpy, os, random
from mathutils import Vector
random.seed(716)
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
district=bpy.data.collections['District | 10x10 Overall']
standard_region=bpy.data.collections['Region B | Standard | 2m Border']
standard_fill=bpy.data.collections['Standard Buildings | Random Fill']
plant_examples=bpy.data.collections['Generated Plant Examples | Two Each']

corners=[('SW',90,0),('SE',98,0),('NW',90,8),('NE',98,8)]

# Clear only a previous corner-detail placement group, leaving the user's city edits intact otherwise.
old=bpy.data.collections.get('Corner Details | Four 2x2 Areas')
if old:
    def remove_tree(c):
        for ch in list(c.children):remove_tree(ch)
        for ob in list(c.objects):bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(c)
    remove_tree(old)

# Free the four marked 2x2 corner zones by moving intersecting building instances
# into a kept archive collection outside the city footprint.
archive=bpy.data.collections.get('Corner Buildings | Relocated and Kept') or bpy.data.collections.new('Corner Buildings | Relocated and Kept')
standard_region.children.link(archive)
targets=[(x,y,x+2,y+2) for _,x,y in corners]
def collection_bounds(c):
    points=[]
    for ob in c.objects:
        if ob.type=='MESH' and not ob.name.endswith('Grid'):
            points.extend(ob.matrix_world@Vector(v) for v in ob.bound_box)
    if not points:return None
    return (min(p.x for p in points),min(p.y for p in points),max(p.x for p in points),max(p.y for p in points),min(p.z for p in points))
to_move=[]
for c in list(standard_fill.children):
    b=collection_bounds(c)
    if not b:continue
    x0,y0,x1,y1,_=b
    if any(x0<tx1-1e-6 and x1>tx0+1e-6 and y0<ty1-1e-6 and y1>ty0+1e-6 for tx0,ty0,tx1,ty1 in targets):
        to_move.append((c,b))
for i,(c,b) in enumerate(to_move):
    standard_fill.children.unlink(c);archive.children.link(c)
    x0,y0,x1,y1,z0=b;cx=(x0+x1)*.5;cy=(y0+y1)*.5
    dx=110+(i%4)*4-cx;dy=-(i//4)*4-cy;dz=-z0
    for ob in c.objects:ob.location += Vector((dx,dy,dz))

# Use actual one-meter generated detail prototypes as the placement pool.
pool=[]
for c in plant_examples.children:
    if c.get('grid_dimensions_m')!='1 x 1' or c.get('asset_class')!='Generated Instance':continue
    mesh=[o for o in c.objects if o.type=='MESH']
    grid=[o for o in mesh if o.name.endswith('Grid') or 'Bottom Grid' in o.name]
    model=[o for o in mesh if o not in grid]
    if model and grid:pool.append((c,model,grid))
if not pool:raise RuntimeError('No one-meter generated Details instances were found.')

corner_root=bpy.data.collections.new('Corner Details | Four 2x2 Areas');district.children.link(corner_root)
placed=0
for label,x0,y0 in corners:
    zone=bpy.data.collections.new(f'{label} Corner | Details 2x2');corner_root.children.link(zone)
    chosen=random.sample(pool,k=min(4,len(pool)))
    random.shuffle(chosen)
    for cell_i,(src,models,grids) in enumerate(chosen):
        x=x0+(cell_i%2);y=y0+(cell_i//2);angle=random.choice((0,90,180,270))
        inst=bpy.data.collections.new(f'{label} | Detail {cell_i+1:02d} | {src.name}')
        zone.children.link(inst)
        for original in models+grids:
            ob=original.copy();ob.data=original.data;inst.objects.link(ob)
            ob.location.x=x+.5;ob.location.y=y+.5
            ob.rotation_euler.z += angle*3.141592653589793/180
        inst['asset_class']='Generated City Instance';inst['source_detail']=src.name
        inst['cell_position_m']=f'{x},{y}';inst['rotation_z_degrees']=angle;inst['footprint_m']='1 x 1'
        placed+=1
    zone['area_m']='2 x 2';zone['contents']='Four centered 1m generated Details instances'

corner_root['placement_rule']='1m generated detail tiles, centered in a 2x2 corner area; rotated in 90 degree steps'
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Placed {placed} Details instances across four 2x2 city corners; relocated {len(to_move)} overlapping buildings to a kept archive collection.')



