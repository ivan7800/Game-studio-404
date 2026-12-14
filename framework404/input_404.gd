extends RefCounted
## Named actions; existing InputMap customizations are preserved.
const DEADZONE: float = 0.22
const AXES = {
    "f404_left": [JOY_AXIS_LEFT_X,-1.0], "f404_right": [JOY_AXIS_LEFT_X,1.0],
    "f404_forward": [JOY_AXIS_LEFT_Y,-1.0], "f404_back": [JOY_AXIS_LEFT_Y,1.0],
    "f404_look_left": [JOY_AXIS_RIGHT_X,-1.0], "f404_look_right": [JOY_AXIS_RIGHT_X,1.0],
    "f404_look_up": [JOY_AXIS_RIGHT_Y,-1.0], "f404_look_down": [JOY_AXIS_RIGHT_Y,1.0]
}
const KEYS = {
    "f404_left":[KEY_A,KEY_LEFT], "f404_right":[KEY_D,KEY_RIGHT],
    "f404_forward":[KEY_W,KEY_UP], "f404_back":[KEY_S,KEY_DOWN],
    "f404_jump":[KEY_SPACE], "f404_sprint":[KEY_SHIFT], "f404_camera":[KEY_V],
    "f404_use":[KEY_E], "f404_attack":[KEY_F], "f404_choice_one":[KEY_1],
    "f404_choice_two":[KEY_2], "f404_save":[KEY_F5], "f404_load":[KEY_F9]
}
const BUTTONS = {
    "f404_jump":JOY_BUTTON_A, "f404_use":JOY_BUTTON_X, "f404_attack":JOY_BUTTON_RIGHT_SHOULDER,
    "f404_sprint":JOY_BUTTON_LEFT_STICK, "f404_camera":JOY_BUTTON_RIGHT_STICK,
    "f404_choice_one":JOY_BUTTON_DPAD_LEFT, "f404_choice_two":JOY_BUTTON_DPAD_RIGHT,
    "f404_save":JOY_BUTTON_DPAD_UP, "f404_load":JOY_BUTTON_DPAD_DOWN
}

static func install() -> void:
    var names: Array = KEYS.keys()
    for name in AXES:
        if not name in names: names.append(name)
    for name in names:
        if InputMap.has_action(name):
            continue
        InputMap.add_action(name, DEADZONE)
        for key in KEYS.get(name,[]):
            var event := InputEventKey.new()
            event.physical_keycode = key
            InputMap.action_add_event(name,event)
        if AXES.has(name):
            var axis := InputEventJoypadMotion.new()
            axis.device = -1
            axis.axis = AXES[name][0]
            axis.axis_value = AXES[name][1]
            InputMap.action_add_event(name,axis)
        if BUTTONS.has(name):
            var button := InputEventJoypadButton.new()
            button.device = -1
            button.button_index = BUTTONS[name]
            InputMap.action_add_event(name,button)

static func movement() -> Vector2:
    return Input.get_vector("f404_left","f404_right","f404_forward","f404_back")

static func view() -> Vector2:
    return Input.get_vector("f404_look_left","f404_look_right","f404_look_up","f404_look_down")
