import os
import bpy
from mathutils import Vector
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=p)
def dims(o):
    ps=[o.matrix_world@Vector(v) for v in o.bound_box]
    return tuple(round(max(getattr(p,a) for p in ps)-min(getattr(p,a) for p in ps),3) for a in ('x','y','z'))
for c in bpy.data.collections:
    if c.get('source_file') and ('parasol' in c.name or 'detail-' in c.name):
        print('ASSET',c.name,'src',c.get('source_file'))
        for o in c.objects:
            if o.type=='MESH': print(' ',o.name,dims(o),len(o.data.materials),[m.name if m else '' for m in o.data.materials])
for c in bpy.data.collections:
    if c.name=='Details | Blank Cells and Trees':
        for o in c.objects: print('NEW',o.name,dims(o),[m.name if m else '' for m in o.data.materials])



