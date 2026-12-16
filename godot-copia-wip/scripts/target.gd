extends StaticBody3D

var hit_count := 0
var target_material: StandardMaterial3D
var hit_time := 0.0

func _ready() -> void:
	var shape := BoxShape3D.new()
	shape.size = Vector3(1.0, 1.5, 0.2)
	var collision := CollisionShape3D.new()
	collision.shape = shape
	add_child(collision)
	var face := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = shape.size
	face.mesh = box
	target_material = StandardMaterial3D.new()
	target_material.albedo_color = Color(0.95, 0.27, 0.12)
	face.material_override = target_material
	add_child(face)

func register_hit() -> void:
	hit_count += 1
	hit_time = 0.18
	target_material.albedo_color = Color(1.0, 0.95, 0.5)

func _process(delta: float) -> void:
	if hit_time > 0.0:
		hit_time -= delta
		if hit_time <= 0.0:
			target_material.albedo_color = Color(0.95, 0.27, 0.12)
