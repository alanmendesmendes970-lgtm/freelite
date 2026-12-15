extends Node3D

const PLAYER_SCRIPT = preload("res://scripts/player.gd")
const TOUCH_SCRIPT = preload("res://scripts/touch_controls.gd")
const TARGET_SCRIPT = preload("res://scripts/target.gd")

func _ready() -> void:
	_build_level()
	var player := CharacterBody3D.new()
	player.name = "Player"
	player.set_script(PLAYER_SCRIPT)
	player.position = Vector3(0, 0.15, 0)
	add_child(player)
	var hud := CanvasLayer.new()
	hud.name = "TouchControls"
	hud.set_script(TOUCH_SCRIPT)
	add_child(hud)
	player.target_hit.connect(hud.set_hits)

func _box(pos: Vector3, box_size: Vector3, color: Color) -> void:
	var body := StaticBody3D.new()
	body.position = pos
	var box := BoxMesh.new()
	box.size = box_size
	var mesh := MeshInstance3D.new()
	mesh.mesh = box
	var mat := StandardMaterial3D.new()
	mat.albedo_color = color
	mat.roughness = 1.0
	mesh.material_override = mat
	body.add_child(mesh)
	var shape := BoxShape3D.new()
	shape.size = box_size
	var collision := CollisionShape3D.new()
	collision.shape = shape
	body.add_child(collision)
	add_child(body)

func _build_level() -> void:
	_box(Vector3(0, -0.2, 0), Vector3(80, 0.4, 80), Color(0.23, 0.43, 0.25))
	# A compact training area, not the original Freelite map.
	for x in [-6.0, -3.0, 0.0, 3.0, 6.0]:
		var target := StaticBody3D.new()
		target.set_script(TARGET_SCRIPT)
		target.position = Vector3(x, 1.25, -15.0)
		add_child(target)
	for x in [-8.0, 8.0]:
		_box(Vector3(x, 0.65, -7), Vector3(2.0, 1.3, 0.7), Color(0.47, 0.37, 0.24))
	_box(Vector3(0, 1.0, -23), Vector3(28, 2.0, 0.5), Color(0.39, 0.41, 0.4))
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -28, 0)
	sun.light_energy = 1.15
	add_child(sun)
	var env := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_COLOR
	environment.background_color = Color(0.45, 0.66, 0.85)
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.ambient_light_color = Color(0.75, 0.8, 0.9)
	environment.ambient_light_energy = 0.65
	env.environment = environment
	add_child(env)
