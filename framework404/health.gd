extends RefCounted
## Health and damage. Signals can be connected to HUD or combat systems.
signal changed(current: int, maximum: int)
signal died

var maximum: int = 100
var current: int = 100

func damage(amount: int) -> int:
    if amount <= 0 or current == 0:
        return 0
    var previous: int = current
    current = maxi(0, current - mini(amount, current))
    changed.emit(current, maximum)
    if current == 0:
        died.emit()
    return previous - current

func heal(amount: int) -> int:
    if amount <= 0 or current == 0:
        return 0
    var previous: int = current
    current += mini(amount, maximum - current)
    if current != previous:
        changed.emit(current, maximum)
    return current - previous

func reset() -> void:
    current = maximum
    changed.emit(current, maximum)
