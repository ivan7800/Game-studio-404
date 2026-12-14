extends SceneTree
const Health = preload("res://framework/health.gd")
const Inventory = preload("res://framework/inventory.gd")
const Horror = preload("res://framework/horror.gd")
const Quests = preload("res://framework/quests.gd")
const Combat = preload("res://framework/combat.gd")
const Enemy = preload("res://framework/enemy.gd")
const Save = preload("res://framework/save.gd")
const Dialogue = preload("res://framework/dialogue.gd")
const Interaction = preload("res://framework/interaction.gd")
const Atmosphere = preload("res://framework/atmosphere.gd")
const HorrorFX = preload("res://framework/horror_fx.gd")
const Hud = preload("res://framework/hud.gd")
const AudioMix = preload("res://framework/audio_mix.gd")
var failures: int = 0
var checks: int = 0
var deaths: int = 0
var exhaustions: int = 0

func verify(condition: bool, label: String) -> void:
    checks += 1
    if not condition:
        failures += 1
        push_error("FRAMEWORK CHECK FAILED: " + label)

func _initialize() -> void:
    var health = Health.new()
    health.died.connect(func(): deaths += 1)
    verify(health.damage(-1) == 0 and health.current == 100, "invalid damage")
    verify(health.damage(25) == 25 and health.current == 75, "damage")
    verify(health.heal(99) == 25 and health.current == 100, "heal clamp")
    verify(health.damage(999) == 100 and health.current == 0, "death clamp")
    verify(health.damage(1) == 0 and deaths == 1, "death once")
    verify(health.heal(1) == 0 and health.current == 0, "no implicit revive")
    health.reset()
    verify(health.current == 100, "reset")

    var inventory = Inventory.new()
    verify(not inventory.add("../bad"), "invalid id")
    verify(inventory.add("key", 2) and inventory.count("key") == 2, "add")
    verify(not inventory.remove("key", 3) and inventory.count("key") == 2, "atomic remove")
    verify(inventory.add("key", 97) and not inventory.add("key", 1), "stack cap")
    var copied: Dictionary = inventory.snapshot()
    copied["key"] = 0
    verify(inventory.count("key") == 99, "snapshot independent")
    verify(inventory.remove("key", 99) and inventory.count("key") == 0, "empty stack")
    for i in range(16):
        verify(inventory.add("item_" + str(i)), "slot " + str(i))
    verify(not inventory.add("extra"), "slot cap")
    verify(inventory.add("item_0"), "existing stack at slot cap")

    var horror = Horror.new()
    horror.exhausted.connect(func(): exhaustions += 1)
    horror.apply_stress(-3.0)
    verify(horror.value == 100.0, "invalid stress")
    horror.apply_stress(50.0)
    verify(horror.tier() == 1, "uneasy")
    horror.apply_stress(30.0)
    verify(horror.tier() == 2, "panic")
    horror.apply_stress(999.0)
    horror.apply_stress(5.0)
    verify(horror.value == 0.0 and horror.tier() == 3 and exhaustions == 1, "exhaustion once")
    horror.recover(999.0)
    verify(horror.value == 100.0 and horror.tier() == 0, "recover clamp")

    var quests = Quests.new()
    var steps: Array[String] = ["find_key", "open_door"]
    var duplicate: Array[String] = ["key", "key"]
    verify(not quests.configure(duplicate), "duplicate quest")
    verify(quests.configure(steps), "configure quest")
    verify(not quests.complete("open_door"), "no skipping")
    verify(quests.complete("find_key"), "first quest")
    verify(not quests.complete("find_key"), "no duplicate progression")
    verify(quests.complete("open_door") and quests.finished(), "quest complete")
    var combat = Combat.new()
    var target = Health.new()
    verify(not combat.attack(target, 3.0, true), "range reject")
    verify(not combat.attack(target, 1.0, false), "occluded reject")
    verify(combat.attack(target, 1.0, true) and target.current == 80, "attack damage")
    verify(not combat.attack(target, 1.0, true), "cooldown")
    combat.tick(0.5)
    verify(combat.attack(target, 1.0, true) and target.current == 60, "cooldown elapsed")
    verify(is_equal_approx(combat.stamina, 55.0), "stamina cost")
    combat.tick(100.0)
    verify(combat.stamina == 100.0, "stamina cap")
    verify(not combat.attack(target, -1.0, true), "invalid range")
    target.damage(100)
    verify(not combat.attack(target, 1.0, true), "dead target")

    var enemy = Enemy.new()
    verify(enemy.update(20.0, true, 0.1) == Enemy.State.PATROL, "outside perception")
    verify(enemy.update(8.0, true, 0.1) == Enemy.State.CHASE, "chase")
    verify(enemy.update(1.0, true, 0.1) == Enemy.State.ATTACK, "attack")
    verify(enemy.update(1.0, false, 1.0) == Enemy.State.SEARCH, "lost target")
    verify(enemy.update(20.0, false, 2.0) == Enemy.State.PATROL, "search timeout")
    verify(enemy.update(-1.0, true, 0.1) == Enemy.State.PATROL, "invalid perception")

    var saves = Save.new()
    var prefix: String = "user://framework_qa_" + str(Time.get_ticks_usec())
    var state: Dictionary = {"health": 70, "sanity": 80, "quest": 1, "inventory": {"key": 2}}
    verify(saves.load_latest(prefix).is_empty(), "missing save")
    verify(saves.store(prefix, state), "write first")
    verify(saves.load_latest(prefix).get("generation") == 1, "read first generation")
    state.health = 30
    verify(saves.store(prefix, state), "write second")
    verify(saves.load_latest(prefix).get("state", {}).get("health") == 30, "read newest")
    var damaged := FileAccess.open(prefix + ".b.json", FileAccess.WRITE)
    if damaged != null:
        damaged.store_string("corrupt")
        damaged.close()
    verify(saves.load_latest(prefix).get("state", {}).get("health") == 70, "fallback to previous")
    state.health = -5
    verify(not saves.store(prefix, state), "invalid state rejected")
    verify(saves.load_latest(prefix).get("generation") == 1, "invalid save preserves slot")
    DirAccess.remove_absolute(ProjectSettings.globalize_path(prefix + ".a.json"))
    DirAccess.remove_absolute(ProjectSettings.globalize_path(prefix + ".b.json"))
    var dialogue = Dialogue.new()
    var graph: Dictionary = {
        "start": {"text": "A door whispers.", "choices": [{"text": "Listen", "next": "end"}]},
        "end": {"text": "It knows your name.", "choices": []}
    }
    verify(dialogue.configure(graph, "start"), "dialogue configure")
    verify(dialogue.line().text == "A door whispers.", "dialogue first line")
    verify(not dialogue.choose(9), "invalid choice")
    verify(not dialogue.close(), "nonterminal close rejected")
    verify(dialogue.choose(0) and dialogue.current == "end", "dialogue branch")
    verify(dialogue.close() and dialogue.line().is_empty(), "dialogue finish")
    verify(not dialogue.configure({"bad": {"text":"bad","choices":[{"text":"x","next":"missing"}]}}, "bad"), "dangling edge")

    var door = Interaction.new()
    var keys = Inventory.new()
    verify(door.use(3.0, true, keys) == "OUT_OF_REACH", "door reach")
    verify(door.use(1.0, false, keys) == "OUT_OF_REACH", "door occlusion")
    verify(door.use(1.0, true, keys) == "LOCKED", "door locked")
    keys.add("key")
    verify(door.use(1.0, true, keys) == "OPENED" and not door.locked, "key unlock")
    verify(keys.count("key") == 1, "key retained")
    verify(door.use(1.0, true, keys) == "CLOSED" and not door.opened, "door close")
    verify(door.use(1.0, true) == "OPENED", "unlocked reopen")

    var atmosphere = Atmosphere.new()
    verify(not atmosphere.select("unknown"), "unknown weather")
    verify(atmosphere.select("storm"), "storm selected")
    atmosphere.tick(0.2)
    verify(atmosphere.current.x > 0.0 and atmosphere.current.x < 0.85, "smooth transition")
    atmosphere.tick(-1.0)
    atmosphere.tick(10.0)
    verify(atmosphere.current.is_equal_approx(Vector3(0.85, 1.0, 0.3)), "storm settles")
    verify(atmosphere.select("clear"), "clear selected")
    atmosphere.tick(10.0)
    verify(atmosphere.snapshot().rain == 0.0, "rain clears")

    var fx = HorrorFX.new()
    verify(fx.sample(100.0).vignette == 0.0, "calm fx")
    verify(fx.sample(0.0).vignette > fx.sample(50.0).vignette, "stress scaling")
    verify(fx.sample(0.0, true).vignette < fx.sample(0.0).vignette, "reduced effects")
    verify(fx.sample(-100.0).camera_shake == 0.0, "no forced shake")

    var hud = Hud.new()
    verify(hud.snapshot(50, 100, 25.0, "Find key").health_ratio == 0.5, "HUD health")
    verify(hud.snapshot(50, 100, 25.0, "Find key").sanity_ratio == 0.25, "HUD sanity")
    verify(hud.snapshot(10, 100, 100.0, "").critical, "HUD critical")
    verify(hud.snapshot(200, 100, -5.0, "").health_ratio == 1.0, "HUD clamp")

    var mix = AudioMix.new()
    verify(is_equal_approx(mix.gain(0.0, 10.0), 0.0), "audio near")
    verify(mix.gain(5.0, 10.0) < mix.gain(0.0, 10.0), "audio attenuation")
    verify(mix.gain(10.0, 10.0) == -80.0, "audio range")
    verify(mix.set_volume(0.5) and mix.gain(0.0, 10.0) < -5.0, "audio master")
    mix.muted = true
    verify(mix.gain(0.0, 10.0) == -80.0, "audio mute")
    verify(mix.gain(-1.0, 0.0) == -80.0, "audio invalid")
    print("404_FRAMEWORK_CHECKS:" + str(checks) + ":" + str(failures))
    if failures == 0:
        print("404_FRAMEWORK_OK")
    quit(0 if failures == 0 else 1)
