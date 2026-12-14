extends SceneTree
const Health = preload("res://framework/health.gd")
const Inventory = preload("res://framework/inventory.gd")
const Horror = preload("res://framework/horror.gd")
const Quests = preload("res://framework/quests.gd")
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
    print("404_FRAMEWORK_CHECKS:" + str(checks) + ":" + str(failures))
    if failures == 0:
        print("404_FRAMEWORK_OK")
    quit(0 if failures == 0 else 1)
