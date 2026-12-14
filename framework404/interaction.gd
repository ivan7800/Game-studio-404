extends RefCounted
## Door/lock state. The caller supplies real distance, visibility and inventory.
signal changed(opened: bool, locked: bool)
var opened: bool = false
var locked: bool = true
var key_id: String = "key"
var reach: float = 2.0

func use(distance: float, visible: bool, inventory: RefCounted = null) -> String:
    if not is_finite(distance) or distance < 0.0 or distance > reach or not visible:
        return "OUT_OF_REACH"
    if locked:
        if inventory == null or not inventory.has_method("count") or inventory.count(key_id) < 1:
            return "LOCKED"
        locked = false
    opened = not opened
    changed.emit(opened, locked)
    return "OPENED" if opened else "CLOSED"
