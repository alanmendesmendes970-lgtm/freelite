extends CanvasLayer

func _ready() -> void:
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_PASS
	add_child(root)
	var definitions := [["↑", "move_forward", Vector2(92, -150)], ["↓", "move_back", Vector2(92, -58)], ["←", "move_left", Vector2(0, -104)], ["→", "move_right", Vector2(184, -104)], ["PULAR", "jump", Vector2(-142, -108)]]
	for item in definitions:
		var action: String = item[1]
		var button := Button.new()
		button.text = item[0]
		button.custom_minimum_size = Vector2(82, 82) if action != "jump" else Vector2(118, 92)
		button.size = button.custom_minimum_size
		button.position = item[2]
		button.anchor_left = 0.0 if action != "jump" else 1.0
		button.anchor_right = button.anchor_left
		button.anchor_top = 1.0
		button.anchor_bottom = 1.0
		button.add_theme_font_size_override("font_size", 22)
		button.modulate = Color(1, 1, 1, 0.82)
		root.add_child(button)
		button.button_down.connect(_press.bind(action))
		button.button_up.connect(_release.bind(action))

func _press(action: String) -> void:
	Input.action_press(action)

func _release(action: String) -> void:
	Input.action_release(action)
