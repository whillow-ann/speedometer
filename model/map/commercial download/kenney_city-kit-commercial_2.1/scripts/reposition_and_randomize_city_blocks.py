import bpy, os, math, random
from mathutils import Vector, Matrix
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene

districts=[bpy.data.collections['District | 10x10 Overall']]
districts += [bpy.data.collections[f'District Block {n:02d} | Full 10x10'] for n in range(2,6)]

# Restore the displaced corner-building archive to its former asset-library position.
archive=bpy.data.collections.get('Corner Buildings | Archive Outside District')
if archive:
    objs=list(archive.all_objects)
    pts=[o.matrix_world@Vector(v) for o in objs if o.type=='MESH' for v in o.bound_box]
    if pts:
        dx=110-min(p.x for p in pts);dy=0-min(p.y for p in pts)
        for o in objs:o.location+=Vector((dx,dy,0))

# Put the five complete city blocks in a free area; leave source models where they are.
destinations=[(240,0),(253,0),(266,0),(240,13),(253,13)]
current=[(90,0),(103,0),(116,0),(90,13),(103,13)]
for col,(cx,cy),(tx,ty) in zip(districts,current,destinations):
    dx,dy=tx-cx,ty-cy
    for ob in col.all_objects:ob.location+=Vector((dx,dy,0))

def descendants(col):
    for ch in col.children:
        yield ch
        yield from descendants(ch)

def find_child(col,fragment):
    return next((c for c in descendants(col) if fragment in c.name),None)

def bounds(objects):
    pts=[o.matrix_world@Vector(v) for o in objects if o.type=='MESH' for v in o.bound_box]
    if not pts:return None
    return (min(p.x for p in pts),min(p.y for p in pts),max(p.x for p in pts),max(p.y for p in pts))

def turn_collection(c,angle):
    objs=list(c.objects)
    b=bounds(objs)
    if not b or abs(angle)<1e-6:return
    x0,y0,x1,y1=b;pivot=Vector(((x0+x1)/2,(y0+y1)/2,0))
    rot=Matrix.Rotation(angle,4,'Z');xf=Matrix.Translation(pivot)@rot@Matrix.Translation(-pivot)
    for ob in objs:ob.matrix_world=xf@ob.matrix_world

def randomize_block(block,index):
    rng=random.Random(3107+index*7919)
    # Rotate each whole building around its own center while keeping its occupied footprint.
    for fragment in ('Standard Buildings | Random Fill','Low-Poly Buildings | Random Fill'):
        group=find_child(block,fragment)
        if not group:continue
        for item in group.children:
            b=bounds(list(item.objects))
            if not b:continue
            w,h=b[2]-b[0],b[3]-b[1]
            turns=(0,90,180,270) if abs(w-h)<.05 else (0,180)
            turn_collection(item,math.radians(rng.choice(turns)))

    # Shuffle the sixteen corner Details instances among the same sixteen cells,
    # then rotate them in quarter turns. Each corner remains a filled 2x2 area.
    corner=find_child(block,'Corner Details | Four 2x2 Areas')
    if corner:
        placements=[]
        for item in descendants(corner):
            if item.get('footprint_m')=='1 x 1' and item.get('source_detail'):
                tile=next((o for o in item.objects if o.type=='MESH' and ('Grid' in o.name or 'grid' in o.name.lower())),None)
                if tile:placements.append((item,tile.location.x,tile.location.y))
        if placements:
            targets=[(x,y) for _,x,y in placements];rng.shuffle(targets)
            for (item,oldx,oldy),(newx,newy) in zip(placements,targets):
                delta=Vector((newx-oldx,newy-oldy,0));angle=math.radians(rng.choice((0,90,180,270)))
                for ob in item.objects:
                    ob.location+=delta;ob.rotation_euler.z+=angle
                item['randomized_for_block']=index

for i,block in enumerate(districts):randomize_block(block,i)

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            r=area.spaces.active.region_3d;r.view_location=(258,7,0);r.view_distance=43;r.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Restored the corner-building archive to x=110, moved the full five-block layout to x=240+, and randomized building turns and corner Details per block.')



