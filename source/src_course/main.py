from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import math
import config
import state
import camera
import input
import render.display as display
import render.textures as textures
import render.lighting as lighting
import logic.init as init
import render.menus as menus
import terrain
import skydome
import objects.course as course
import shaders
import ctypes

# Global terrain instance
game_skydome = None
game_terrain = None

def idle():
    try:
        menus.heal_menu_flags()
    except Exception:
        pass

    try:
        cur = glutGetWindow()
    except Exception:
        return
    if state.main_win and cur != state.main_win:
        try:
            glutSetWindow(state.main_win)
        except Exception:
            return
    if not state.main_win or glutGetWindow() == 0:
        return

    # Timing
    cur_time = glutGet(GLUT_ELAPSED_TIME)
    state.tick_time = cur_time - state.prev_time
    state.prev_time = cur_time
    state.delta_seconds = state.tick_time / 1000.0
    state.score = cur_time / 1000.0
    
    # Initialize user orbit offset lazily (preserve your current angle feel)
    if not hasattr(state, "angle_offset"):
        state.angle_offset = state.angle  # treat existing angle as baseline offset

    # Consume mouse drag deltas with time normalization and original direction
    if state.mid_down:
        # Match original behavior: right drag decreases angle, left increases.
        base_scale = 0.0025  # radians per pixel baseline
        state.angle_offset += (-state.mouse_dx) * base_scale * state.MOUSE_SENSITIVITY * state.delta_seconds * 60.0

        # Reset accumulators after applying
        state.mouse_dx = 0.0
        state.mouse_dy = 0.0
    else:
        # When the drag ends, clear the last cursor position so next drag seeds cleanly
        state.now_x = 0.0
        state.now_y = 0.0

    # Movement
    move_speed = 0.05 * state.tick_time / 16.0
    rot_speed  = 0.2 * state.tick_time / 16.0

    if state.key_state.get(b"w"):
        state.jeep_obj.move(False, move_speed)
        state.jeep_obj.wheelDir = 'fwd'
    elif state.key_state.get(b"s"):
        state.jeep_obj.move(False, -move_speed)
        state.jeep_obj.wheelDir = 'back'
    else:
        state.jeep_obj.wheelDir = 'stop'

    if state.key_state.get(b"a"):
        state.jeep_obj.move(True, -rot_speed)
    elif state.key_state.get(b"d"):
        state.jeep_obj.move(True, rot_speed)

    state.jeep_obj.rotateWheel(-0.1 * state.tick_time)
    
    # Compute orbit anchor from jeep heading:
    # - Hold 'B' -> front (headlights facing the camera)
    # - Release 'B' -> back (jeep rear facing the camera)
    # Only applies when in centered mode
    if state.centered:
        angle_rad = math.radians(state.jeep_obj.rotation)
        anchor_angle = angle_rad if state.key_state.get(b"b") else (angle_rad + math.pi)
        # Final camera orbit angle = anchor + user drag offset
        state.angle = anchor_angle + state.angle_offset
    else:
        # In free camera mode, angle is just user offset
        state.angle = state.angle_offset

    # Keep free camera eye in sync with orbit angle
    if not state.centered:
        state.eye_x = state.radius * math.sin(state.angle)
        state.eye_z = state.radius * math.cos(state.angle)

    # Camera update
    if state.centered:
        camera.set_obj_view()
    else:
        camera.set_view()
        #camera.set_topdown_view()

    # ──────────────── Physics Integration ────────────────
    dt = state.delta_seconds
    if getattr(state, "physics_enabled", True):
        # Apply gravity and integrate vertical motion
        for obj in [state.jeep_obj] + list(state.all_cones):
            if hasattr(obj, "velY"):
                obj.velY -= config.GRAVITY * dt
                obj.posY += obj.velY * dt

        # Advance jeep and cones (horizontal integration, wheel animation, etc.)
        state.jeep_obj.integrate(dt)
        for c in state.all_cones:
            c.integrate(dt)

        # Terrain collision clamps Y and vertical velocity
        if game_terrain:
            terrain.apply_collision(state.jeep_obj, game_terrain)
            for c in state.all_cones:
                terrain.apply_collision(c, game_terrain)
            # Update jeep tilt based on terrain slope
            state.jeep_obj.update_body_tilt(game_terrain)

        # Object-object collisions and impulse resolution
        import logic.collision as coll
        coll.resolve_object_collisions(dt)

        # Ground friction when touching terrain
        if game_terrain:
            ground_h = game_terrain.get_height(state.jeep_obj.posX, state.jeep_obj.posZ)
            if abs(state.jeep_obj.posY - ground_h) < 1e-4:
                state.jeep_obj.velX *= state.friction_ground
                state.jeep_obj.velZ *= state.friction_ground
            for c in state.all_cones:
                gh = game_terrain.get_height(c.posX, c.posZ)
                if abs(c.posY - gh) < 1e-4:
                    c.velX *= state.friction_ground
                    c.velZ *= state.friction_ground

    glutPostRedisplay()

