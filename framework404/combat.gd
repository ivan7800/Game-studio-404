extends RefCounted
## Deterministic attack resolution. Range and line of sight supplied by caller.
var cooldown: float = 0.0
var stamina: float = 100.0

func tick(delta: float) -> void:
    if not is_finite(delta) or delta <= 0.0:
        return
    cooldown = maxf(0.0, cooldown - delta)
    stamina = minf(100.0, stamina + minf(delta, 10.0) * 10.0)

func attack(target: RefCounted, distance: float, visible: bool, damage: int = 20) -> bool:
    if target == null or not target.has_method("damage"):
        return false
    if not is_finite(distance) or distance < 0.0 or distance > 2.0 or not visible:
        return false
    if cooldown > 0.0 or stamina < 25.0 or damage <= 0 or damage > 100:
        return false
    var dealt: int = target.damage(damage)
    if dealt <= 0:
        return false
    stamina -= 25.0
    cooldown = 0.5
    return true
