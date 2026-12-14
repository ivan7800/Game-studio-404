extends RefCounted
## Branching dialogue graph. No script evaluation or implicit gameplay effects.
signal line_changed(id: String)
signal finished
var _nodes: Dictionary = {}
var current: String = ""

func configure(graph: Dictionary, start: String) -> bool:
    if graph.is_empty() or graph.size() > 128 or not graph.has(start):
        return false
    for id in graph:
        if not id is String or id.is_empty() or id.length() > 64:
            return false
        var node: Variant = graph[id]
        if not node is Dictionary or not node.get("text") is String or not node.get("choices") is Array:
            return false
        if node.text.is_empty() or node.text.length() > 4096 or node.choices.size() > 8:
            return false
        for choice in node.choices:
            if not choice is Dictionary or not choice.get("text") is String or not choice.get("next") is String:
                return false
            if choice.text.is_empty() or choice.text.length() > 512 or not graph.has(choice.next):
                return false
    _nodes = graph.duplicate(true)
    current = start
    line_changed.emit(current)
    return true

func line() -> Dictionary:
    if current.is_empty():
        return {}
    return _nodes[current].duplicate(true)

func choose(index: int) -> bool:
    if current.is_empty():
        return false
    var choices: Array = _nodes[current].choices
    if index < 0 or index >= choices.size():
        return false
    current = choices[index].next
    line_changed.emit(current)
    return true

func close() -> bool:
    if current.is_empty() or not _nodes[current].choices.is_empty():
        return false
    current = ""
    finished.emit()
    return true
