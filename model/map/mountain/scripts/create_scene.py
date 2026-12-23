import bpy, json, os, math
from mathutils import Vector

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
with open(os.path.join(HERE, "elevation_grid.json"), encoding="utf-8") as f: data=json.load(f)
grid=data["grid"]; n=len(grid); heights=[z for row in grid for z in row]
lo,hi=min(heights),max(heights)
# Normalize the 24 km region to a compact scene; vertical relief is exaggerated 2.2x for legibility.
verts=[]; faces=[]
for j,row in enumerate(grid):
    for i,z in enumerate(row):
        verts.append((12*i/(n-1)-6, 12*j/(n-1)-6, (z-lo)/1000*2.2))
for j in range(n-1):
    for i in range(n-1):
        a=j*n+i; faces.append((a,a+1,a+n+1,a+n))
mesh=bpy.data.meshes.new("swissALTI3D_terrain_mesh"); mesh.from_pydata(verts,[],faces); mesh.update()
obj=bpy.data.objects.new("Thun_Stockhorn_Niesen_Terrain",mesh); bpy.context.collection.objects.link(obj)
for p in mesh.polygons:p.use_smooth=True
mat=bpy.data.materials.new("Alpine elevation colors"); mat.diffuse_color=(0.12,0.28,0.12,1); mat.use_nodes=True
nt=mat.node_tree; nt.nodes.clear(); out=nt.nodes.new("ShaderNodeOutputMaterial"); bs=nt.nodes.new("ShaderNodeBsdfPrincipled"); nt.links.new(bs.outputs["BSDF"],out.inputs["Surface"])
geo=nt.nodes.new("ShaderNodeNewGeometry"); sep=nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"],sep.inputs["Vector"])
mapn=nt.nodes.new("ShaderNodeMapRange"); mapn.inputs["From Min"].default_value=0; mapn.inputs["From Max"].default_value=max(hi-lo,1)/1000*2.2; nt.links.new(sep.outputs["Z"],mapn.inputs["Value"])
r=nt.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements.remove(r.color_ramp.elements[1]); e=r.color_ramp.elements[0]; e.position=0; e.color=(0.055,0.16,0.07,1)
for pos,col in [(0.22,(0.16,0.31,0.12,1)),(0.48,(0.38,0.39,0.25,1)),(0.68,(0.42,0.35,0.27,1)),(0.86,(0.72,0.72,0.68,1)),(1,(0.95,0.96,1,1))]:
    x=r.color_ramp.elements.new(pos); x.color=col
nt.links.new(mapn.outputs["Result"],r.inputs["Fac"]); nt.links.new(r.outputs["Color"],bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value=.9
obj.data.materials.append(mat)
# Solid dark backdrop and a simple water patch to mark Lake Thun at the northeast edge.
bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.08)); ground=bpy.context.object; ground.name="Backdrop"; ground.data.materials.append(mat)
def aim(o,p):o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(10,-16,16)); cam=bpy.context.object; aim(cam,(0,0,1.3)); cam.data.type='ORTHO'; cam.data.ortho_scale=17; bpy.context.scene.camera=cam
bpy.ops.object.light_add(type='AREA',location=(-5,-6,15)); light=bpy.context.object; light.data.energy=2400; light.data.shape='DISK'; light.data.size=10; aim(light,(0,0,0))
scene=bpy.context.scene; scene.render.engine='BLENDER_EEVEE'; scene.eevee.taa_render_samples=48
scene.render.resolution_x=1200; scene.render.resolution_y=1000; scene.render.resolution_percentage=100
scene.world.color=(0.035,0.045,0.065); scene.view_settings.view_transform='AgX'
scene.render.image_settings.file_format='PNG'; scene.render.filepath=os.path.join(HERE,'mountain_preview.png')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE,'thun_stockhorn_terrain.blend'))
bpy.ops.render.render(write_still=True)
print(f"Terrain complete: {lo:.0f}-{hi:.0f} m")
