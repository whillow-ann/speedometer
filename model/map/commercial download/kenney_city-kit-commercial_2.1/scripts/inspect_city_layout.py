import os
import bpy
from mathutils import Vector
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend');bpy.ops.wm.open_mainfile(filepath=p)
def colnames(o):return ','.join(c.name for c in o.users_collection)
for o in bpy.data.objects:
    if o.type!='MESH':continue
    pts=[o.matrix_world@Vector(v) for v in o.bound_box]
    mn=[min(getattr(v,a) for v in pts) for a in 'xyz'];mx=[max(getattr(v,a) for v in pts) for a in 'xyz']
    if mn[0]>80 or o.name.startswith('Plot') or 'District' in colnames(o):
        print(o.name, colnames(o), tuple(round(mx[i]-mn[i],2) for i in range(3)), tuple(round(v,2) for v in mn), tuple(round(v,2) for v in mx))



