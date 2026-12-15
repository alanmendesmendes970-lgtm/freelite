extends CharacterBody3D

const MODEL_PATH := "res://character_soldier_anim.glb"
const WALK_SPEED := 5.2
const JUMP_VELOCITY := 6.2
var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var model: Node3D
var animator: AnimationPlayer
var current_animation := ""
var camera: Camera3D

func _ready() -> void:
	name = "Player"
	var capsule := CollisionShape3D.new()
	var shape := CapsuleShape3D.new()
	shape.radius = 0.38
	shape.height = 1.8
	capsule.shape = shape
	capsule.position.y = 0.9
	add_child(capsule)
	var packed := load(MODEL_PATH) as PackedScene
	if packed:
		model = packed.instantiate() as Node3D
		if model:
			model.name = "FreeliteSoldierOriginal"
			add_child(model)
			var players := model.find_children("*", "AnimationPlayer", true, false)
			if not players.is_empty():
				animator = players[0] as AnimationPlayer
				if animator and animator.has_animation("idle"):
					_play("idle")
	var pivot := Node3D.new()
	pivot.name = "CameraPivot"
	pivot.position.y = 1.35
	add_child(pivot)
	camera = Camera3D.new()
	camera.name = "FollowCamera"
	camera.position = Vector3(0, 2.4, 6.5)
	camera.current = true
	pivot.add_child(camera)
	camera.look_at(Vector3(0, 1.1, 0), Vector3.UP)

func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= gravity * delta
	elif Input.is_action_just_pressed("jump"):
		velocity.y = JUMP_VELOCITY
	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var direction := Vector3(input.x, 0, input.y)
	if direction.length_squared() > 0.01:
		direction = direction.normalized()
		velocity.x = direction.x * WALK_SPEED
		velocity.z = direction.z * WALK_SPEED
		rotation.y = atan2(-direction.x, -direction.z)
		_play("run" if Input.is_action_pressed("move_forward") or Input.is_action_pressed("move_back") else "walk")
	else:
		velocity.x = move_toward(velocity.x, 0.0, WALK_SPEED * 5.0 * delta)
		velocity.z = move_toward(velocity.z, 0.0, WALK_SPEED * 5.0 * delta)
		if is_on_floor():
			_play("idle")
	if not is_on_floor() and animator and animator.has_animation("jump"):
		_play("jump")
	move_and_slide()

func _play(animation_name: String) -> void:
	if animator and animator.has_animation(animation_name) and current_animation != animation_name:
		animator.play(animation_name)
		current_animation = animation_name
