from OpenGL.GL import *
from OpenGL.GLUT import *
import state
import input
import utils.text as text
import render.resolution as resolution

# Slider layout (pixel coordinates, consistent bands)
SLIDER_STEP        = 0.05   # increment per click on +/- 
SLIDER_BAR_WIDTH_N = 1.0    # normalized width of the bar in [-0.5,0.5] range
SLIDER_BAR_HALF_W  = 0.5    # half-width in normalized coords
SLIDER_BAR_HALF_H  = 10     # half-height in pixels for click band

# Bar horizontal extents (pixels)
SLIDER_BAR_H_PX  = 20
SLIDER_BAR_X0_PX = 120     # left edge of bar
SLIDER_BAR_X1_PX = 480     # right edge of bar
SLIDER_BAR_H_PX  = 20      # bar height

# Button geometry (pixels)
BTN_W_PX     = 30
BTN_H_PX     = SLIDER_BAR_H_PX
BTN_MARGIN_PX= 12

# Derived button x positions (pixels)
BTN_LEFT_X0_PX  = SLIDER_BAR_X0_PX - BTN_MARGIN_PX - BTN_W_PX
BTN_LEFT_X1_PX  = SLIDER_BAR_X0_PX - BTN_MARGIN_PX
BTN_RIGHT_X0_PX = SLIDER_BAR_X1_PX + BTN_MARGIN_PX
BTN_RIGHT_X1_PX = SLIDER_BAR_X1_PX + BTN_MARGIN_PX + BTN_W_PX

# Vertical positions (pixels) per slider
Y_AMBIENT_LABEL = 280
Y_AMBIENT_BAR   = 305
Y_REAR_LABEL    = 340
Y_REAR_BAR      = 365
Y_SPOT_LABEL    = 400
Y_SPOT_BAR      = 425
Y_SUN_LABEL     = 460
Y_SUN_BAR       = 485

# ──────────────── Helpers ────────────────

def _restore_main_context():
    """Return focus to the main game window and rebind input."""
    try:
        if state.main_win:
            glutSetWindow(state.main_win)
            input.bind_input_handlers()
            glutPostRedisplay()
    except Exception:
        pass

def _window_alive(win_id):
    """Check if a GLUT window id refers to a currently valid window."""
    if not win_id:
        return False
    try:
        glutSetWindow(win_id)
        current = glutGetWindow()
        return current == win_id and current != 0
    except Exception:
        return False

def _ensure_flag_consistency(flag_attr, win_attr):
    """If flag is True but window is dead, reset both to allow reopening."""
    flag = getattr(state, flag_attr)
    win_id = getattr(state, win_attr)
    if flag and not _window_alive(win_id):
        setattr(state, flag_attr, False)
        setattr(state, win_attr, 0)

# Try to import FreeGLUT close callback
try:
    from OpenGL.GLUT import glutWMCloseFunc
except ImportError:
    glutWMCloseFunc = None

def _install_close_handler(win_id, flag_attr, id_attr):
    """Install OS-close handler if FreeGLUT supports it."""
    if glutWMCloseFunc:
        glutSetWindow(win_id)
        def _on_close():
            setattr(state, id_attr, 0)
            setattr(state, flag_attr, False)
            _restore_main_context()
        glutWMCloseFunc(_on_close)
        
def pixel_to_norm(y_pixel, window_height):
    """Convert GLUT pixel y to normalized GL coordinate."""
    return 1.0 - (2.0 * y_pixel / window_height)
    
def pixel_to_norm_x(x_px, W):
    return (x_px / float(W)) * 2.0 - 1.0

def pixel_to_norm_y(y_px, H):
    # Same orientation as your existing pixel_to_norm
    return pixel_to_norm(y_px, H)
    
def layout_for_width(W):
    # Centered bar with 120 px margins
    bar_x0 = 120
    bar_x1 = max(121, W - 120)
    left_btn = (bar_x0 - BTN_MARGIN_PX - BTN_W_PX, bar_x0 - BTN_MARGIN_PX)
    right_btn = (bar_x1 + BTN_MARGIN_PX, bar_x1 + BTN_MARGIN_PX + BTN_W_PX)
    return bar_x0, bar_x1, left_btn, right_btn

# ──────────────── Help Menu ────────────────

def show_help():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    setup_ortho()
    glColor3f(1.0, 0.0, 0.0)
    text.draw_text_bitmap("Help Guide", -0.2, 0.85)
    glColor3f(0.0, 0.0, 1.0)
    text.draw_text_bitmap("describe your control strategy.", -0.6, 0.7)
    glutSwapBuffers()

