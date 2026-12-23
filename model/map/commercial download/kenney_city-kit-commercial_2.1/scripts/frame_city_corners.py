import os
import bpy
from mathutils import Quaternion
p=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=p)
for o in bpy.context.selected_objects:o.select_set(False)
for screen in bpy.data.screens:
 for area in screen.areas:
  if area.type=='VIEW_3D':
   r=area.spaces.active.region_3d;r.view_location=(95,5,0);r.view_distance=14;r.view_perspective='ORTHO';r.view_rotation=Quaternion((1,0,0),0)
bpy.ops.wm.save_as_mainfile(filepath=p)
print('Framed the complete city district in top orthographic view.')



