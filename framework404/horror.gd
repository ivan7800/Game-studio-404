extends RefCounted
## Bounded sanity resource, independent of visual effects.
signal changed(value: float)
signal exhausted

var value: float = 100.0

func apply_stress(amount: float) -> void:
    if not is_finite(amount) or amount <= 0.0:
        return
    var previous: float = value
    value = maxf(0.0, value - minf(amount, value))
    if value != previous:
        changed.emit(value)
        if value == 0.0:
            exhausted.emit()

func recover(amount: float) -> void:
    if not is_finite(amount) or amount <= 0.0:
        return
    var previous: float = value
    value += minf(amount, 100.0 - value)
    if value != previous:
        changed.emit(value)

func tier() -> int:
    if value <= 0.0:
        return 3
    if value <= 25.0:
        return 2
    if value <= 60.0:
        return 1
    return 0
