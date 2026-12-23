import os
import bpy
from mathutils import Vector
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend'); bpy.ops.wm.open_mainfile(filepath=p)
for name in ['Low-Poly Tree A','Low-Poly Tree B']:
 o=bpy.data.objects.get(name)
 if o: print(name,tuple(round(x,3) for x in o.dimensions),[m.name for m in o.data.materials])
for cname in ['Details | Generated Assets','Details | Non-Generated Planting']:
 c=bpy.data.collections.get(cname); print(cname,'items',len(c.children) if c else None)



