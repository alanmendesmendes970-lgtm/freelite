extends CanvasLayer

var hits_label: Label

func _ready() -> void:
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)
	var definitions := [["↑", "move_forward", Vector2(92, -150)], ["↓", "move_back", Vector2(92, -58)], ["←", "move_left", Vector2(0, -104)], ["→", "move_right", Vector2(184, -104)], ["PULAR", "jump", Vector2(-142, -108)], ["ATIRAR", "shoot", Vector2(-142, -216)]]
	for item in definitions:
		var action: String = item[1]
		var button := Button.new()
		button.text = item[0]
		button.custom_minimum_size = Vector2(82, 82) if action.begins_with("move_") else Vector2(118, 92)
		button.size = button.custom_minimum_size
		button.anchor_left = 0.0 if action.begins_with("move_") else 1.0
		button.anchor_right = button.anchor_left
		button.anchor_top = 1.0
		button.anchor_bottom = 1.0
		button.position = item[2]
		button.add_theme_font_size_override("font_size", 22)
		button.modulate = Color(1, 1, 1, 0.82)
		root.add_child(button)
		button.button_down.connect(_press.bind(action))
		button.button_up.connect(_release.bind(action))
	hits_label = Label.new()
	hits_label.position = Vector2(20, 20)
	hits_label.add_theme_font_size_override("font_size", 25)
	root.add_child(hits_label)
	set_hits(0)
	var crosshair := Label.new()
	crosshair.text = "+"
	crosshair.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	crosshair.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	crosshair.set_anchors_preset(Control.PRESET_CENTER)
	crosshair.position = Vector2(-16, -16)
	crosshair.size = Vector2(32, 32)
	crosshair.add_theme_font_size_override("font_size", 26)
	root.add_child(crosshair)

func set_hits(total: int) -> void:
	if hits_label:
		hits_label.text = "ALVOS ACERTADOS: %d" % total

func _press(action: String) -> void:
	Input.action_press(action)

func _release(action: String) -> void:
	Input.action_release(action)
