import os
import bpy
from mathutils import Quaternion
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=p)
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   space=area.spaces.active
   space.region_3d.view_location=(93,3,3)
   space.region_3d.view_distance=18
   space.region_3d.view_perspective='PERSP'
bpy.ops.wm.save_as_mainfile(filepath=p)
print('Set opening viewport to the 6x6 district plot.')



