import os
import bpy
from mathutils import Vector
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend');bpy.ops.wm.open_mainfile(filepath=p)
specs=[('District | 10x10 Overall',240,0),('District Block 02 | Full 10x10',253,0),('District Block 03 | Full 10x10',266,0),('District Block 04 | Full 10x10',240,13),('District Block 05 | Full 10x10',253,13)]
def desc(c):
    for q in c.children:
        yield q
        yield from desc(q)
def footprint(item,bx,by):
    dims=item.get('grid_footprint_m') or item.get('footprint_m')
    if not dims:return None
    try:w,h=[int(z.strip()) for z in dims.split('x')]
    except:return None
    pts=[o.matrix_world@Vector(v) for o in item.objects if o.type=='MESH' for v in o.bound_box]
    if not pts:return None
    cx=(min(v.x for v in pts)+max(v.x for v in pts))*.5-bx;cy=(min(v.y for v in pts)+max(v.y for v in pts))*.5-by
    x0=round(cx-w/2);y0=round(cy-h/2)
    return {(x,y) for x in range(x0,x0+w) for y in range(y0,y0+h) if 0<=x<10 and 0<=y<10}
for name,bx,by in specs:
    c=bpy.data.collections[name];occ=set()
    for frag in ['Low-Poly Buildings | Random Fill','Standard Buildings | Random Fill']:
        g=next((x for x in desc(c) if frag in x.name),None)
        if g:
            for it in desc(g):
                q=footprint(it,bx,by)
                if q:occ.update(q)
    corners=next((x for x in desc(c) if 'Corner Details | Four 2x2 Areas' in x.name),None)
    if corners:
        for it in desc(corners):
            dims=it.get('grid_footprint_m') or it.get('footprint_m')
            tile=next((o for o in it.objects if 'Grid' in o.name or 'grid' in o.name.lower()),None)
            if not dims or not tile:continue
            w,h=[int(z.strip()) for z in dims.split('x')]
            p=tile.matrix_world.translation
            x0=round(p.x-bx-w*.5);y0=round(p.y-by-h*.5)
            occ.update((x,y) for x in range(x0,x0+w) for y in range(y0,y0+h) if 0<=x<10 and 0<=y<10)
    print(name,'covered',len(occ),'gaps',sorted(set((x,y) for x in range(10) for y in range(10))-occ))



