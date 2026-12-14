extends Node3D
## Short playable integration demonstrator; original procedural greybox assets.
const Player = preload("res://framework/player_3d.tscn")
const Health = preload("res://framework/health.gd")
const Inventory = preload("res://framework/inventory.gd")
const Horror = preload("res://framework/horror.gd")
const Quests = preload("res://framework/quests.gd")
const Combat = preload("res://framework/combat.gd")
const Enemy = preload("res://framework/enemy.gd")
const Save = preload("res://framework/save.gd")
const Door = preload("res://framework/interaction.gd")
const Atmosphere = preload("res://framework/atmosphere.gd")
const Dialogue = preload("res://framework/dialogue.gd")
const HorrorFX = preload("res://framework/horror_fx.gd")
const Hud = preload("res://framework/hud.gd")
const AudioMix = preload("res://framework/audio_mix.gd")
const STEPS: Array[String] = ["key", "door", "enemy", "exit"]
const SAVE_SLOT = "user://horror_lab_checkpoint"
var health = Health.new()
var inventory = Inventory.new()
var sanity = Horror.new()
var quest = Quests.new()
var combat = Combat.new()
var enemy_health = Health.new()
var enemy_combat = Combat.new()
var enemy_ai = Enemy.new()
var saves = Save.new()
var door = Door.new()
var atmosphere = Atmosphere.new()
var dialogue = Dialogue.new()
var fx = HorrorFX.new()
var hud = Hud.new()
var mix = AudioMix.new()
var player: CharacterBody3D
var monster: CharacterBody3D
var gate: StaticBody3D
var key_mesh: MeshInstance3D
var exit_mesh: MeshInstance3D
var environment: Environment
var light: DirectionalLight3D
var audio: AudioStreamPlayer
var status: Label
var objectives: Label
var narrative: Label
var shade: ColorRect
var feedback: String = "Find the brass key."
var queued: String = ""
var qa_mode: bool = false
var ended: bool = false
var checks: int = 0
var failures: int = 0
var checkpoint: String = SAVE_SLOT

func material(color: Color, glow: bool = false) -> StandardMaterial3D:
    var mat := StandardMaterial3D.new()
    mat.albedo_color = color
    mat.roughness = 0.9
    if glow:
        mat.emission_enabled = true
        mat.emission = color
        mat.emission_energy_multiplier = 0.7
    return mat

func box_mesh(size: Vector3, color: Color, glow: bool = false) -> MeshInstance3D:
    var node := MeshInstance3D.new()
    var mesh := BoxMesh.new()
    mesh.size = size
    node.mesh = mesh
    node.material_override = material(color, glow)
    return node

func solid(pos: Vector3, size: Vector3, color: Color) -> StaticBody3D:
    var body := StaticBody3D.new()
    var collider := CollisionShape3D.new()
    var shape := BoxShape3D.new()
    shape.size = size
    collider.shape = shape
    body.add_child(collider)
    body.add_child(box_mesh(size, color))
    add_child(body)
    body.position = pos
    return body

func prop(pos: Vector3, size: Vector3, color: Color, glow: bool = false) -> MeshInstance3D:
    var node := box_mesh(size, color, glow)
    add_child(node)
    node.position = pos
    return node

func _ready() -> void:
    qa_mode = "--qa-lab" in OS.get_cmdline_user_args()
    if qa_mode:
        checkpoint = "user://horror_lab_qa_" + str(Time.get_ticks_usec())
    quest.configure(STEPS)
    build_world()
    build_ui()
    build_audio()
    atmosphere.select("mist")
    if qa_mode:
        player.set("scripted_control", true)
        call_deferred("_qa")
    else:
        Input.mouse_mode = Input.MOUSE_MODE_CAPTURED

