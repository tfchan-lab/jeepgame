import state

def update_movement():
    if not state.can_start:
        return

    if state.key_state.get(b'w'):
        state.jeep_obj.posZ += 0.1
    if state.key_state.get(b's'):
        state.jeep_obj.posZ -= 0.1
    if state.key_state.get(b'a'):
        state.jeep_obj.posX -= 0.1
    if state.key_state.get(b'd'):
        state.jeep_obj.posX += 0.1