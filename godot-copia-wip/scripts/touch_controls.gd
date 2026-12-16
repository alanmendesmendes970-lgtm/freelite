extends CanvasLayer

signal look_dragged(delta: Vector2)

var hits_label: Label
var root: Control
var look_finger := -1

func _enter_tree() -> void:
	add_to_group("freelite_touch_controls")

func _ready() -> void:
	root = Control.new()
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

func _input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var touch := event as InputEventScreenTouch
		if touch.pressed:
			if look_finger == -1 and touch.position.x >= get_viewport().get_visible_rect().size.x * 0.5 and not _is_control_at(touch.position):
				look_finger = touch.index
		elif touch.index == look_finger:
			look_finger = -1
	elif event is InputEventScreenDrag:
		var drag := event as InputEventScreenDrag
		if drag.index == look_finger:
			# Matches the real Freelite's touch-look scale (0.005 radians per pixel).
			look_dragged.emit(drag.relative)

func _is_control_at(point: Vector2) -> bool:
	if not root:
		return false
	for child in root.get_children():
		if child is Button and (child as Button).get_global_rect().has_point(point):
			return true
	return false

func set_hits(total: int) -> void:
	if hits_label:
		hits_label.text = "ALVOS ACERTADOS: %d" % total

func _press(action: String) -> void:
	Input.action_press(action)

func _release(action: String) -> void:
	Input.action_release(action)