func build_world() -> void:
    var world := WorldEnvironment.new()
    environment = Environment.new()
    environment.background_mode = Environment.BG_COLOR
    environment.background_color = Color(0.035, 0.045, 0.05)
    environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
    environment.ambient_light_color = Color(0.42, 0.5, 0.53)
    environment.ambient_light_energy = 0.45
    environment.fog_enabled = true
    environment.fog_light_color = Color(0.12, 0.16, 0.17)
    environment.fog_density = 0.025
    world.environment = environment
    add_child(world)
    light = DirectionalLight3D.new()
    add_child(light)
    light.rotation_degrees = Vector3(-55, -35, 0)
    light.light_color = Color(0.77, 0.82, 0.79)
    light.light_energy = 0.75
    var stone := Color(0.21, 0.25, 0.25)
    solid(Vector3(0,-0.5,-5), Vector3(8,1,22), Color(0.17,0.19,0.19))
    solid(Vector3(-4,1.8,-5), Vector3(0.4,3.6,22), stone)
    solid(Vector3(4,1.8,-5), Vector3(0.4,3.6,22), stone)
    solid(Vector3(0,1.8,6), Vector3(8,3.6,0.4), stone)
    solid(Vector3(0,1.8,-16), Vector3(8,3.6,0.4), stone)
    solid(Vector3(-2.8,1.8,-3), Vector3(2.4,3.6,0.35), stone)
    solid(Vector3(2.8,1.8,-3), Vector3(2.4,3.6,0.35), stone)
    gate = solid(Vector3(0,1.8,-3), Vector3(3.2,3.6,0.35), Color(0.32,0.22,0.14))
    for z in [3.0,-1.0,-6.0,-12.0]:
        prop(Vector3(-3.7,2.4,z), Vector3(0.15,0.5,0.4), Color(0.72,0.43,0.18), true)
        var lamp := OmniLight3D.new()
        add_child(lamp)
        lamp.position = Vector3(-3.2,2.2,z)
        lamp.light_color = Color(0.85,0.5,0.25)
        lamp.light_energy = 0.8
        lamp.omni_range = 5.0
    key_mesh = prop(Vector3(-2.2,1.0,1.0), Vector3(0.35,0.12,0.18), Color(0.9,0.65,0.16), true)
    exit_mesh = prop(Vector3(0,1.2,-15.5), Vector3(1.0,1.6,0.12), Color(0.12,0.58,0.5), true)
    player = Player.instantiate()
    add_child(player)
    player.position = Vector3(0,1.0,4)
    monster = CharacterBody3D.new()
    var shape := CapsuleShape3D.new()
    shape.radius = 0.4
    shape.height = 1.8
    var collision := CollisionShape3D.new()
    collision.shape = shape
    monster.add_child(collision)
    monster.add_child(box_mesh(Vector3(0.65,1.65,0.6),Color(0.19,0.08,0.09)))
    var eyes := box_mesh(Vector3(0.42,0.09,0.08),Color(0.9,0.12,0.09),true)
    monster.add_child(eyes)
    eyes.position = Vector3(0,0.55,0.32)
    add_child(monster)
    monster.position = Vector3(0,0.9,-8)

func build_ui() -> void:
    var layer := CanvasLayer.new()
    add_child(layer)
    shade = ColorRect.new()
    shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
    shade.color = Color(0.12,0.01,0.01,0)
    shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
    layer.add_child(shade)
    objectives = Label.new()
    objectives.position = Vector2(18,15)
    objectives.add_theme_font_size_override("font_size",22)
    layer.add_child(objectives)
    status = Label.new()
    status.position = Vector2(18,52)
    layer.add_child(status)
    narrative = Label.new()
    narrative.position = Vector2(18,84)
    narrative.add_theme_color_override("font_color",Color(0.95,0.82,0.56))
    layer.add_child(narrative)
    var help := Label.new()
    help.text = "WASD / arrows | Mouse | E interact | F attack | 1/2 dialogue | F5 save | F9 load | V camera | Esc release mouse"
    help.position = Vector2(18,500)
    layer.add_child(help)
    var cross := Label.new()
    cross.text = "+"
    cross.mouse_filter = Control.MOUSE_FILTER_IGNORE
    layer.add_child(cross)
    cross.set_anchors_preset(Control.PRESET_CENTER)
    cross.position -= Vector2(6,12)

func build_audio() -> void:
    # Original quiet procedural drone; no external samples.
    var rate: int = 22050
    var data := PackedByteArray()
    data.resize(rate * 4)
    for i in range(rate * 2):
        var t: float = float(i) / float(rate)
        var value: int = int(1100.0 * sin(TAU*48.0*t) + 600.0 * sin(TAU*73.0*t))
        data.encode_s16(i*2,value)
    var stream := AudioStreamWAV.new()
    stream.format = AudioStreamWAV.FORMAT_16_BITS
    stream.mix_rate = rate
    stream.data = data
    stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
    stream.loop_end = rate*2
    audio = AudioStreamPlayer.new()
    audio.stream = stream
    audio.volume_db = -25.0
    add_child(audio)
    if not qa_mode and DisplayServer.get_name() != "headless":
        audio.play()

