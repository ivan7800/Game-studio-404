extends RefCounted
## Audio mix policy. Caller applies dB values to AudioServer or players.
var master: float = 1.0
var muted: bool = false

func set_volume(value: float) -> bool:
    if not is_finite(value):
        return false
    master = clampf(value, 0.0, 1.0)
    return true

func gain(distance: float, radius: float, intensity: float = 1.0) -> float:
    if muted or not is_finite(distance) or not is_finite(radius) or not is_finite(intensity) or distance < 0.0 or radius <= 0.0:
        return -80.0
    var linear: float = master * clampf(intensity, 0.0, 1.0) * clampf(1.0 - distance / radius, 0.0, 1.0)
    return maxf(-80.0, linear_to_db(linear)) if linear > 0.0001 else -80.0
