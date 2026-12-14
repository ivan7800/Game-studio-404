extends RefCounted
## State policy only: movement, navigation and perception are supplied by the game.
enum State { PATROL, CHASE, ATTACK, SEARCH }
var state: State = State.PATROL
var lost_time: float = 0.0

func update(distance: float, visible: bool, delta: float) -> State:
    if not is_finite(distance) or distance < 0.0 or not is_finite(delta) or delta < 0.0:
        return state
    if visible and distance <= 12.0:
        lost_time = 0.0
        state = State.ATTACK if distance <= 2.0 else State.CHASE
    elif state != State.PATROL:
        lost_time = minf(3.0, lost_time + delta)
        state = State.PATROL if lost_time >= 3.0 else State.SEARCH
    return state