func reachable(target: Node3D, max_range: float = 2.0) -> bool:
    var start: Vector3 = player.global_position + Vector3(0,0.4,0)
    var end: Vector3 = target.global_position
    if start.distance_to(end) > max_range:
        return false
    var query := PhysicsRayQueryParameters3D.create(start,end)
    query.exclude = [player.get_rid()]
    var hit := get_world_3d().direct_space_state.intersect_ray(query)
    return hit.is_empty() or hit.get("collider") == target

func interact() -> void:
    if ended or health.current == 0:
        return
    if quest.index == 0 and reachable(key_mesh):
        if inventory.add("key"):
            key_mesh.hide()
            quest.complete("key")
            dialogue.configure({"start":{"text":"The key is warm. Listen to the whisper? 1: Listen / 2: Refuse",
                "choices":[{"text":"Listen","next":"listen"},{"text":"Refuse","next":"refuse"}]},
                "listen":{"text":"It knows your name.","choices":[]},"refuse":{"text":"The whisper fades.","choices":[]}},"start")
            feedback = "Key acquired."
        return
    # Gate center is 1.8m high; player ray origin is 1.3m.
    if quest.index <= 1 and reachable(gate):
        var result: String = door.use(player.global_position.distance_to(gate.global_position),true,inventory)
        feedback = result
        if result == "OPENED" and quest.complete("door"):
            gate.position.y = 5.5
            atmosphere.select("storm")
        return
    if quest.index == 3 and reachable(exit_mesh):
        quest.complete("exit")
        ended = true
        feedback = "YOU ESCAPED. F9 loads your last checkpoint."
    elif quest.index < 3 and reachable(exit_mesh):
        feedback = "The entity blocks your escape."

func attack() -> void:
    if ended or quest.index != 2 or health.current == 0:
        return
    var distance: float = player.global_position.distance_to(monster.global_position)
    if combat.attack(enemy_health,distance,reachable(monster),25):
        feedback = "Entity hit."
        if enemy_health.current == 0:
            quest.complete("enemy")
            monster.hide()
            monster.collision_layer = 0
            monster.collision_mask = 0
            feedback = "Entity banished. Reach the exit."

func choose_dialogue(index: int) -> void:
    if dialogue.choose(index):
        if index == 0:
            sanity.apply_stress(15)
        else:
            sanity.recover(5)
        feedback = str(dialogue.line().get("text",""))
        dialogue.close()

func save_checkpoint() -> bool:
    if ended or health.current == 0:
        return false
    var ok: bool = saves.store(checkpoint,{"health":health.current,"sanity":int(round(sanity.value)),
        "quest":quest.index,"inventory":inventory.snapshot()})
    feedback = "Checkpoint saved." if ok else "Save failed."
    return ok

func load_checkpoint() -> bool:
    var record: Dictionary = saves.load_latest(checkpoint)
    if record.is_empty():
        feedback = "No valid checkpoint."
        return false
    var state: Dictionary = record.state
    var stage: int = int(state.quest)
    if stage < 0 or stage > 3 or int(state.health) <= 0 or (stage > 0 and int(state.inventory.get("key",0)) < 1):
        feedback = "Checkpoint does not match this lab."
        return false
    health.reset()
    health.damage(100-int(state.health))
    sanity.value = float(state.sanity)
    inventory = Inventory.new()
    for item in state.inventory:
        inventory.add(str(item),int(state.inventory[item]))
    quest.configure(STEPS)
    for i in range(stage):
        quest.complete(STEPS[i])
    door = Door.new()
    door.locked = stage < 2
    door.opened = stage >= 2
    gate.position.y = 5.5 if stage >= 2 else 1.8
    key_mesh.visible = stage == 0
    enemy_health.reset()
    if stage >= 3:
        enemy_health.damage(100)
    monster.visible = stage < 3
    monster.collision_layer = 1 if stage < 3 else 0
    monster.collision_mask = 1 if stage < 3 else 0
    monster.position = Vector3(0,0.9,-8)
    monster.velocity = Vector3.ZERO
    player.position = Vector3(0,1, -5 if stage >= 2 else 4)
    player.velocity = Vector3.ZERO
    combat = Combat.new()
    enemy_combat = Combat.new()
    enemy_ai = Enemy.new()
    dialogue = Dialogue.new()
    atmosphere.select("storm" if stage >= 2 else "mist")
    ended = false
    feedback = "Checkpoint restored."
    return true

func _unhandled_input(event: InputEvent) -> void:
    if qa_mode or not event is InputEventKey or not event.pressed or event.echo:
        return
    match event.physical_keycode:
        KEY_E: queued = "use"
        KEY_F: queued = "attack"
        KEY_1: queued = "one"
        KEY_2: queued = "two"
        KEY_F5: queued = "save"
        KEY_F9: queued = "load"

