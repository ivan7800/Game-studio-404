extends RefCounted
## Bounded stack inventory; no silent partial transfer.
signal changed
const MAX_ITEMS: int = 16
const MAX_STACK: int = 99
var _items: Dictionary = {}

func valid_id(item: String) -> bool:
    if item.is_empty() or item.length() > 48:
        return false
    for ch in item:
        if not ch in "abcdefghijklmnopqrstuvwxyz0123456789_-":
            return false
    return true

func count(item: String) -> int:
    return int(_items.get(item, 0))

func add(item: String, amount: int = 1) -> bool:
    if not valid_id(item) or amount <= 0 or amount > MAX_STACK - count(item):
        return false
    if not _items.has(item) and _items.size() >= MAX_ITEMS:
        return false
    _items[item] = count(item) + amount
    changed.emit()
    return true

func remove(item: String, amount: int = 1) -> bool:
    if amount <= 0 or count(item) < amount:
        return false
    var remaining: int = count(item) - amount
    if remaining == 0:
        _items.erase(item)
    else:
        _items[item] = remaining
    changed.emit()
    return true

func snapshot() -> Dictionary:
    return _items.duplicate(true)
