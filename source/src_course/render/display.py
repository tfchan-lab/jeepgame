from OpenGL.GL import *
from OpenGL.GLUT import *
import state
import utils.text as text
import render.lighting as lighting
import skydome

def format_time(ms_total):
    minutes = ms_total // 60000
    seconds = (ms_total % 60000) // 1000
    millis  = ms_total % 1000
    return f"Time: {minutes:02}:{seconds:02}:{millis:03}"

def _safe_draw(callable_draw):
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_TEXTURE_BIT | GL_LIGHTING_BIT)
    try:
        callable_draw()
    except Exception:
        pass
    glPopAttrib()
    glPopMatrix()

def render_scene():
    if state.lighting_mode == 5:
        lighting.populate_depth_from_scene()
        lighting.render_depth_buffer()
        return

    glMatrixMode(GL_MODELVIEW)
    glColor3f(1.0, 1.0, 1.0)
    
    # Static objects
    for obj in getattr(state, "object_array", []):
        _safe_draw(obj.draw if hasattr(obj, "draw") else lambda: None)
    
    glBindTexture(GL_TEXTURE_2D, state.empty_texture_id)
    
    # Course
    if getattr(state, "course_obj", None):
        _safe_draw(state.course_obj.draw)
    #if getattr(state, "course_clean_obj", None):
        #_safe_draw(state.course_clean_obj.draw)
    
    # Jeep body + wheels + headlights mesh
    if getattr(state, "jeep_obj", None):
        _safe_draw(state.jeep_obj.draw)
        _safe_draw(state.jeep_obj.drawW1)
        _safe_draw(state.jeep_obj.drawW2)
        _safe_draw(state.jeep_obj.drawLight)

        # Debug: draw jeep bounding box
        if getattr(state, "debug_draw_bounds", False) and hasattr(state.jeep_obj, "draw_bounds"):
            _safe_draw(state.jeep_obj.draw_bounds)

    # Cones, stars, etc.
    for item_list in [getattr(state, "all_cones", []), getattr(state, "all_stars", [])]:
        for it in item_list:
            _safe_draw(it.draw if hasattr(it, "draw") else lambda: None)

            # Debug: draw cone bounding box
            if getattr(state, "debug_draw_bounds", False) and hasattr(it, "draw_bounds"):
                _safe_draw(it.draw_bounds)
    
    # Ambient toggle
    s = state.ambient_strength * 2
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, [0.2*s, 0.2*s, 0.2*s, 1.0])
    
    # Gate rear point lights by mode
    if state.lighting_mode == 1 or state.lighting_mode == 4:
        rear_s = state.rear_light_strength * 2
        lighting.render_rear_lights(rear_s)
    else:
        lighting.disable_rear_lights()
    
    # Gate directional lights by mode
    if state.lighting_mode == 2 or state.lighting_mode == 4:
        if state.lighting_mode == 4:
            sun_s = state.sunlight_strength
        else:
            sun_s = state.sunlight_strength * 2
        lighting.render_directional_sunlight(sun_s)
    else:
        lighting.disable_directional_sunlight()

    # Gate spotlights by mode
    if state.lighting_mode == 3 or state.lighting_mode == 4:
        spot_s = state.spotlight_strength * 2
        lighting.render_spotlights(spot_s)
    else:
        lighting.disable_spotlights()

def render_hud():
    glMatrixMode(GL_PROJECTION)
    glPushMatrix()
    glLoadIdentity()
    glOrtho(0, max(1, state.window_width), 0, max(1, state.window_height), -1, 1)

    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glLoadIdentity()

    # Save state and disable depth/lighting/texture
    glPushAttrib(GL_ENABLE_BIT | GL_COLOR_BUFFER_BIT | GL_TEXTURE_BIT | GL_LIGHTING_BIT | GL_DEPTH_BUFFER_BIT)
    glDisable(GL_DEPTH_TEST)
    glDisable(GL_LIGHTING)
    glDisable(GL_TEXTURE_2D)

    # --- Option B: disable color material during HUD ---
    glPushAttrib(GL_LIGHTING_BIT | GL_CURRENT_BIT)
    glDisable(GL_COLOR_MATERIAL)

    # Timer text (white)
    elapsed = glutGet(GLUT_ELAPSED_TIME)
    time_str = format_time(elapsed)
    x_time = max(1, state.window_width) - 200
    y_time = max(1, state.window_height) - 30
    glColor3f(1.0, 1.0, 1.0)
    text.draw_text_bitmap(time_str, x_time, y_time)

    # FPS counter text (green)
    fps = 0.0
    if state.tick_time > 0:
        fps = 1000.0 / state.tick_time
    fps_str = f"FPS: {fps:5.1f}"
    x_fps = max(1, state.window_width) - 200
    y_fps = 10
    glColor3f(0.0, 1.0, 0.0)
    text.draw_text_bitmap(fps_str, x_fps, y_fps)

    # Restore color material state
    glPopAttrib()

    glPopAttrib()
    glMatrixMode(GL_MODELVIEW)
    glPopMatrix()
    glMatrixMode(GL_PROJECTION)
    glPopMatrix()

def display():
    try:
        if not state.main_win or glutGetWindow() == 0:
            return
    except Exception:
        return

    glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)

    # Enable Phong program for the 3D scene
    if state.phong_program:
        glUseProgram(state.phong_program)

    # 3D scene first (unchanged)
    render_scene()

    # Disable program after 3D scene
    if state.phong_program:
        glUseProgram(0)

    # HUD last (unchanged fixed-function orthographic)
    render_hud()

    glutSwapBuffers()