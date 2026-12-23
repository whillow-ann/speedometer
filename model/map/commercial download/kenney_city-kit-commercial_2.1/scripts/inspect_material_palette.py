import os
import bpy
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=p)
for c in bpy.data.collections:
    if c.name in {'City Details | Accessories','Building Types | Low Detail','Building Types | Standard','District | 10x10 Overall'}:
        print('COLLECTION',c.name,'objects',len(c.objects),'children',len(c.children))
        def all_objects(col):
            for ob in col.objects: yield ob
            for child in col.children: yield from all_objects(child)
        for o in all_objects(c):
            if o.type=='MESH':
                for m in o.data.materials:
                    if m: print('MAT',m.name,tuple(round(x,3) for x in m.diffuse_color))



