import bpy, os, math
from mathutils import Vector, Matrix

root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)

def mesh_bounds(objects):
    pts=[o.matrix_world@Vector(v) for o in objects if o.type=='MESH' for v in o.bound_box]
    if not pts:return None
    return (min(p.x for p in pts),min(p.y for p in pts),max(p.x for p in pts),max(p.y for p in pts))

def move_unit(objects,target_x,target_y):
    objects=list(objects)
    b=mesh_bounds(objects)
    if not b:return False
    cx=(b[0]+b[2])*.5;cy=(b[1]+b[3])*.5
    delta=Vector((target_x-cx,target_y-cy,0))
    for ob in objects:
        ob.matrix_world=Matrix.Translation(delta)@ob.matrix_world
    return True

def collection_units(category_name):
    category=bpy.data.collections[category_name]
    return [(c.name,list(c.objects),c) for c in sorted(category.children,key=lambda q:q.name.lower())
            if c.get('source_file') and any(o.type=='MESH' for o in c.objects)]

accessories=bpy.data.collections['City Details | Accessories']
planting=bpy.data.collections['Details | Non-Generated Planting']
generated=bpy.data.collections['Details | Generated Assets']
examples=bpy.data.collections['Generated Plant Examples | Two Each']

sections=[
    ('Standard Buildings',collection_units('Building Types | Standard')),
    ('Low-Detail Buildings',collection_units('Building Types | Low Detail')),
    ('City Accessories',[(c.name,list(c.objects),c) for c in sorted(accessories.children,key=lambda q:q.name.lower())
                         if c.get('source_file') and any(o.type=='MESH' for o in c.objects)]),
    ('Non-Generated Planting',[(o.name,[o],o) for o in sorted(planting.objects,key=lambda q:q.name.lower()) if o.type=='MESH']),
    ('Generated Examples',[(c.name,list(c.objects),c) for c in sorted(examples.children,key=lambda q:q.name.lower())
                           if any(o.type=='MESH' for o in c.objects)]),
    ('Blank Detail Cells',[(c.name,list(c.objects),c) for c in sorted(generated.children,key=lambda q:q.name.lower())
                           if c is not examples and any(o.type=='MESH' for o in c.objects)]),
]

# Every asset sits in the same 7 x 5 metre catalog slot. Six columns leave a
# one-metre clearance around the widest 6m low-detail building; rows have an
# even 2m vertical clearance around the 3m-deep bases. Asset and grid move together.
columns=6;pitch_x=7.0;pitch_y=5.0;section_gap=3.0
cursor_y=0.0;placed=[]
for section_name,units in sections:
    if not units:continue
    rows=math.ceil(len(units)/columns)
    for i,(name,objects,owner) in enumerate(units):
        col=i%columns;row=i//columns
        tx=(col+.5)*pitch_x
        ty=cursor_y-row*pitch_y
        if move_unit(objects,tx,ty):
            owner['catalog_section']=section_name
            owner['catalog_slot']=f'{col+1},{row+1}'
            placed.append((section_name,name,col+1,row+1))
    cursor_y-=rows*pitch_y+section_gap

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            r=area.spaces.active.region_3d
            r.view_location=(columns*pitch_x*.5,cursor_y*.5,0)
            r.view_distance=95
            r.view_perspective='ORTHO'

bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Rearranged asset catalog in consistent 6-column slots; asset count:',len(placed))
for name,units in sections:print(name,len(units))