func _physics_process(delta: float) -> void:
    if not qa_mode:
        var action: String = queued
        queued = ""
        match action:
            "use": interact()
            "attack": attack()
            "one": choose_dialogue(0)
            "two": choose_dialogue(1)
            "save": save_checkpoint()
            "load": load_checkpoint()
        combat.tick(delta)
        enemy_combat.tick(delta)
        if quest.index == 2 and health.current > 0:
            var offset: Vector3 = player.global_position-monster.global_position
            var distance: float = offset.length()
            var visible: bool = reachable(monster,12.0)
            var state: int = enemy_ai.update(distance,visible,delta)
            if state == Enemy.State.CHASE:
                var direction: Vector3 = Vector3(offset.x,0,offset.z).normalized()
                monster.velocity = direction*1.25
                monster.move_and_slide()
            elif state == Enemy.State.ATTACK:
                enemy_combat.attack(health,distance,visible,12)
            sanity.apply_stress(delta*1.2)
        if health.current == 0:
            ended = true
            feedback = "YOU DIED. F9 loads your last checkpoint."
    atmosphere.tick(delta)
    var weather: Dictionary = atmosphere.snapshot()
    environment.fog_density = 0.015 + float(weather.fog)*0.07
    light.light_energy = float(weather.light)*0.8
    var effects: Dictionary = fx.sample(sanity.value,true)
    shade.color.a = float(effects.vignette)*0.5
    audio.volume_db = minf(-18.0,mix.gain(0.0,12.0,0.12)+float(effects.ambience_gain_db)*0.3)
    var goals: Array[String] = ["Find the key","Unlock the gate","Banish the entity (F)","Reach the green exit","Escaped"]
    var snapshot: Dictionary = hud.snapshot(health.current,health.maximum,sanity.value,goals[mini(quest.index,4)])
    objectives.text = "HORROR LAB 404  |  " + str(snapshot.objective)
    status.text = "Health %d   Sanity %d   Stamina %d   Key %d" % [health.current,int(sanity.value),int(combat.stamina),inventory.count("key")]
    narrative.text = str(dialogue.line().get("text",feedback))

func verify(condition: bool, label: String) -> void:
    checks += 1
    if not condition:
        failures += 1
        push_error("LAB CHECK FAILED: "+label)

func settle() -> void:
    await get_tree().physics_frame
    await get_tree().physics_frame

func _qa() -> void:
    # Uses actual scene and physics ray queries; scripted positions and actions.
    await settle()
    verify(quest.index==0 and health.current==100,"initial state")
    interact()
    verify(quest.index==0,"distant key rejected")
    player.position=Vector3(0,0.9,-1.7)
    await settle()
    interact()
    verify(door.locked and quest.index==0,"locked gate")
    player.position=Vector3(-2.2,0.9,2)
    await settle()
    interact()
    verify(quest.index==1 and inventory.count("key")==1 and not key_mesh.visible,"key pickup")
    choose_dialogue(0)
    verify(sanity.value==85,"dialogue stress")
    verify(save_checkpoint(),"save after key")
    player.position=Vector3(0,0.9,-1.7)
    await settle()
    interact()
    verify(quest.index==2 and gate.position.y>5,"door opens")
    verify(load_checkpoint() and quest.index==1 and door.locked,"restore gate checkpoint")
    player.position=Vector3(0,0.9,-1.7)
    await settle()
    interact()
    verify(quest.index==2,"reopen gate")
    player.position=Vector3(0,0.9,-6.7)
    await settle()
    attack()
    verify(enemy_health.current==75,"real scene attack")
    attack()
    verify(enemy_health.current==75,"attack cooldown")
    for i in range(3):
        combat.tick(2.5)
        attack()
    verify(quest.index==3 and enemy_health.current==0 and not monster.visible,"enemy defeated")
    verify(save_checkpoint(),"save defeated state")
    verify(load_checkpoint() and quest.index==3 and not monster.visible,"restore defeated state")
    player.position=Vector3(0,0.9,-14.5)
    await settle()
    interact()
    verify(ended and quest.finished(),"escape complete")
    DirAccess.remove_absolute(ProjectSettings.globalize_path(checkpoint+".a.json"))
    DirAccess.remove_absolute(ProjectSettings.globalize_path(checkpoint+".b.json"))
    print("404_LAB_CHECKS:"+str(checks)+":"+str(failures))
    if failures==0:
        print("404_LAB_OK")
    get_tree().quit(0 if failures==0 else 1)
