extends SceneTree
const Arena = preload("res://framework/physics_arena.tscn")
var checks: int = 0
var failures: int = 0

func verify(condition: bool, label: String) -> void:
    checks += 1
    if not condition:
        failures += 1
        push_error("PHYSICS CHECK FAILED: " + label)

func _initialize() -> void:
    call_deferred("_run")

func frames(count: int) -> void:
    for i in range(count):
        await physics_frame
    await process_frame

func _run() -> void:
    var arena = Arena.instantiate()
    var player = arena.get_node("Player")
    player.scripted_control = true
    root.add_child(arena)
    await frames(90)
    verify(player.is_on_floor(), "gravity and floor contact")
    verify(absf(player.position.y - 0.9) < 0.15, "capsule resting height")
    verify(player.camera.current and not player.body_mesh.visible, "first person")
    player.set_third_person(true)
    verify(player.follow_camera.current and player.body_mesh.visible, "third person")
    player.set_third_person(false)
    verify(player.camera.current and not player.body_mesh.visible, "return first person")
    player.look(Vector2(0, 10000))
    verify(absf(player.pivot.rotation.x) <= 1.451, "pitch clamp")
    player.look(Vector2(0, -580))
    verify(absf(player.pivot.rotation.x) < 0.01, "pitch reset")

    player.test_direction = Vector2.RIGHT
    await frames(90)
    verify(player.position.x > 1.7, "movement to wall")
    verify(player.position.x < 2.25, "wall blocks capsule")
    verify(player.is_on_floor(), "ground while moving")
    player.test_direction = Vector2.ZERO
    await frames(30)
    verify(absf(player.velocity.x) < 0.05, "deceleration")

    var initial_y: float = player.position.y
    player.test_jump = true
    await frames(15)
    verify(player.position.y > initial_y + 0.3, "jump height")
    verify(not player.is_on_floor(), "airborne")
    await frames(100)
    verify(player.is_on_floor() and absf(player.position.y - initial_y) < 0.15, "landing")

    var start: float = player.position.z
    player.test_direction = Vector2(0, -1)
    await frames(30)
    var walking: float = absf(player.position.z - start)
    verify(walking > 0.5, "forward travel")
    player.test_direction = Vector2.ZERO
    await frames(30)
    start = player.position.z
    player.test_sprint = true
    player.test_direction = Vector2(0, -1)
    await frames(30)
    var running: float = absf(player.position.z - start)
    verify(running > walking + 0.3, "sprint faster")
    player.test_direction = Vector2.ZERO
    player.test_sprint = false
    await frames(30)
    verify(absf(player.velocity.z) < 0.05, "stop forward")
    # ActionMap bindings and real player processing; simulated input, not a physical pad.
    verify(InputMap.has_action("f404_forward"), "named movement")
    verify(is_equal_approx(InputMap.action_get_deadzone("f404_forward"),0.22),"stick deadzone")
    var axis := InputEventJoypadMotion.new()
    axis.axis = JOY_AXIS_LEFT_Y
    axis.axis_value = -1.0
    verify(InputMap.event_is_action(axis,"f404_forward"),"left stick mapping")
    var button := InputEventJoypadButton.new()
    button.button_index = JOY_BUTTON_A
    button.pressed = true
    verify(InputMap.event_is_action(button,"f404_jump"),"south face button mapping")
    button.button_index = JOY_BUTTON_RIGHT_SHOULDER
    verify(InputMap.event_is_action(button,"f404_attack"),"attack mapping")
    player.scripted_control = false
    var x: float = player.position.x
    Input.action_press("f404_left",0.9)
    await frames(24)
    Input.action_release("f404_left")
    await frames(25)
    verify(player.position.x < x-0.3,"action drives actual player")
    var yaw: float = player.rotation.y
    Input.action_press("f404_look_right",0.8)
    await frames(24)
    Input.action_release("f404_look_right")
    verify(absf(player.rotation.y-yaw)>0.1,"right stick action turns camera")
    verify(not Input.is_action_pressed("f404_look_right"),"action released")
    print("404_PHYSICS_CHECKS:" + str(checks) + ":" + str(failures))
    if failures == 0:
        print("404_PHYSICS_OK")
    arena.queue_free()
    await process_frame
    quit(0 if failures == 0 else 1)
