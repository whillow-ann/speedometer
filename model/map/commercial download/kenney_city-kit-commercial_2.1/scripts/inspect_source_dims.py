import os
import bpy
from mathutils import Vector
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend');bpy.ops.wm.open_mainfile(filepath=p)
def dims(objects):
 pts=[o.matrix_world@Vector(v) for o in objects for v in o.bound_box]
 if not pts:return None
 return tuple(round(v,3) for v in (min(q.x for q in pts),min(q.y for q in pts),max(q.x for q in pts),max(q.y for q in pts),min(q.z for q in pts),max(q.z for q in pts)))
c=bpy.data.collections['Building Types | Low Detail']
print('SOURCE ASSETS:')
for col in c.children:
 if col.get('source_file'):
  objs=[o for o in col.objects if o.type=='MESH']
  included=[o for o in objs if 'Grid' not in o.name and 'grid' not in o.name.lower()]
  print(col.name,'meta',col.get('grid_footprint_m'),col.get('footprint_m'),'bbox_without_grid',dims(included),'bbox_all',dims(objs),'objects',[(o.name,tuple(round(q,2) for q in o.dimensions),o.get('grid_footprint_m')) for o in objs])
print('GENERATED CORE INSTANCES:')
specs=[('District | 10x10 Overall',240,0),('District Block 02 | Full 10x10',253,0),('District Block 03 | Full 10x10',266,0),('District Block 04 | Full 10x10',240,13),('District Block 05 | Full 10x10',253,13)]
def desc(c):
 for q in c.children:yield q;yield from desc(q)
for name,bx,by in specs:
 block=bpy.data.collections[name];group=next((x for x in desc(block) if 'Low-Poly Buildings | Random Fill' in x.name),None)
 for item in group.children:
  objs=[o for o in item.objects if o.type=='MESH']
  model=[o for o in objs if 'Grid' not in o.name and 'grid' not in o.name.lower()]
  print(item.name,'fp',item.get('grid_footprint_m'),'source',item.get('source_asset'),'model_bbox',dims(model),'all_bbox',dims(objs),'mesh_objs',[(o.name,tuple(round(q,2) for q in o.dimensions)) for o in objs])



