extends RefCounted
## Deterministic atmosphere parameter controller. Rendering is a separate adapter.
const PRESETS = {
    "clear": Vector3(0.0, 0.0, 1.0),
    "mist": Vector3(0.65, 0.0, 0.65),
    "storm": Vector3(0.85, 1.0, 0.3)
}
var current: Vector3 = Vector3(0.0, 0.0, 1.0)
var target: Vector3 = current
var transition_speed: float = 0.5

func select(preset: String) -> bool:
    if not PRESETS.has(preset):
        return false
    target = PRESETS[preset]
    return true

func tick(delta: float) -> void:
    if not is_finite(delta) or delta <= 0.0:
        return
    current = current.move_toward(target, minf(delta, 10.0) * transition_speed)

func snapshot() -> Dictionary:
    return {"fog": current.x, "rain": current.y, "light": current.z}
