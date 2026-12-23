import os
import bpy
from mathutils import Vector
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend');bpy.ops.wm.open_mainfile(filepath=p)
def bbox(objs):
 pts=[o.matrix_world@Vector(v) for o in objs if o.type=='MESH' for v in o.bound_box]
 if not pts:return None
 return tuple(round(v,2) for v in (min(q.x for q in pts),min(q.y for q in pts),max(q.x for q in pts),max(q.y for q in pts),min(q.z for q in pts)))
for path in ('Building Types | Standard','Building Types | Low Detail','City Details | Accessories'):
 c=bpy.data.collections[path];print('\nCATEGORY',path)
 for q in c.children:
  if q.get('source_file'):print(q.name,'fp',q.get('grid_footprint_m'),bbox(q.objects))
for path in ('Details | Non-Generated Planting','Details | Generated Assets','Details | Blank Cells and Trees','Generated Plant Examples | Two Each'):
 c=bpy.data.collections.get(path)
 if not c:continue
 print('\nCATEGORY',path,'direct',[(o.name,bbox([o])) for o in c.objects if o.type=='MESH'])
 for q in c.children:
  print(' CHILD',q.name,'props',dict(q.items()),'direct',[(o.name,bbox([o])) for o in q.objects if o.type=='MESH'])



