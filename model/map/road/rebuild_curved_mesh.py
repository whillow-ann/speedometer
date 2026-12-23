"""Build curved roads and Boolean-trim their intersections in //map.blend.

Run with Blender's Python. The script keeps eligible source curves, rebuilds
their road and sidewalk meshes, recalculates normals around Boolean cuts, and
saves the result back to map.blend.
"""
import bpy
import bmesh
import math
from mathutils import Vector, geometry

BLEND_PATH=bpy.path.abspath('//map.blend')
bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

ROAD_A='弯曲道路 A（可编辑曲线）'
ROAD_B='弯曲道路 B（交叉曲线）'
GENERATED_SUFFIXES=(' | 生成网格',' | 连接截面网格',' | 人行道左',' | 人行道右',
                    ' | 合并网格',' | 体素融合网格')
SECTION_NAME='步骤1 | 凹形道路截面'
MODEL_OUTPUT_SCALE=0.2

# Cross-section points, read from left sidewalk edge to right sidewalk edge
# and around the underside. X is road width; Z is height.
SECTION=[(-3.2,0.35),(-3.2,-0.42),(3.2,-0.42),(3.2,0.35),
         (2.0,0.35),(2.0,-0.18),(-2.0,-0.18),(-2.0,0.35)]

def material(name,color):
    mat=bpy.data.materials.get(name)
    if mat is None:
        mat=bpy.data.materials.new(name)
        mat.diffuse_color=(*color,1)
    return mat

def make_cross_section():
    # Keep the control curves. Remove only generated road bodies and old merged results.
    for obj in list(bpy.data.objects):
        if obj.name==SECTION_NAME or (obj.name.startswith('弯曲道路 ') and obj.name.endswith(GENERATED_SUFFIXES)) or obj.name.startswith(('临时切刀 | ','临时车道切刀 | ')):
            bpy.data.objects.remove(obj,do_unlink=True)
    for obj in list(bpy.data.objects):
        if obj.name.startswith('截面实例 | '):
            bpy.data.objects.remove(obj,do_unlink=True)

    verts=[(x,0,z) for x,z in SECTION]
    mesh=bpy.data.meshes.new(SECTION_NAME+' Mesh')
    mesh.from_pydata(verts,[],[tuple(range(len(verts)))])
    mesh.materials.append(material('截面预览 | 灰色',(0.55,0.56,0.58)))
    mesh.update()
    obj=bpy.data.objects.new(SECTION_NAME,mesh)
    bpy.context.collection.objects.link(obj)
    obj.location=(34,0,0)
    return obj

SECTION_SPACING=0.75
JUNCTION_RADIUS=2.1
JUNCTION_TRANSITION=0.75

