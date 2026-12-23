import os
import bpy
from mathutils import Vector
p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=p)
for c in bpy.data.collections:
    if c.get('source_file'):
        ms = [o for o in c.objects if o.type == 'MESH' and not o.name.startswith('Grid | ')]
        pts = [o.matrix_world @ Vector(v) for o in ms for v in o.bound_box]
        if pts:
            dx=max(v.x for v in pts)-min(v.x for v in pts); dy=max(v.y for v in pts)-min(v.y for v in pts); dz=max(v.z for v in pts)-min(v.z for v in pts)
            print(c.name, round(dx,2), round(dy,2), round(dz,2))



