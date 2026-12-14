extends RefCounted
## Presentation snapshot for a HUD; no dependency on a specific scene.
func snapshot(health: int, maximum: int, sanity: float, objective: String) -> Dictionary:
    var ratio: float = clampf(float(health) / float(maxi(1, maximum)), 0.0, 1.0)
    var safe_sanity: float = clampf(sanity, 0.0, 100.0) if is_finite(sanity) else 100.0
    return {"health_ratio": ratio, "sanity_ratio": safe_sanity / 100.0,
            "objective": objective.left(256), "critical": ratio <= 0.25}
