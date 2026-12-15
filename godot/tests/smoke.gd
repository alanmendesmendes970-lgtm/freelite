extends SceneTree

func _initialize() -> void:
	call_deferred("run_checks")

func run_checks() -> void:
	var world = load("res://scenes/main.tscn").instantiate()
	root.add_child(world)
	for i in range(8):
		await physics_frame
	var player = world.get_node("Player")
	if not player.model or not player.animator:
		printerr("FAIL: personagem ou animações ausentes")
		quit(1)
		return
	var anims = player.animator.get_animation_list()
	print("MODEL_OK animations=", anims)
	player._fire()
	print("HITS_AFTER_SHOT=", player.hits)
	if player.hits != 1:
		printerr("FAIL: tiro não acertou o alvo central")
		quit(1)
		return
	var before: Vector3 = player.position
	Input.action_press("move_forward")
	for i in range(20):
		await physics_frame
	Input.action_release("move_forward")
	print("MOVEMENT from=",before," to=",player.position)
	if player.position.z >= before.z - 0.1:
		printerr("FAIL: personagem não avançou")
		quit(1)
		return
	print("TESTS_PASS")
	quit(0)
