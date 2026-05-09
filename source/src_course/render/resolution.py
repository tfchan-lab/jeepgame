from OpenGL.GLUT import *
import state
import config

def apply_resolution_settings():
    width, height = config.RESOLUTION_PRESETS[state.current_resolution]
    # Optional: keep a copy of previous size
    state.window_width = width
    state.window_height = height

    # Switch to main window and apply mode/size
    glutSetWindow(state.main_win)

    # Temporarily suppress reshape hooks if you use them elsewhere
    state.suppress_reshape = True

    if state.current_display_mode == "Windowed":
        glutReshapeWindow(width, height)
        glutPositionWindow(100, 100)
    elif state.current_display_mode == "Windowed Fullscreen":
        glutFullScreen()
        glutReshapeWindow(width, height)
    elif state.current_display_mode == "Fullscreen":
        glutFullScreen()

    state.suppress_reshape = False
    glutPostRedisplay()