extends RefCounted
## Presentation parameters derived from sanity. Does not flash the screen.
func sample(sanity: float, reduced_effects: bool = false) -> Dictionary:
    if not is_finite(sanity):
        sanity = 100.0
    var intensity: float = 1.0 - clampf(sanity, 0.0, 100.0) / 100.0
    return {
        "vignette": intensity * (0.25 if reduced_effects else 0.75),
        "desaturation": intensity * 0.6,
        "ambience_gain_db": -24.0 + intensity * 12.0,
        "camera_shake": 0.0
    }