def main():
    global game_terrain

    glutInit()
    state.prev_time = glutGet(GLUT_ELAPSED_TIME)

    try:
        from OpenGL.GLUT import GLUT_ACTION_ON_WINDOW_CLOSE, GLUT_ACTION_CONTINUE_EXECUTION, glutSetOption
        glutSetOption(GLUT_ACTION_ON_WINDOW_CLOSE, GLUT_ACTION_CONTINUE_EXECUTION)
    except Exception:
        pass

    glutInitDisplayMode(GLUT_DOUBLE | GLUT_RGBA | GLUT_DEPTH)
    glutInitWindowSize(config.WINDOW_WIDTH, config.WINDOW_HEIGHT)
    glutInitWindowPosition(0, 0)
    state.main_win = glutCreateWindow(b'Jeep Game')
    
    # --- compile/link depth program ---
    with open("shaders/depth/depth.vert", "r") as f: vert_src = f.read()
    with open("shaders/depth/depth.frag", "r") as f: frag_src = f.read()

    vs = shaders.compile_shader(vert_src, GL_VERTEX_SHADER)
    fs = shaders.compile_shader(frag_src, GL_FRAGMENT_SHADER)
    state.depth_program = shaders.link_program(vs, fs)

    # Cache uniforms for depth visualization
    glUseProgram(state.depth_program)
    state.u_depthTex_loc = glGetUniformLocation(state.depth_program, "u_depthTex")
    state.u_near_loc = glGetUniformLocation(state.depth_program, "u_near")
    state.u_far_loc = glGetUniformLocation(state.depth_program, "u_far")
    glUniform1i(state.u_depthTex_loc, 0)  # sampler bound to unit 0
    glUseProgram(0)

    # --- compile/link phong program ---
    with open("shaders/phong/phong.vert", "r") as f: vert_src = f.read()
    with open("shaders/phong/phong.frag", "r") as f: frag_src = f.read()

    vs = shaders.compile_shader(vert_src, GL_VERTEX_SHADER)
    fs = shaders.compile_shader(frag_src, GL_FRAGMENT_SHADER)
    state.phong_program = shaders.link_program(vs, fs)

    # Cache uniforms and set static ones
    glUseProgram(state.phong_program)
    state.u_diffuseTex = glGetUniformLocation(state.phong_program, "diffuseTex")
    state.u_lightEnabled = glGetUniformLocation(state.phong_program, "uLightEnabled")
    glUniform1i(state.u_diffuseTex, 0)  # sampler on unit 0
    # Initialize mask (all off)
    glUniform1iv(state.u_lightEnabled, 8, (ctypes.c_int * 8)(*state.light_enabled))
    glUseProgram(0)

    try:
        glutSwapInterval(0)   # 0 = disable vsync, 1 = enable
    except Exception:
        pass

    glutDisplayFunc(display.display)
    glutIdleFunc(idle)

    glEnable(GL_DEPTH_TEST)
    input.bind_input_handlers()

    def reshape(width, height):
        state.window_width = width
        state.window_height = height

        glViewport(0, 0, width, height)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        gluPerspective(45.0, float(width)/float(height), 0.1, 100.0)

        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()

        # Re‑initialize depth texture/FBO to match new resolution
        textures.init_depth_texture()
        
    glutReshapeFunc(reshape)

    textures.load_scene_textures()
    init.initialize_game_objects()

    if config.APPLY_LIGHTING:
        lighting.initialize_light()
    
    game_skydome = skydome.Skydome(
        texture_id=state.sky_texture_id,
        radius=200.0,
        stacks=32,
        slices=64
    )
    state.object_array.append(game_skydome)
    
    from config import LAND_HALF_WIDTH, SCENE_DEPTH_MULTIPLIER
    game_terrain = terrain.Terrain(
        width=512,
        depth=512,
        scale=0.5
    )
    #game_terrain.add_ribbon(-10, 50, 10, 60)   # world-space rectangle
    game_terrain.sculpt_from_course_faces(state.course_clean_obj, smooth_passes=2)
    state.game_terrain = game_terrain
    state.object_array.append(game_terrain)
    
    glutMainLoop()

if __name__ == "__main__":
    main()