import os
import bpy
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend'); bpy.ops.wm.open_mainfile(filepath=p)
def descendants(c,d=0):
 for q in c.children:
  yield q,d
  yield from descendants(q,d+1)
print('ROOT COLLECTIONS')
for c in bpy.context.scene.collection.children:
 print(c.name,'children',len(c.children),'objects',len(c.objects))
 for q,d in list(descendants(c)):
  if d<3: print('  '* (d+1),q.name,'children',len(q.children),'objects',len(q.objects),'source',bool(q.get('source_file')),'fp',q.get('grid_footprint_m') or q.get('grid_dimensions_m') or q.get('footprint_m'))



