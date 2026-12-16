extends CharacterBody3D

signal target_hit(total: int)
const MODEL_PATH := "res://model.raw"
const SPEED := 5.2
const JUMP_VELOCITY := 6.2
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var model: Node3D
var animator: AnimationPlayer
var current_animation := ""
var camera: Camera3D
var camera_pivot: Node3D
var camera_yaw := 0.0
var camera_pitch := 0.0
var hits := 0
var shot_timer := 0.0

func _ready() -> void:
	var capsule := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.38
	shape.height = 1.8
	capsule.shape = shape
	capsule.position.y = 0.9
	add_child(capsule)
	# Import GLB directly at runtime so a first launch does not depend on an editor import cache.
	var document := GLTFDocument.new()
	var state := GLTFState.new()
	var bytes := FileAccess.get_file_as_bytes(MODEL_PATH)
	var error := document.append_from_buffer(bytes, "", state)
	if error == OK:
		model = document.generate_scene(state) as Node3D
		if model:
			model.name = "FreeliteSoldierOriginal"
			add_child(model)
			var players := model.find_children("*", "AnimationPlayer", true, false)
			if not players.is_empty():
				animator = players[0] as AnimationPlayer
	else:
		push_error("Personagem não carregado: %s" % error)
	camera_pivot = Node3D.new()
	camera_pivot.name = "CameraPivot"
	camera_pivot.position.y = 1.35
	add_child(camera_pivot)
	camera = Camera3D.new()
	camera.name = "FollowCamera"
	camera.position = Vector3(0, 2.4, 6.5)
	camera.current = true
	camera_pivot.add_child(camera)
	# Aim at the central practice target 10 m ahead; target and spawn share flat terrain.
	camera.look_at(global_position + Vector3(0, 0.30, -10.0), Vector3.UP)
	var touch_controls := get_tree().get_first_node_in_group("freelite_touch_controls")
	if touch_controls and touch_controls.has_signal("look_dragged"):
		touch_controls.look_dragged.connect(_on_touch_look)

func _on_touch_look(delta: Vector2) -> void:
	# Freelite's Input.addTouchLook uses 0.005 rad/px; clamp to its camera pitch range.
	camera_yaw = wrapf(camera_yaw - delta.x * 0.005, -PI, PI)
	camera_pitch = clampf(camera_pitch + delta.y * 0.005, -0.55, 1.05)
	camera_pivot.rotation = Vector3(-camera_pitch, camera_yaw, 0.0)

func _physics_process(delta: float) -> void:
	shot_timer = maxf(shot_timer - delta, 0.0)
	if not is_on_floor():
		velocity.y -= gravity * delta
	elif Input.is_action_just_pressed("jump"):
		velocity.y = JUMP_VELOCITY
	var movement := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var forward := -camera.global_basis.z
	forward.y = 0.0
	forward = forward.normalized()
	var right := camera.global_basis.x
	right.y = 0.0
	right = right.normalized()
	var direction := right * movement.x - forward * movement.y
	velocity.x = move_toward(velocity.x, direction.x * SPEED, 24.0 * delta)
	velocity.z = move_toward(velocity.z, direction.z * SPEED, 24.0 * delta)
	if direction.length_squared() > 0.01 and model:
		model.rotation.y = lerp_angle(model.rotation.y, atan2(-direction.x, -direction.z), minf(1.0, delta * 12.0))
	if Input.is_action_just_pressed("shoot") and shot_timer <= 0.0:
		_fire()
		shot_timer = 0.35
	if shot_timer > 0.15:
		_play("shoot")
	elif not is_on_floor():
		_play("jump")
	elif direction.length_squared() > 0.01:
		_play("run")
	else:
		_play("idle")
	move_and_slide()

func _fire() -> void:
	var center := get_viewport().get_visible_rect().size * 0.5
	var from := camera.project_ray_origin(center)
	var to := from + camera.project_ray_normal(center) * 120.0
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.exclude = [get_rid()]
	var result := get_world_3d().direct_space_state.intersect_ray(query)
	if not result.is_empty():
		var collider: Object = result["collider"]
		if collider.has_method("register_hit"):
			collider.register_hit()
			hits += 1
			target_hit.emit(hits)

func _play(animation_name: String) -> void:
	if animator and animator.has_animation(animation_name) and current_animation != animation_name:
		animator.play(animation_name, 0.12)
		current_animation = animation_name
