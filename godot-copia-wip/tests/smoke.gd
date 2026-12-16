extends SceneTree

func _initialize() -> void:
	call_deferred("run_checks")

func run_checks() -> void:
	var world = load("res://scenes/main.tscn").instantiate()
	root.add_child(world)
	for i in range(20):
		await physics_frame
	var player = world.get_node("Player")
	var spawn_ground: float = world._height_at(player.position.x, player.position.z)
	var spawn_feet: float = player.position.y - 0.9
	print("SPAWN ground=", spawn_ground, " feet=", spawn_feet, " floor=", player.is_on_floor())
	if absf(spawn_feet - spawn_ground) > 0.20 or not player.is_on_floor():
		printerr("FAIL: jogador não está apoiado no terreno no spawn")
		quit(1)
		return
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
