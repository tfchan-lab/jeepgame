from OpenGL.GLUT import *
import math
import state
import camera
import render.menus as menus  # use the toggle_* functions

# ──────────────── Keyboard Handlers ────────────────

def keyboard_down(key, x, y):
    if key in state.key_state:
        state.key_state[key] = True
        return

    if key == b"c":
        state.centered = not state.centered
        return

    if key == b"h":
        menus.toggle_help_window()
        return

    if key == b"m":
        menus.toggle_lighting_window()
        return

    if key == b"r":
        menus.toggle_resolution_window()
        return

def keyboard_up(key, x, y):
    if key in state.key_state:
        state.key_state[key] = False

def special_keys(key, x, y):
    """Handle arrow/function keys if needed."""
    pass

# ──────────────── Mouse Handlers ────────────────

def mouse_handle(button, action, x, y):
    """Handle mouse button events (middle drag, scroll zoom)."""
    if button == GLUT_MIDDLE_BUTTON and action == GLUT_DOWN:
        state.mid_down = True
    elif button == GLUT_MIDDLE_BUTTON and action == GLUT_UP:
        state.mid_down = False

    elif button == 3:  # Scroll up
        state.radius = max(2.0, state.radius - 0.5)
        state.eye_x = state.radius * math.sin(state.angle)
        state.eye_z = state.radius * math.cos(state.angle)
        camera.set_view()

    elif button == 4:  # Scroll down
        state.radius = min(50.0, state.radius + 0.5)
        state.eye_x = state.radius * math.sin(state.angle)
        state.eye_z = state.radius * math.cos(state.angle)
        camera.set_view()

def motion_handle(x, y):
    """Handle mouse motion when dragging."""
    if state.mid_down:
        # Seed the starting position if this is the first motion after press.
        # This prevents a large first delta on new drags.
        if state.now_x == 0.0 and state.now_y == 0.0:
            state.now_x, state.now_y = x, y
            return

        dx = x - state.now_x
        dy = y - state.now_y
        state.now_x, state.now_y = x, y

        # Accumulate pixel deltas for idle() to consume time-independently.
        # Keep original direction convention: moving right -> angle decreases.
        state.mouse_dx += dx
        state.mouse_dy += dy

    # Defer camera updates to idle(); keeps logic consistent and avoids FPS tie-in.

# ──────────────── Bind All Handlers ────────────────

def bind_input_handlers():
    """Bind input handlers to the current window."""
    glutKeyboardFunc(keyboard_down)
    glutKeyboardUpFunc(keyboard_up)
    glutMouseFunc(mouse_handle)
    glutMotionFunc(motion_handle)
    glutSpecialFunc(special_keys)