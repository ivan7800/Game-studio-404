extends CharacterBody3D
const Controls = preload("res://framework/input_404.gd")
## Reusable walking controller: Y-up, -Z forward, fixed collision capsule.
@export var speed: float = 4.0
@export var sprint_speed: float = 6.5
@export var acceleration: float = 24.0
@export var gravity: float = 9.8
@export var jump_speed: float = 4.5
@export var mouse_sensitivity: float = 0.0025
@export_range(0.5, 5.0) var stick_look_speed: float = 2.2
@export var invert_stick_y: bool = false
@export var third_person: bool = false

@onready var pivot: Node3D = $Pivot
@onready var camera: Camera3D = $Pivot/Camera3D
@onready var arm: SpringArm3D = $Pivot/SpringArm3D
@onready var follow_camera: Camera3D = $Pivot/SpringArm3D/FollowCamera
@onready var body_mesh: MeshInstance3D = $BodyMesh

var _pitch: float = 0.0
var scripted_control: bool = false
var test_direction: Vector2 = Vector2.ZERO
var test_jump: bool = false
var test_sprint: bool = false

func _ready() -> void:
    Controls.install()
    arm.add_excluded_object(get_rid())
    set_third_person(third_person)

func set_third_person(enabled: bool) -> void:
    third_person = enabled
    body_mesh.visible = enabled
    if enabled:
        follow_camera.make_current()
    else:
        camera.make_current()

func look(relative: Vector2) -> void:
    if not relative.is_finite():
        return
    rotate_y(-relative.x * mouse_sensitivity)
    _pitch = clampf(_pitch - relative.y * mouse_sensitivity, -1.45, 1.45)
    pivot.rotation.x = _pitch

func _unhandled_input(event: InputEvent) -> void:
    if scripted_control:
        return
    if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
        Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
    elif event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
        look(event.relative)
    elif event is InputEventKey and event.pressed and not event.echo:
        if event.physical_keycode == KEY_ESCAPE:
            Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _physics_process(delta: float) -> void:
    var direction: Vector2
    var jump: bool
    var sprint: bool
    if scripted_control:
        direction = test_direction
        jump = test_jump
        sprint = test_sprint
        test_jump = false
    else:
        direction = Controls.movement()
        jump = Input.is_action_just_pressed("f404_jump")
        sprint = Input.is_action_pressed("f404_sprint")
        if Input.is_action_just_pressed("f404_camera"):
            set_third_person(not third_person)
        var stick: Vector2 = Controls.view()
        if invert_stick_y: stick.y = -stick.y
        if stick.is_finite():
            rotate_y(-stick.x * stick_look_speed * delta)
            _pitch = clampf(_pitch - stick.y * stick_look_speed * delta,-1.45,1.45)
            pivot.rotation.x = _pitch
    if not direction.is_finite():
        direction = Vector2.ZERO
    direction = direction.limit_length(1.0)
    var wish: Vector3 = basis * Vector3(direction.x, 0.0, direction.y)
    var max_speed: float = sprint_speed if sprint else speed
    velocity.x = move_toward(velocity.x, wish.x * max_speed, acceleration * delta)
    velocity.z = move_toward(velocity.z, wish.z * max_speed, acceleration * delta)
    if not is_on_floor():
        velocity.y -= gravity * delta
    elif jump:
        velocity.y = jump_speed
    else:
        velocity.y = 0.0
    move_and_slide()
