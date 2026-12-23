import bpy, os
from mathutils import Vector
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend'); bpy.ops.wm.open_mainfile(filepath=p)
specs=[('District | 10x10 Overall',240,0),('District Block 02 | Full 10x10',253,0),('District Block 03 | Full 10x10',266,0),('District Block 04 | Full 10x10',240,13),('District Block 05 | Full 10x10',253,13)]
def desc(c):
 for q in c.children: yield q; yield from desc(q)
for name,bx,by in specs:
 root=bpy.data.collections[name]; print('\nBLOCK',name)
 for frag in ('Low-Poly Buildings | Random Fill','Standard Buildings | Random Fill'):
  c=next((x for x in desc(root) if frag in x.name),None)
  if c:
   for it in c.children:
    if not it.get('grid_footprint_m'): continue
    pts=[o.matrix_world@Vector(v) for o in it.objects if o.type=='MESH' and 'Grid' not in o.name for v in o.bound_box]
    if pts:
     print('BUILDING',it.name, it.get('grid_footprint_m'),'bounds',tuple(round(v,2) for v in (min(p.x for p in pts)-bx,min(p.y for p in pts)-by,max(p.x for p in pts)-bx,max(p.y for p in pts)-by)))
 corner=next((x for x in desc(root) if 'Corner Details | Four 2x2 Areas' in x.name),None)
 if corner:
  print('CORNER ROOT',corner.name,[(q.name,len(q.children)) for q in corner.children])
  for it in desc(corner):
   if it.get('grid_footprint_m')=='2 x 2':
    tile=next((o for o in it.objects if 'Grid' in o.name or 'grid' in o.name.lower()),None)
    if tile:
     p=tile.matrix_world.translation; print('MAZE',it.name,'center',round(p.x-bx,2),round(p.y-by,2))
  for it in desc(corner):
   if it.get('footprint_m')=='1 x 1':
    tiles=[o for o in it.objects if o.type=='MESH' and ('Grid' in o.name or 'grid' in o.name.lower())]
    if tiles:
     o=tiles[0]; p=o.matrix_world.translation; print('DETAIL',it.name,'tile',round(p.x-bx-.5,2),round(p.y-by-.5,2))



