extends RefCounted
## Two alternating JSON slots. A partial write leaves the previous slot intact.
## Local trusted storage only; not a signature, encryption or cloud synchronization.
const MAX_BYTES: int = 65536
const MAX_GENERATION: int = 1000000000

func _valid(state: Dictionary) -> bool:
    if state.size() != 4:
        return false
    for key in ["health", "sanity", "quest", "inventory"]:
        if not state.has(key):
            return false
    for key in ["health", "sanity", "quest"]:
        var number: Variant = state[key]
        if typeof(number) != TYPE_INT and typeof(number) != TYPE_FLOAT:
            return false
        if not is_finite(float(number)) or float(number) != floor(float(number)):
            return false
        if number < 0 or number > (64 if key == "quest" else 100):
            return false
    if not state.inventory is Dictionary or state.inventory.size() > 16:
        return false
    for key in state.inventory:
        if not key is String or key.is_empty() or key.length() > 48:
            return false
        for ch in key:
            if not ch in "abcdefghijklmnopqrstuvwxyz0123456789_-":
                return false
        var amount: Variant = state.inventory[key]
        if typeof(amount) != TYPE_INT and typeof(amount) != TYPE_FLOAT:
            return false
        if not is_finite(float(amount)) or amount < 1 or amount > 99 or float(amount) != floor(float(amount)):
            return false
    return true

func _read(path: String) -> Dictionary:
    if not FileAccess.file_exists(path):
        return {}
    var file := FileAccess.open(path, FileAccess.READ)
    if file == null or file.get_length() > MAX_BYTES:
        return {}
    var raw: String = file.get_as_text()
    file.close()
    var parser := JSON.new()
    if parser.parse(raw) != OK:
        return {}
    var data: Variant = parser.data
    if not data is Dictionary or data.get("schema") != 1 or not data.get("payload") is String:
        return {}
    var payload: String = data.payload
    if data.get("sha256") != payload.sha256_text():
        return {}
    if parser.parse(payload) != OK:
        return {}
    var body: Variant = parser.data
    if not body is Dictionary or not body.get("state") is Dictionary:
        return {}
    var generation: Variant = body.get("generation")
    if typeof(generation) != TYPE_INT and typeof(generation) != TYPE_FLOAT:
        return {}
    if not is_finite(float(generation)) or generation != floor(generation) or generation < 1 or generation > MAX_GENERATION:
        return {}
    if not _valid(body.state):
        return {}
    return {"generation": int(generation), "state": body.state}

func load_latest(prefix: String) -> Dictionary:
    if not prefix.begins_with("user://") or prefix.contains(".."):
        return {}
    var a: Dictionary = _read(prefix + ".a.json")
    var b: Dictionary = _read(prefix + ".b.json")
    return a if int(a.get("generation", 0)) >= int(b.get("generation", 0)) else b

func store(prefix: String, state: Dictionary) -> bool:
    if not prefix.begins_with("user://") or prefix.contains("..") or not _valid(state):
        return false
    var generation: int = int(load_latest(prefix).get("generation", 0)) + 1
    if generation > MAX_GENERATION:
        return false
    var payload: String = JSON.stringify({"generation": generation, "state": state})
    var raw: String = JSON.stringify({"schema": 1, "payload": payload, "sha256": payload.sha256_text()})
    if raw.to_utf8_buffer().size() > MAX_BYTES:
        return false
    var path: String = prefix + (".a.json" if generation % 2 == 1 else ".b.json")
    var file := FileAccess.open(path, FileAccess.WRITE)
    if file == null:
        return false
    file.store_string(raw)
    file.flush()
    var ok: bool = file.get_error() == OK
    file.close()
    return ok and int(_read(path).get("generation", 0)) == generation
