extends RefCounted
## Simple ordered progression without skipping or double rewards.
signal advanced(index: int)
var _steps: Array[String] = []
var index: int = 0

func configure(steps: Array[String]) -> bool:
    if steps.is_empty() or steps.size() > 64:
        return false
    var seen: Dictionary = {}
    for step in steps:
        if step.is_empty() or step.length() > 64 or seen.has(step):
            return false
        seen[step] = true
    _steps = steps.duplicate()
    index = 0
    return true

func complete(step: String) -> bool:
    if index >= _steps.size() or _steps[index] != step:
        return false
    index += 1
    advanced.emit(index)
    return true

func finished() -> bool:
    return not _steps.is_empty() and index == _steps.size()
