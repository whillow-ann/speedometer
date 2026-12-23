import bpy, os
from mathutils import Vector
root=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend=os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
scene=bpy.context.scene
district=bpy.data.collections['District | 10x10 Overall']

# Remove the five standalone blockout masses, as requested.
blockouts=bpy.data.collections.get('City Blockout | Five Blocks')
if blockouts:
    def remove_collection_tree(c):
        for ch in list(c.children):remove_collection_tree(ch)
        for ob in list(c.objects):bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(c)
    remove_collection_tree(blockouts)

# Move the six displaced corner buildings outside the district hierarchy so copies
# contain only the city block itself, not the kept archive.
archive=bpy.data.collections.get('Corner Buildings | Relocated and Kept')
if archive:
    for parent in list(bpy.data.collections):
        if archive.name in parent.children:parent.children.unlink(archive)
    if archive.name not in scene.collection.children:scene.collection.children.link(archive)
    archive.name='Corner Buildings | Archive Outside District'
    pts=[ob.matrix_world@Vector(v) for ob in archive.all_objects if ob.type=='MESH' for v in ob.bound_box]
    if pts:
        dx=165-min(p.x for p in pts);dy=0-min(p.y for p in pts)
        for ob in archive.all_objects:ob.location+=Vector((dx,dy,0))

def copy_props(src,dst):
    for k in src.keys():
        if k!='name':
            try:dst[k]=src[k]
            except Exception:pass

def duplicate_collection(src,name,parent,offset):
    dst=bpy.data.collections.new(name)
    parent.children.link(dst)
    copy_props(src,dst)
    for ob in src.objects:
        dupe=ob.copy()
        if ob.data:dupe.data=ob.data
        dupe.name='Block Copy | '+ob.name
        dst.objects.link(dupe)
        dupe.location+=Vector(offset)
    for child in src.children:
        child_name='Block Copy | '+child.name
        duplicate_collection(child,child_name,dst,offset)
    return dst

# Keep the existing district as Block 01 and add four linked-geometry copies in a 3+2 layout.
layout=[('02',(13,0,0)),('03',(26,0,0)),('04',(0,13,0)),('05',(13,13,0))]
for number,offset in layout:
    duplicate_collection(district,f'District Block {number} | Full 10x10',scene.collection,offset)

blocks=bpy.data.collections.get('District Blocks | Five Full Copies') or bpy.data.collections.new('District Blocks | Five Full Copies')
if blocks.name not in scene.collection.children:scene.collection.children.link(blocks)
# This parent is a catalog marker; the original and copied districts remain top-level for easy toggling.
blocks['count']=5;blocks['arrangement']='3 blocks on first row, 2 on second; 3m road gaps'
blocks['footprint_each_m']='10 x 10'
scene['full_city_block_count']=5

for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            r=area.spaces.active.region_3d;r.view_location=(108,11,0);r.view_distance=43;r.view_perspective='ORTHO'
bpy.ops.wm.save_as_mainfile(filepath=blend)
print('Removed standalone blockouts; retained the original full district and created four additional copies (five total).')



