extends SceneTree
const Health = preload("res://framework/health.gd")
const Inventory = preload("res://framework/inventory.gd")
const Horror = preload("res://framework/horror.gd")
const Quests = preload("res://framework/quests.gd")
const Combat = preload("res://framework/combat.gd")
const Enemy = preload("res://framework/enemy.gd")
const Save = preload("res://framework/save.gd")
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
    print("404_FRAMEWORK_CHECKS:" + str(checks) + ":" + str(failures))
    if failures == 0:
        print("404_FRAMEWORK_OK")
    quit(0 if failures == 0 else 1)
