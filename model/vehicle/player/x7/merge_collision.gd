
@tool
extends EditorScript

func _run():
	var selected = EditorInterface.get_selection().get_selected_nodes()

	if selected.size() != 1 or not selected[0] is MeshInstance3D:
		print("Select exactly one MeshInstance3D.")
		return

	var mesh_node = selected[0] as MeshInstance3D

	if mesh_node.mesh == null:
		print("Mesh is empty.")
		return

	# Find VehicleBody3D ancestor
	var body = mesh_node.get_parent()

	while body != null and not body is VehicleBody3D:
		body = body.get_parent()

	if body == null:
		print("VehicleBody3D not found.")
		return

	# Generate simplified convex hull
	var shape = mesh_node.mesh.create_convex_shape(true, true)

	if shape == null:
		print("Failed to create collision.")
		return

	var collision = CollisionShape3D.new()
	collision.name = "SimplifiedCollision"
	collision.shape = shape

	# Preserve mesh position and rotation
	collision.transform = (
		body.global_transform.affine_inverse()
		* mesh_node.global_transform
	)

	body.add_child(collision)
	collision.owner = EditorInterface.get_edited_scene_root()

	print("Simplified collision created successfully.")
