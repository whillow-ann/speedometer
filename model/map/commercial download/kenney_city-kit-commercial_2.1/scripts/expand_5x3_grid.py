import bpy, os
from mathutils import Vector

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
blend = os.path.join(root, 'Kenney_City_Kit_All_Models.blend')
bpy.ops.wm.open_mainfile(filepath=blend)
changed = 0
for col in bpy.data.collections:
    for tile in list(col.objects):
        if tile.name.startswith('Grid | ') and tile.get('grid_dimensions_m') == '5 x 3':
            old_mesh = tile.data
            # Keep the existing grid center and bottom elevation.
            center_x = tile.location.x + 2.5
            center_y = tile.location.y + 1.5
            nx, ny = 6, 3
            verts, faces = [], []
            for y in range(ny):
                for x in range(nx):
                    i = len(verts)
                    verts.extend([(x,y,0),(x+1,y,0),(x+1,y+1,0),(x,y+1,0)])
                    faces.append((i,i+1,i+2,i+3))
            mesh = bpy.data.meshes.new(f'{col.name} | 6x3m surface')
            mesh.from_pydata(verts, [], faces)
            for mat in old_mesh.materials:
                mesh.materials.append(mat)
            mesh.update()
            tile.data = mesh
            tile.location.x = center_x - 3.0
            tile.location.y = center_y - 1.5
            tile.name = 'Grid | 6m x 3m'
            tile['grid_dimensions_m'] = '6 x 3'
            for idx, poly in enumerate(mesh.polygons):
                poly.material_index = ((idx % nx) + (idx // nx)) % max(1, len(mesh.materials))
            if old_mesh.users == 0:
                bpy.data.meshes.remove(old_mesh)
            changed += 1
bpy.ops.wm.save_as_mainfile(filepath=blend)
print(f'Changed {changed} grid(s) from 5x3m to 6x3m.')