def toggle_help_window():
    _ensure_flag_consistency('help_window', 'help_win')

    if not state.help_window:
        state.help_window = True
        glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
        glutInitWindowSize(500, 300)
        glutInitWindowPosition(600, 0)
        state.help_win = glutCreateWindow(b'Help Guide')
        glutDisplayFunc(show_help)
        glutKeyboardFunc(input.keyboard_down)
        _install_close_handler(state.help_win, 'help_window', 'help_win')
        return

    try:
        if _window_alive(state.help_win):
            glutSetWindow(state.help_win)
            glutDestroyWindow(state.help_win)
    except Exception:
        pass
    state.help_win = 0
    state.help_window = False
    _restore_main_context()

# ──────────────── Lighting Menu ────────────────

def show_lighting_menu():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    W, H = setup_ortho_pixels()

    # Title and mode text (pixels)
    glColor3f(1.0, 1.0, 0.0); text.draw_text_bitmap("Lighting Mode Menu", 60, H - 40)
    glColor3f(0.0, 1.0, 1.0); text.draw_text_bitmap("Click to select:",    40, H - 70)

    glColor3f(1.0, 0.0, 0.0)
    text.draw_text_bitmap("0 - Ambient Only",       40, H - 95)
    text.draw_text_bitmap("1 - Point Light",        40, H - 125)
    text.draw_text_bitmap("2 - Directional Light",  40, H - 155)
    text.draw_text_bitmap("3 - Spotlight",          40, H - 185)
    text.draw_text_bitmap("4 - Mixed Mode",         40, H - 215)
    text.draw_text_bitmap("5 - Depth Buffer",       40, H - 245)

    # Layout driven by current width
    bar_x0, bar_x1, left_btn, right_btn = compute_bar_and_buttons(W)

    def draw_one(label, value, y_label_px, y_bar_px):
        # Label line
        glColor3f(0.0, 1.0, 1.0)
        text.draw_text_bitmap(f"{label}: {value:.2f}", 40, H - y_label_px)

        # Bar background
        y0 = H - (y_bar_px + SLIDER_BAR_H_PX // 2)
        y1 = H - (y_bar_px - SLIDER_BAR_H_PX // 2)
        glColor3f(0.3, 0.3, 0.3)
        glBegin(GL_QUADS)
        glVertex2f(bar_x0, y0); glVertex2f(bar_x1, y0)
        glVertex2f(bar_x1, y1); glVertex2f(bar_x0, y1)
        glEnd()

        # Filled portion
        fill_x = bar_x0 + value * (bar_x1 - bar_x0)
        glColor3f(1.0, 0.0, 0.0)
        glBegin(GL_QUADS)
        glVertex2f(bar_x0, y0); glVertex2f(fill_x, y0)
        glVertex2f(fill_x, y1); glVertex2f(bar_x0, y1)
        glEnd()

        # Button highlights (exact clickable rectangles)
        draw_button_highlight_px(left_btn[0], left_btn[1], y_bar_px, W, H, fill_color=(0.2,0.6,1.0,0.25))
        draw_button_highlight_px(right_btn[0], right_btn[1], y_bar_px, W, H, fill_color=(1.0,0.6,0.2,0.25))

        # Button labels centered
        cx_left  = (left_btn[0] + left_btn[1]) // 2
        cx_right = (right_btn[0] + right_btn[1]) // 2
        glColor3f(1.0, 1.0, 1.0)
        text.draw_text_bitmap("-", cx_left  - 6, H - (y_bar_px + 6))
        text.draw_text_bitmap("+", cx_right - 6, H - (y_bar_px + 6))

    draw_one("Ambient",   state.ambient_strength,    Y_AMBIENT_LABEL, Y_AMBIENT_BAR)
    draw_one("Rearlight",      state.rear_light_strength, Y_REAR_LABEL,    Y_REAR_BAR)
    draw_one("Headlight", state.spotlight_strength,  Y_SPOT_LABEL,    Y_SPOT_BAR)
    draw_one("Sunlight",  state.sunlight_strength,   Y_SUN_LABEL,     Y_SUN_BAR)

    restore_ortho_pixels()
    
    # Debug toggles
    glColor3f(0.0, 1.0, 1.0)  # light blue label
    text.draw_text_bitmap("Draw Bounding Box:", -0.75, pixel_to_norm((270+800)/2, H))
    if state.debug_draw_bounds:
        glColor3f(0.0, 1.0, 0.0)  # green ON
        text.draw_text_bitmap("On", 0.55, pixel_to_norm((270+800)/2, H))
    else:
        glColor3f(1.0, 0.0, 0.0)  # red OFF
        text.draw_text_bitmap("Off", 0.55, pixel_to_norm((270+800)/2, H))

    glColor3f(0.0, 1.0, 1.0)  # light blue label
    text.draw_text_bitmap("Draw Light Wireframe:", -0.75, pixel_to_norm((310+840)/2, H))
    if state.debug_draw_wireframes:
        glColor3f(0.0, 1.0, 0.0)
        text.draw_text_bitmap("On", 0.55, pixel_to_norm((310+840)/2, H))
    else:
        glColor3f(1.0, 0.0, 0.0)
        text.draw_text_bitmap("Off", 0.55, pixel_to_norm((310+840)/2, H))
    
    glutSwapBuffers()
    
def compute_bar_and_buttons(W):
    # Bar spans from left/right margins that scale with window width
    left_margin  = max(60, int(W * 0.10))
    right_margin = max(60, int(W * 0.10))
    bar_x0 = left_margin
    bar_x1 = W - right_margin

    # Button rectangles (pixel x0..x1)
    left_btn  = (bar_x0 - BTN_MARGIN_PX - BTN_W_PX, bar_x0 - BTN_MARGIN_PX)
    right_btn = (bar_x1 + BTN_MARGIN_PX, bar_x1 + BTN_MARGIN_PX + BTN_W_PX)
    return bar_x0, bar_x1, left_btn, right_btn

def draw_slider_label(label, value, y_px, H):
    glColor3f(0.0, 1.0, 1.0)
    text.draw_text_bitmap(f"{label}: {value:.2f}", -0.9, pixel_to_norm_y(y_px, H))

def draw_slider_bar(value, y_px, W, H):
    # Bar background (pixel → normalized)
    y0_n = pixel_to_norm_y(y_px - SLIDER_BAR_H_PX // 2, H)
    y1_n = pixel_to_norm_y(y_px + SLIDER_BAR_H_PX // 2, H)
    x0_n = pixel_to_norm_x(SLIDER_BAR_X0_PX, W)
    x1_n = pixel_to_norm_x(SLIDER_BAR_X1_PX, W)

    glColor3f(0.3, 0.3, 0.3)
    glBegin(GL_QUADS)
    glVertex2f(x0_n, y0_n)
    glVertex2f(x1_n, y0_n)
    glVertex2f(x1_n, y1_n)
    glVertex2f(x0_n, y1_n)
    glEnd()

    # Filled portion by value
    fill_px = SLIDER_BAR_X0_PX + value * (SLIDER_BAR_X1_PX - SLIDER_BAR_X0_PX)
    fill_n  = pixel_to_norm_x(fill_px, W)

    glColor3f(1.0, 0.0, 0.0)
    glBegin(GL_QUADS)
    glVertex2f(x0_n, y0_n)
    glVertex2f(fill_n, y0_n)
    glVertex2f(fill_n, y1_n)
    glVertex2f(x0_n, y1_n)
    glEnd()

    # Draw '-' and '+'
    draw_button_px(BTN_LEFT_X0_PX, BTN_LEFT_X1_PX, y_px, H, label='-')
    draw_button_px(BTN_RIGHT_X0_PX, BTN_RIGHT_X1_PX, y_px, H, label='+')

def draw_button_px(x0_px, x1_px, y_center_px, H, label):
    y0_n = pixel_to_norm_y(y_center_px - BTN_H_PX // 2, H)
    y1_n = pixel_to_norm_y(y_center_px + BTN_H_PX // 2, H)
    x0_n = pixel_to_norm_x(x0_px, state.window_width)
    x1_n = pixel_to_norm_x(x1_px, state.window_width)

    glColor3f(0.2, 0.2, 0.2)
    glBegin(GL_QUADS)
    glVertex2f(x0_n, y0_n)
    glVertex2f(x1_n, y0_n)
    glVertex2f(x1_n, y1_n)
    glVertex2f(x0_n, y1_n)
    glEnd()

    # Center the text inside the button
    cx_n = pixel_to_norm_x((x0_px + x1_px) * 0.5, state.window_width)
    glColor3f(1.0, 1.0, 1.0)
    text.draw_text_bitmap(label, cx_n - 0.015, pixel_to_norm_y(y_center_px - 5, H))
    
def draw_button_highlight_px(x0_px, x1_px, y_center_px, W, H, fill_color=(0.9,0.2,0.2,0.25), border_color=(1.0,0.0,0.0)):
    y0_n = pixel_to_norm_y(y_center_px - BTN_H_PX//2, H)
    y1_n = pixel_to_norm_y(y_center_px + BTN_H_PX//2, H)
    x0_n = pixel_to_norm_x(x0_px, W)
    x1_n = pixel_to_norm_x(x1_px, W)

    # Translucent fill
    glEnable(GL_BLEND)
    glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
    glColor4f(*fill_color)
    glBegin(GL_QUADS)
    glVertex2f(x0_n, y0_n); glVertex2f(x1_n, y0_n)
    glVertex2f(x1_n, y1_n); glVertex2f(x0_n, y1_n)
    glEnd()
    glDisable(GL_BLEND)

    # Border
    glColor3f(*border_color)
    glLineWidth(2.0)
    glBegin(GL_LINE_LOOP)
    glVertex2f(x0_n, y0_n); glVertex2f(x1_n, y0_n)
    glVertex2f(x1_n, y1_n); glVertex2f(x0_n, y1_n)
    glEnd()
    glLineWidth(1.0)

def lighting_mouse_click(button, state_val, x, y):
    if state_val != GLUT_DOWN:
        return

    W = glutGet(GLUT_WINDOW_WIDTH)
    H = glutGet(GLUT_WINDOW_HEIGHT)

    # Convert GLUT's top-left origin y to bottom-left origin to match drawing
    y_bl = H - y

    # Mode selection bands (pixels, top-left text used; adapt if needed)
    mode_selected = None
    if H - 105 <= y_bl < H - 75:   mode_selected = 0
    elif H - 135 <= y_bl < H - 105: mode_selected = 1
    elif H - 165 <= y_bl < H - 135: mode_selected = 2
    elif H - 195 <= y_bl < H - 165: mode_selected = 3
    elif H - 225 <= y_bl < H - 195: mode_selected = 4
    elif H - 255 <= y_bl < H - 225: mode_selected = 5
    elif H - 545 <= y_bl < H - 515:
        state.debug_draw_bounds = not state.debug_draw_bounds
        glutPostRedisplay()
    elif H - 575 <= y_bl < H - 545:
        state.debug_draw_wireframes = not state.debug_draw_wireframes
        glutPostRedisplay()

    if mode_selected is not None:
        state.lighting_mode = mode_selected
        print(f"Lighting mode set to {state.lighting_mode}")
        try:
            if _window_alive(state.lighting_win):
                glutSetWindow(state.lighting_win)
                glutDestroyWindow(state.lighting_win)
        except Exception:
            pass
        state.lighting_win = 0
        state.lighting_window = False
        _restore_main_context()
        return

    # Slider button rectangles recomputed from current width
    bar_x0, bar_x1, left_btn, right_btn = compute_bar_and_buttons(W)

    def in_button(x0, x1, y_center_px):
        half = SLIDER_BAR_H_PX // 2
        return (x0 <= x <= x1) and (y_center_px - half <= y <= y_center_px + half)

    updated = False

    # Ambient
    if in_button(left_btn[0], left_btn[1], Y_AMBIENT_BAR):
        state.ambient_strength = max(0.0, state.ambient_strength - SLIDER_STEP); updated = True
    elif in_button(right_btn[0], right_btn[1], Y_AMBIENT_BAR):
        state.ambient_strength = min(1.0, state.ambient_strength + SLIDER_STEP); updated = True

    # Rear
    elif in_button(left_btn[0], left_btn[1], Y_REAR_BAR):
        state.rear_light_strength = max(0.0, state.rear_light_strength - SLIDER_STEP); updated = True
    elif in_button(right_btn[0], right_btn[1], Y_REAR_BAR):
        state.rear_light_strength = min(1.0, state.rear_light_strength + SLIDER_STEP); updated = True

    # Spotlight
    elif in_button(left_btn[0], left_btn[1], Y_SPOT_BAR):
        state.spotlight_strength = max(0.0, state.spotlight_strength - SLIDER_STEP); updated = True
    elif in_button(right_btn[0], right_btn[1], Y_SPOT_BAR):
        state.spotlight_strength = min(1.0, state.spotlight_strength + SLIDER_STEP); updated = True

    # Sunlight
    elif in_button(left_btn[0], left_btn[1], Y_SUN_BAR):
        state.sunlight_strength = max(0.0, state.sunlight_strength - SLIDER_STEP); updated = True
    elif in_button(right_btn[0], right_btn[1], Y_SUN_BAR):
        state.sunlight_strength = min(1.0, state.sunlight_strength + SLIDER_STEP); updated = True

    if updated:
        glutPostRedisplay()

def toggle_lighting_window():
    _ensure_flag_consistency('lighting_window', 'lighting_win')

    if not state.lighting_window:
        state.lighting_window = True
        glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
        glutInitWindowSize(300, 600)
        glutInitWindowPosition(650, 100)
        state.lighting_win = glutCreateWindow(b'Lighting Menu')
        glutDisplayFunc(show_lighting_menu)
        glutMouseFunc(lighting_mouse_click)
        glutKeyboardFunc(input.keyboard_down)
        _install_close_handler(state.lighting_win, 'lighting_window', 'lighting_win')
        return

    try:
        if _window_alive(state.lighting_win):
            glutSetWindow(state.lighting_win)
            glutDestroyWindow(state.lighting_win)
    except Exception:
        pass
    state.lighting_win = 0
    state.lighting_window = False
    _restore_main_context()

# ──────────────── Resolution Menu ────────────────

def show_resolution_menu():
    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
    setup_ortho()

    def pixel_to_norm(y_pixel, window_height):
        return 1.0 - (2.0 * y_pixel / window_height)

    H = glutGet(GLUT_WINDOW_HEIGHT)

    glColor3f(1.0, 1.0, 0.0)
    text.draw_text_bitmap("Resolution Settings", -0.35, pixel_to_norm(30, H))

    # Text items
    glColor3f(0.0, 1.0, 1.0)
    text.draw_text_bitmap("Aspect Ratio Presets:", -0.6, pixel_to_norm(90, H))

    glColor3f(1.0, 0.0, 0.0)
    text.draw_text_bitmap("1 - 16:9", -0.6, pixel_to_norm((105+140)/2, H))
    text.draw_text_bitmap("2 - 4:3", -0.6, pixel_to_norm((140+175)/2, H))
    text.draw_text_bitmap("3 - 1:1", -0.6, pixel_to_norm((175+210)/2, H))

    glColor3f(0.0, 1.0, 1.0)
    text.draw_text_bitmap("Display Mode:", -0.6, pixel_to_norm(230, H))

    glColor3f(1.0, 0.5, 0.0)
    text.draw_text_bitmap("4 - Windowed", -0.6, pixel_to_norm((255+290)/2, H))
    text.draw_text_bitmap("5 - Windowed Fullscreen", -0.6, pixel_to_norm((290+325)/2, H))
    text.draw_text_bitmap("6 - Fullscreen", -0.6, pixel_to_norm((325+360)/2, H))

    glutSwapBuffers()


def resolution_mouse_click(button, state_val, x, y):
    if state_val == GLUT_DOWN:
        if 105 < y <= 140:
            state.current_resolution = "16:9"
        elif 140 < y <= 175:
            state.current_resolution = "4:3"
        elif 175 < y <= 210:
            state.current_resolution = "1:1"
        elif 255 < y <= 290:
            state.current_display_mode = "Windowed"
        elif 290 < y <= 325:
            state.current_display_mode = "Windowed Fullscreen"
        elif 325 < y <= 360:
            state.current_display_mode = "Fullscreen"

        print(f"Resolution set to {state.current_resolution}, Mode: {state.current_display_mode}")
        resolution.apply_resolution_settings()
        try:
            if _window_alive(state.resolution_win):
                glutSetWindow(state.resolution_win)
                glutDestroyWindow(state.resolution_win)
        except Exception:
            pass
        state.resolution_win = 0
        state.resolution_window = False
        _restore_main_context()

def toggle_resolution_window():
    _ensure_flag_consistency('resolution_window', 'resolution_win')

    if not state.resolution_window:
        state.resolution_window = True
        glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
        glutInitWindowSize(400, 400)
        glutInitWindowPosition(700, 150)
        state.resolution_win = glutCreateWindow(b'Resolution Menu')
        glutDisplayFunc(show_resolution_menu)
        glutMouseFunc(resolution_mouse_click)
        glutKeyboardFunc(input.keyboard_down)
        _install_close_handler(state.resolution_win, 'resolution_window', 'resolution_win')
        return

    try:
        if _window_alive(state.resolution_win):
            glutSetWindow(state.resolution_win)
            glutDestroyWindow(state.resolution_win)
    except Exception:
        pass
    state.resolution_win = 0
    state.resolution_window = False
    _restore_main_context()

# ──────────────── Shared ────────────────

def setup_ortho():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    glOrtho(-1.0, 1.0, -1.0, 1.0, -1.0, 1.0)
    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    
def setup_ortho_pixels():
    W = glutGet(GLUT_WINDOW_WIDTH)
    H = glutGet(GLUT_WINDOW_HEIGHT)
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, W, 0, H, -1, 1)  # pixel-space: origin at bottom-left, x:[0,W], y:[0,H]
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()
    return W, H

def restore_ortho_pixels():
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()
