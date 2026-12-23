import os
import bpy
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend');bpy.ops.wm.open_mainfile(filepath=p)
non=bpy.data.collections['Details | Non-Generated Planting'];gen=bpy.data.collections['Generated Plant Examples | Two Each']
print('non-generated meshes',len([o for o in non.objects if o.type=='MESH']))
print('generated samples',len(gen.children))
for c in sorted(gen.children,key=lambda x:x.name):
    objs=list(c.objects); grids=[o for o in objs if o.name.endswith('Bottom Grid')]
    models=[o for o in objs if o.type=='MESH' and o not in grids]
    print(c.name,'models',len(models),'grids',len(grids),c.get('grid_dimensions_m'))



