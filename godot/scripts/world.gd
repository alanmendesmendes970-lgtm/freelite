extends Node3D

const PLAYER_SCRIPT = preload("res://scripts/player.gd")
const TOUCH_SCRIPT = preload("res://scripts/touch_controls.gd")

func _ready() -> void:
	_build_level()
	var player := CharacterBody3D.new()
	player.name = "Player"
	player.set_script(PLAYER_SCRIPT)
	add_child(player)
	player.position = Vector3(0, 0.15, 0)
	var hud := CanvasLayer.new()
	hud.name = "TouchControls"
	hud.set_script(TOUCH_SCRIPT)
	add_child(hud)

func _build_level() -> void:
	var ground := StaticBody3D.new()
	ground.name = "Ground"
	var mesh := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = Vector3(80, 0.4, 80)
	mesh.mesh = box
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(0.23, 0.43, 0.25)
	mat.roughness = 1.0
	mesh.material_override = mat
	mesh.position.y = -0.2
	ground.add_child(mesh)
	var body_shape := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = box.size
	body_shape.shape = shape
	body_shape.position.y = -0.2
	ground.add_child(body_shape)
	add_child(ground)

	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-48, -28, 0)
	sun.light_energy = 1.15
	add_child(sun)
	var env := WorldEnvironment.new()
	var environment := Environment.new()
	environment.background_mode = Environment.BG_SKY
	environment.sky = Sky.new()
	env.environment = environment
	add_child(env)