def sample_curve(curve_obj,extra_distances=None):
    """Return roughly equal-distance samples and their local path tangents."""
    spline=curve_obj.data.splines[0]
    dense=[]
    bezier=spline.bezier_points
    for i in range(len(bezier)-1):
        a,b=bezier[i],bezier[i+1]
        # Blender expects knot, outgoing handle, incoming handle, next knot.
        segment=geometry.interpolate_bezier(a.co,a.handle_right,b.handle_left,b.co,32)
        dense.extend(Vector((p.x,p.y,0)) for p in segment[:-1])
    dense.append(Vector((bezier[-1].co.x,bezier[-1].co.y,0)))

    lengths=[0.0]
    for i in range(1,len(dense)):
        lengths.append(lengths[-1]+(dense[i]-dense[i-1]).length)
    total=lengths[-1]
    if total==0: return [(dense[0],Vector((1,0,0)))]

    result=[]
    targets=[i*SECTION_SPACING for i in range(int(total//SECTION_SPACING)+1)]
    if total-targets[-1]>SECTION_SPACING*0.35: targets.append(total)
    # Add exact cut boundaries so sidewalk ends do not snap to the next regular sample.
    targets.extend(max(0.0,min(total,d)) for d in (extra_distances or []))
    targets=sorted(set(round(d,8) for d in targets))
    j=0
    for distance in targets:
        while j<len(lengths)-2 and lengths[j+1]<distance: j+=1
        segment_length=lengths[j+1]-lengths[j]
        t=0 if segment_length==0 else (distance-lengths[j])/segment_length
        point=dense[j].lerp(dense[j+1],t)
        tangent=(dense[j+1]-dense[j]).normalized()
        result.append((point,tangent))
    return result

def find_crossing_stations(curve_a,curve_b):
    """Find XY intersections of two sampled centerlines and their arc distances."""
    pa=[p for p,t in sample_curve(curve_a)]
    pb=[p for p,t in sample_curve(curve_b)]
    def cumulative(points):
        out=[0.0]
        for i in range(1,len(points)): out.append(out[-1]+(points[i]-points[i-1]).length)
        return out
    da,db=cumulative(pa),cumulative(pb)
    found=[]
    cross=lambda u,v:u.x*v.y-u.y*v.x
    for i in range(len(pa)-1):
        r=pa[i+1]-pa[i]
        for j in range(len(pb)-1):
            s=pb[j+1]-pb[j]
            denom=cross(r,s)
            if abs(denom)<1e-8: continue
            offset=pb[j]-pa[i]
            ta=cross(offset,s)/denom
            tb=cross(offset,r)/denom
            if -1e-6<=ta<=1.000001 and -1e-6<=tb<=1.000001:
                sa=da[i]+ta*r.length; sb=db[j]+tb*s.length
                if not any(abs(sa-x)<0.05 and abs(sb-y)<0.05 for x,y in found):
                    found.append((sa,sb))
    return found

def road_overlap_intervals(previous,current,half_width=2.0):
    """Find where current's centerline enters the previous road's XY footprint."""
    prev_points=[p for p,t in sample_curve(previous)]
    samples=sample_curve(current)
    stations=[0.0]
    for i in range(1,len(samples)):
        stations.append(stations[-1]+(samples[i][0]-samples[i-1][0]).length)

    def distance_to_previous(point):
        best=float('inf')
        for a,b in zip(prev_points,prev_points[1:]):
            delta=b-a
            denom=delta.length_squared
            t=0.0 if denom==0 else max(0.0,min(1.0,(point-a).dot(delta)/denom))
            best=min(best,(point-(a+delta*t)).length)
        return best

    inside=[distance_to_previous(p)<=half_width for p,t in samples]
    intervals=[]; start=0.0 if inside[0] else None
    for i in range(1,len(samples)):
        if inside[i]==inside[i-1]: continue
        lo,hi=0.0,1.0
        a,b=samples[i-1][0],samples[i][0]
        entering=inside[i]
        for _ in range(24):
            mid=(lo+hi)*0.5
            state=distance_to_previous(a.lerp(b,mid))<=half_width
            if state==entering: hi=mid
            else: lo=mid
        boundary=stations[i-1]+(stations[i]-stations[i-1])*((lo+hi)*0.5)
        if entering: start=boundary
        elif start is not None:
            intervals.append((start,boundary)); start=None
    if start is not None: intervals.append((start,stations[-1]))
    return intervals

def junction_flattening(station,centers):
    if not centers: return 0.0
    distance=min(abs(station-c) for c in centers)
    return max(0.0,min(1.0,(JUNCTION_RADIUS-distance)/JUNCTION_TRANSITION))

def place_sections(curve_obj,template):
    """STEP 2: place separate section copies along the path; do not connect them."""
    cut_boundaries=[d for center in crossing_stations
                    for d in (center-JUNCTION_RADIUS,center+JUNCTION_RADIUS)]
    points=sample_curve(curve_obj,cut_boundaries)
    placed=[]
    for i,(p,tangent) in enumerate(points):
        obj=template.copy()
        obj.data=template.data
        obj.name='截面实例 | %03d'%(i+1)
        bpy.context.collection.objects.link(obj)
        obj.location=(curve_obj.location.x+p.x,curve_obj.location.y+p.y,curve_obj.location.z)
        obj.rotation_euler[2]=math.atan2(tangent.y,tangent.x)+math.pi/2
        placed.append(obj)
    template.hide_set(True)
    return placed

def connect_sections(curve_obj,object_name):
    """Build a continuous carriageway and two full-length sidewalk strips."""
    points=sample_curve(curve_obj)
    asphalt=material('弯路示例 | 沥青',(0.12,0.15,0.17))
    sidewalk=material('弯路示例 | 人行道',(0.58,0.56,0.49))
    curb=material('弯路示例 | 路缘',(0.78,0.75,0.66))

    def build_run(name,runs,profile,edge_mats,materials):
        verts=[]; faces=[]; mat_ids=[]; width=len(profile)
        for run in runs:
            if len(run)<2: continue
            base=len(verts)
            for p,tangent in run:
                side=Vector((-tangent.y,tangent.x,0))
                for x,z in profile:
                    q=p+side*x
                    verts.append((q.x,q.y,z))
            for i in range(len(run)-1):
                for j in range(width):
                    j2=(j+1)%width
                    faces.append((base+i*width+j,base+(i+1)*width+j,
                                  base+(i+1)*width+j2,base+i*width+j2))
                    mat_ids.append(edge_mats[j])
            faces.append(tuple(base+j for j in range(width-1,-1,-1))); mat_ids.append(2)
            last=base+(len(run)-1)*width
            faces.append(tuple(last+j for j in range(width))); mat_ids.append(2)
        mesh=bpy.data.meshes.new(name+' Mesh'); mesh.from_pydata(verts,[],faces)
        for mat in materials: mesh.materials.append(mat)
        mesh.update()
        for face,mat_id in zip(mesh.polygons,mat_ids): face.material_index=mat_id
        obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj)
        obj.location=curve_obj.location.copy()
        return obj

    road_profile=[(-2.0,-0.18),(-2.0,-0.42),(2.0,-0.42),(2.0,-0.18)]
    road_runs=[points]
    # Keep every face of the carriageway, including its cut caps, on asphalt.
    road=build_run(object_name,road_runs,road_profile,[0,0,0,0],[asphalt])

    runs=[points]

    left_profile=[(-3.2,0.35),(-3.2,-0.42),(-2.0,-0.42),(-2.0,0.35)]
    right_profile=[(2.0,0.35),(2.0,-0.42),(3.2,-0.42),(3.2,0.35)]
    left=build_run(object_name.replace('连接截面网格','人行道左'),runs,left_profile,[0,0,0,0],[sidewalk])
    right=build_run(object_name.replace('连接截面网格','人行道右'),runs,right_profile,[0,0,0,0],[sidewalk])
    return {'road':road,'sidewalks':[left,right]}

def make_raised_cutter(curve_obj,name,half_width=3.2):
    """A tall swept cutter with the requested half-width."""
    points=sample_curve(curve_obj)
    profile=[(-half_width,-0.6),(-half_width,1.0),(half_width,1.0),(half_width,-0.6)]
    verts=[]
    for p,tangent in points:
        side=Vector((-tangent.y,tangent.x,0))
        for x,z in profile:
            q=p+side*x; verts.append((q.x,q.y,z))
    faces=[]; width=len(profile)
    for i in range(len(points)-1):
        for j in range(width):
            j2=(j+1)%width
            faces.append((i*width+j,(i+1)*width+j,(i+1)*width+j2,i*width+j2))
    faces.append(tuple(range(width-1,-1,-1)))
    last=(len(points)-1)*width
    faces.append(tuple(last+j for j in range(width)))
    mesh=bpy.data.meshes.new(name+' Mesh'); mesh.from_pydata(verts,[],faces); mesh.update()
    obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj)
    obj.location=curve_obj.location.copy()
    return obj

def subtract_cutter(target,cutter):
    # Boolean Exact can discard a perfectly separate target when either swept
    # mesh was built with inconsistent face winding (notably for reversed or
    # near-vertical source curves). Normalize both closed solids first.
    recalculate_outside_normals(target)
    recalculate_outside_normals(cutter)
    bpy.ops.object.select_all(action='DESELECT')
    target.select_set(True); bpy.context.view_layer.objects.active=target
    mod=target.modifiers.new('路口裁切 | Boolean Difference','BOOLEAN')
    mod.operation='DIFFERENCE'; mod.solver='EXACT'; mod.object=cutter
    bpy.context.view_layer.update()
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm=bmesh.new(); bm.from_mesh(target.data)
    seal_boundary_loops(bm)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    bm.to_mesh(target.data); bm.free(); target.data.update()

def seal_boundary_loops(bm):
    """Cap each disconnected Boolean boundary separately, never all at once."""
    boundary={edge for edge in bm.edges if edge.is_boundary}
    by_vertex={}
    for edge in boundary:
        for vert in edge.verts: by_vertex.setdefault(vert,set()).add(edge)
    while boundary:
        seed=boundary.pop(); component={seed}; stack=[seed]
        while stack:
            edge=stack.pop()
            for vert in edge.verts:
                for neighbor in by_vertex.get(vert,()):
                    if neighbor in boundary:
                        boundary.remove(neighbor); component.add(neighbor); stack.append(neighbor)
        result=bmesh.ops.holes_fill(bm,edges=list(component),sides=0)
        new_faces=result.get('faces',())
        if new_faces:
            bmesh.ops.triangulate(bm,faces=list(new_faces),quad_method='BEAUTY',ngon_method='BEAUTY')

def recalculate_outside_normals(obj):
    """Equivalent to Edit Mode > Mesh > Normals > Recalculate Outside."""
    bm=bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.normal_update()
    bm.to_mesh(obj.data); bm.free(); obj.data.update()

def tangent_at_station(curve_obj,target):
    samples=sample_curve(curve_obj,[target])
    distances=[0.0]
    for i in range(1,len(samples)):
        distances.append(distances[-1]+(samples[i][0]-samples[i-1][0]).length)
    index=min(range(len(samples)),key=lambda i:abs(distances[i]-target))
    return samples[index][1]

def build_network():
    """Build all named road curves with consistent pairwise crossing treatment."""
    sources=sorted([o for o in bpy.data.objects
                    if o.type=='CURVE' and o.name.startswith('弯曲道路 ')
                    and ('可编辑曲线' in o.name or '交叉曲线' in o.name)],
                   key=lambda o:o.name)
    parts={}; cutters={}
    # Build complete roads first; intersections are cut by raised swept cutters below.
    for i,source in enumerate(sources):
        label=source.name.split('（')[0]
        parts[source.name]=connect_sections(source,label+' | 连接截面网格')

    # Keep two cutter widths: the full street envelope for sidewalk-vs-sidewalk,
    # and carriageway width for carriageway-vs-later-sidewalk.
    road_cutters={}
    for source in sources:
        label=source.name.split('（')[0]
        cutters[source.name]=make_raised_cutter(source,'临时切刀 | '+label,3.2)
        road_cutters[source.name]=make_raised_cutter(source,'临时车道切刀 | '+label,2.0)
    # Later road cutters trim earlier sidewalks; earlier road cutters trim both
    # the later carriageway and later sidewalks. All cutters follow the full curve.
    for later_index,later in enumerate(sources):
        for earlier in sources[:later_index]:
            subtract_cutter(parts[later.name]['road'],road_cutters[earlier.name])
            for sidewalk in parts[earlier.name]['sidewalks']:
                subtract_cutter(sidewalk,cutters[later.name])
            for sidewalk in parts[later.name]['sidewalks']:
                subtract_cutter(sidewalk,road_cutters[earlier.name])
    for cutter in list(cutters.values())+list(road_cutters.values()):
        bpy.data.objects.remove(cutter,do_unlink=True)
    # Boolean cuts can leave inconsistent face winding; normalize every output last.
    for road_parts in parts.values():
        for obj in [road_parts['road']]+road_parts['sidewalks']:
            recalculate_outside_normals(obj)
    return parts

def ensure_third_road():
    name='弯曲道路 C（可编辑曲线）'
    if bpy.data.objects.get(name): return
    data=bpy.data.curves.new('弯曲道路 C | 中心线','CURVE')
    data.dimensions='3D'; data.resolution_u=16
    spline=data.splines.new('BEZIER'); coords=[(-10,-8,0),(-6,-4.8,0),(0,0,0),(6,4.8,0),(10,8,0)]
    spline.bezier_points.add(len(coords)-1)
    for point,co in zip(spline.bezier_points,coords):
        point.co=co; point.handle_left_type='AUTO'; point.handle_right_type='AUTO'
    obj=bpy.data.objects.new(name,data); bpy.context.collection.objects.link(obj)
    obj.location=(34,0,0); obj.hide_set(True)

# ── STEP 1: create the cross-section profile ───────────────────────────
ensure_third_road()
section_obj=make_cross_section()

# ── STEP 2: connect adjacent section copies into the first road ─────────
road_parts=build_network()
section_obj.hide_set(True)

# Build intersections at full coordinate size for stable Boolean cuts, then
# scale each finished road and sidewalk uniformly as the default output size.
for parts in road_parts.values():
    for obj in [parts['road']]+parts['sidewalks']:
        obj.location *= MODEL_OUTPUT_SCALE
        obj.scale = (MODEL_OUTPUT_SCALE,MODEL_OUTPUT_SCALE,MODEL_OUTPUT_SCALE)
        obj['Stargrid output scale']=MODEL_OUTPUT_SCALE
for obj in bpy.data.objects:
    if obj.type=='CURVE' and obj.name.startswith('弯曲道路 '):
        obj.hide_set(True)

bpy.ops.object.select_all(action='DESELECT')
first_road=next(iter(road_parts.values()))['road']
first_road.select_set(True); bpy.context.view_layer.objects.active=first_road
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_location=(34,0,0)
        area.spaces.active.region_3d.view_distance=14
        area.spaces.active.region_3d.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
