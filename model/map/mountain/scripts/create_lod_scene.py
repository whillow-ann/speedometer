import bpy,json,os
from mathutils import Vector
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(HERE,"lod_elevation_data.json"),encoding="utf8") as f:data=json.load(f)
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
 if c.name!='Collection': bpy.data.collections.remove(c)
base=bpy.data.collections.get('Collection')
base.name='Scene_Staging'
def make_mat(name,color):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
 b=m.node_tree.nodes.get('Principled BSDF');b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=.92
 return m
mat=make_mat('Alpine terrain | elevation green',(.18,.30,.13)); snow=make_mat('Alpine terrain | high rock',(.48,.44,.36))
def terrain_object(coll,name,grid,xa,ya,step,offset,zscale=0.00115):
 rows=len(grid); cols=len(grid[0]); verts=[];faces=[]
 for j,row in enumerate(grid):
  for i,z in enumerate(row):verts.append((offset[0]+(xa+i*step)/1000,offset[1]+(ya+j*step)/1000,z*zscale))
 for j in range(rows-1):
  for i in range(cols-1):
   a=j*cols+i
   faces.append((a,a+1,a+cols+1));faces.append((a,a+cols+1,a+cols))
 me=bpy.data.meshes.new(name+'_mesh');me.from_pydata(verts,[],faces);me.validate(verbose=True,clean_customdata=True);me.update()
 ob=bpy.data.objects.new(name,me);coll.objects.link(ob);ob.data.materials.append(mat)
 # Flat-shaded triangles avoid a Blender 5.3 viewport normal-cache crash on these tiled meshes.
 for p in me.polygons:p.use_smooth=True
 return ob
def tile_grid(grid,x0,y0,w,h,tiles):
 n=len(grid); out=[];span=n-1; q=span//tiles
 for ty in range(tiles):
  for tx in range(tiles):
   i0=tx*q;j0=ty*q;i1=span if tx==tiles-1 else (tx+1)*q;j1=span if ty==tiles-1 else (ty+1)*q
   out.append(([[grid[j][i] for i in range(i0,i1+1)] for j in range(j0,j1+1)],x0+w*i0/span,y0+h*j0/span,w*(i1-i0)/span/(i1-i0),h*(j1-j0)/span/(j1-j0)))
 return out
def add_area(name,extent,offset,tiles):
 coll=bpy.data.collections.new(name+'_Terrain');bpy.context.scene.collection.children.link(coll)
 grid=data['grids'][name];n=len(grid);x0,y0=extent[0],extent[1];w,h=extent[2],extent[3]
 if tiles==1:
  terrain_object(coll,name+'_terrain',grid,0,0,w/(n-1),offset)
 else:
  # Every chunk has independent vertices/faces, ready for per-tile distance culling and LOD replacement.
  intervals=(n-1)//tiles
  for ty in range(tiles):
   for tx in range(tiles):
    i0=tx*intervals;j0=ty*intervals;i1=(n-1 if tx==tiles-1 else (tx+1)*intervals);j1=(n-1 if ty==tiles-1 else (ty+1)*intervals)
    sub=[row[i0:i1+1] for row in grid[j0:j1+1]]
    terrain_object(coll,f'{name}_tile_{tx:02d}_{ty:02d}',sub,w*i0/(n-1),h*j0/(n-1),w/(n-1),offset)
 return coll
# Same 24 x 24 km footprint, displayed side by side for comparison.
# Keep the existing 16 x 16 chunk layout for every tier.
extent=(2596500,1169500,24000,24000)
ultra=add_area('UltraNear',extent,(81,0),16)
near=add_area('Near',extent,(0,0),16)
mid=add_area('Mid',extent,(27,0),16)
far=add_area('Far',extent,(54,0),16)
# Label-free comparison scene, camera spans all three terrain samples.
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(52,-68,60));cam=bpy.context.object;cam.name='Terrain_LOD_Overview_Camera';aim(cam,(52,12,1));cam.data.type='ORTHO';cam.data.ortho_scale=108;bpy.context.scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(45,-5,48));light=bpy.context.object;light.data.energy=9500;light.data.shape='DISK';light.data.size=38;aim(light,(52,12,0))
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
scene.render.resolution_percentage=60
scene.render.resolution_x=2200;scene.render.resolution_y=700;scene.render.resolution_percentage=60
scene.world.color=(.055,.065,.08);scene.view_settings.view_transform='AgX';scene.render.image_settings.file_format='PNG';scene.render.filepath=os.path.join(HERE,'terrain_lod_preview.png')
for ob in scene.objects:
 if ob.type=='MESH' and ob.name not in ['Near','Mid','Far']: pass
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'thun_terrain_lod.blend'));bpy.ops.render.render(write_still=True)
print('Created four equal-footprint tiers, each split into a 16 x 16 tile grid.')
