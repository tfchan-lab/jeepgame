from OpenGL.GL import *
import math
import state
import ctypes
import numpy as np

def _set_light_enabled(index, enabled):
    """Mirror glEnable/glDisable into shader uniform mask for multi-light Phong."""
    state.light_enabled[index] = 1 if enabled else 0
    if state.phong_program and state.u_lightEnabled is not None:
        glUseProgram(state.phong_program)
        glUniform1iv(
            state.u_lightEnabled,
            len(state.light_enabled),
            (ctypes.c_int * len(state.light_enabled))(*state.light_enabled)
        )
        glUseProgram(0)

def initialize_light():
    """Initializes basic lighting and depth testing."""
    glEnable(GL_LIGHTING)
    glEnable(GL_DEPTH_TEST)
    glEnable(GL_NORMALIZE)
    glClearColor(0.1, 0.1, 0.1, 0.0)

    # Global ambient light (soft fill)
    glLightModelfv(GL_LIGHT_MODEL_AMBIENT, [0.2, 0.2, 0.2, 1.0])

    glEnable(GL_COLOR_MATERIAL)
    glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
    glColor3f(1.0, 1.0, 1.0)

    # Default material
    glMaterialfv(GL_FRONT, GL_AMBIENT,  [1.0, 1.0, 1.0, 1.0])
    glMaterialfv(GL_FRONT, GL_DIFFUSE,  [1.0, 1.0, 1.0, 1.0])
    glMaterialfv(GL_FRONT, GL_SPECULAR, [0.2, 0.2, 0.2, 1.0])
    glMaterialfv(GL_FRONT, GL_SHININESS, 32.0)

def render_directional_sunlight(s):
    glEnable(GL_LIGHT0)
    _set_light_enabled(0, True)
    sun_direction = [0.3, 1.0, 0.2, 0.0]
    glLightfv(GL_LIGHT0, GL_POSITION, sun_direction)
    glLightfv(GL_LIGHT0, GL_DIFFUSE,  [1.0*s, 1.0*s, 0.9*s, 1.0])
    glLightfv(GL_LIGHT0, GL_AMBIENT,  [0.3*s, 0.3*s, 0.25*s, 1.0])
    glLightfv(GL_LIGHT0, GL_SPECULAR, [1.0*s, 1.0*s, 1.0*s, 1.0])

def disable_directional_sunlight():
    glDisable(GL_LIGHT0)
    _set_light_enabled(0, False)

def render_rear_lights(s):
    glEnable(GL_LIGHT3); _set_light_enabled(3, True)
    glEnable(GL_LIGHT4); _set_light_enabled(4, True)

    jeep = state.jeep_obj
    yaw   = math.radians(jeep.rotation)
    pitch = math.radians(jeep.rotX)
    roll  = math.radians(jeep.rotZ)

    def jeep_orientation_matrix(yaw, pitch, roll):
        cy, sy = math.cos(yaw), math.sin(yaw)
        cx, sx = math.cos(pitch), math.sin(pitch)
        cz, sz = math.cos(roll), math.sin(roll)
        Ry = [[cy, 0, sy],[0,1,0],[-sy,0,cy]]
        Rx = [[1,0,0],[0,cx,-sx],[0,sx,cx]]
        Rz = [[cz,-sz,0],[sz,cz,0],[0,0,1]]
        def matmul(A,B): return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        return matmul(Ry, matmul(Rx,Rz))

    def apply_matrix(R,v): return [sum(R[i][j]*v[j] for j in range(3)) for i in range(3)]
    R = jeep_orientation_matrix(yaw,pitch,roll)

    left_rear_off  = ( 2.25, 0.25, -5.0)
    right_rear_off = (-2.375, 0.25, -5.0)

    lx,ly,lz = apply_matrix(R,left_rear_off)
    rx,ry,rz = apply_matrix(R,right_rear_off)

    left_pos  = [jeep.posX+lx, jeep.posY+ly, jeep.posZ+lz, 1.0]
    right_pos = [jeep.posX+rx, jeep.posY+ry, jeep.posZ+rz, 1.0]
    
    if state.debug_draw_wireframes == True:
        draw_pointlight_outline(left_pos[:3], radius=0.5, orientation_matrix=R)
        draw_pointlight_outline(right_pos[:3], radius=0.5, orientation_matrix=R)

    for light_id,pos in zip([GL_LIGHT3,GL_LIGHT4],[left_pos,right_pos]):
        glLightfv(light_id, GL_POSITION, pos)
        glLightfv(light_id, GL_DIFFUSE,  [0.25*s, 0.0, 0.0, 1.0])
        glLightfv(light_id, GL_SPECULAR, [0.10*s, 0.0, 0.0, 1.0])
        glLightfv(light_id, GL_AMBIENT,  [0.05*s, 0.0, 0.0, 1.0])
        glLightf (light_id, GL_CONSTANT_ATTENUATION, 1.0)
        glLightf (light_id, GL_LINEAR_ATTENUATION,   0.7)
        glLightf (light_id, GL_QUADRATIC_ATTENUATION,0.3)

def disable_rear_lights():
    glDisable(GL_LIGHT3); _set_light_enabled(3, False)
    glDisable(GL_LIGHT4); _set_light_enabled(4, False)

def render_spotlights(s):
    glEnable(GL_LIGHT1); _set_light_enabled(1, True)
    glEnable(GL_LIGHT2); _set_light_enabled(2, True)

    jeep = state.jeep_obj
    yaw   = math.radians(jeep.rotation)
    pitch = math.radians(jeep.rotX)
    roll  = math.radians(jeep.rotZ)

    def jeep_orientation_matrix(yaw,pitch,roll):
        cy,sy = math.cos(yaw), math.sin(yaw)
        cx,sx = math.cos(pitch), math.sin(pitch)
        cz,sz = math.cos(roll), math.sin(roll)
        Ry = [[cy,0,sy],[0,1,0],[-sy,0,cy]]
        Rx = [[1,0,0],[0,cx,-sx],[0,sx,cx]]
        Rz = [[cz,-sz,0],[sz,cz,0],[0,0,1]]
        def matmul(A,B): return [[sum(A[i][k]*B[k][j] for k in range(3)) for j in range(3)] for i in range(3)]
        return matmul(Ry, matmul(Rx,Rz))

    def apply_matrix(R,v): return [sum(R[i][j]*v[j] for j in range(3)) for i in range(3)]
    R = jeep_orientation_matrix(yaw,pitch,roll)

    left_off  = ( 1.375, 0.5, 3.2)
    right_off = (-1.625, 0.5, 3.2)

    lx,ly,lz = apply_matrix(R,left_off)
    rx,ry,rz = apply_matrix(R,right_off)

    left_pos  = [jeep.posX+lx, jeep.posY+ly, jeep.posZ+lz, 1.0]
    right_pos = [jeep.posX+rx, jeep.posY+ry, jeep.posZ+rz, 1.0]

    fwd_local = (0.0,-0.1,1.0)
    fx,fy,fz = apply_matrix(R,fwd_local)
    norm = math.sqrt(fx*fx+fy*fy+fz*fz) or 1.0
    spot_dir = [fx/norm, fy/norm, fz/norm]
    
    if state.debug_draw_wireframes == True:
        draw_spotlight_outline(left_pos[:3], spot_dir)
        draw_spotlight_outline(right_pos[:3], spot_dir)

    for light_id,pos in zip([GL_LIGHT1,GL_LIGHT2],[left_pos,right_pos]):
        glLightfv(light_id, GL_AMBIENT,  [0.1*s, 0.1*s, 0.1*s, 1.0])
        glLightfv(light_id, GL_DIFFUSE,  [1.0*s, 1.0*s, 1.0*s, 1.0])
        glLightfv(light_id, GL_SPECULAR, [1.0*s, 1.0*s, 1.0*s, 1.0])
        glLightfv(light_id, GL_POSITION, pos)
        glLightfv(light_id, GL_SPOT_DIRECTION, spot_dir)
        glLightf (light_id, GL_SPOT_CUTOFF, 30.0)
        glLightf (light_id, GL_SPOT_EXPONENT, 10.0)

def disable_spotlights():
    glDisable(GL_LIGHT1); _set_light_enabled(1, False)
    glDisable(GL_LIGHT2); _set_light_enabled(2, False)

def draw_spotlight_outline(pos, dir, cutoff_deg=30.0, length=10.0, segments=16):
    """Draw wireframe cone for a spotlight."""
    glDisable(GL_LIGHTING)
    glColor3f(1.0, 1.0, 0.0)  # yellow lines

    dx, dy, dz = dir
    norm = math.sqrt(dx*dx + dy*dy + dz*dz) or 1.0
    dx, dy, dz = dx/norm, dy/norm, dz/norm

    tip_x = pos[0] + dx*length
    tip_y = pos[1] + dy*length
    tip_z = pos[2] + dz*length

    radius = length * math.tan(math.radians(cutoff_deg))

    up = (0,1,0)
    sx = up[1]*dz - up[2]*dy
    sy = up[2]*dx - up[0]*dz
    sz = up[0]*dy - up[1]*dx
    snorm = math.sqrt(sx*sx+sy*sy+sz*sz) or 1.0
    sx, sy, sz = sx/snorm, sy/snorm, sz/snorm
    tx = dy*sz - dz*sy
    ty = dz*sx - dx*sz
    tz = dx*sy - dy*sx

    glBegin(GL_LINES)
    for i in range(segments):
        angle = 2*math.pi*i/segments
        cx = tip_x + radius*(math.cos(angle)*sx + math.sin(angle)*tx)
        cy = tip_y + radius*(math.cos(angle)*sy + math.sin(angle)*ty)
        cz = tip_z + radius*(math.cos(angle)*sz + math.sin(angle)*tz)
        glVertex3f(pos[0], pos[1], pos[2])
        glVertex3f(cx, cy, cz)
    glEnd()

    glEnable(GL_LIGHTING)

def draw_pointlight_outline(pos, radius=3.0, segments=8, rings=4, orientation_matrix=None):
    """
    Draw wireframe sphere for a point light, rotated with jeep orientation.
    pos: (x,y,z) world coordinates of the light center
    radius: sphere radius
    orientation_matrix: 3x3 rotation matrix (from jeep orientation)
    """
    glDisable(GL_LIGHTING)
    glColor3f(1.0, 0.0, 0.0)  # red lines for rear lights

    def apply_matrix(R, v):
        return [sum(R[i][j]*v[j] for j in range(3)) for i in range(3)]

    for i in range(1, rings):
        theta = math.pi * i / rings
        glBegin(GL_LINE_LOOP)
        for j in range(segments):
            phi = 2 * math.pi * j / segments
            local = (
                radius * math.sin(theta) * math.cos(phi),
                radius * math.cos(theta),
                radius * math.sin(theta) * math.sin(phi)
            )
            if orientation_matrix is not None:
                x, y, z = apply_matrix(orientation_matrix, local)
            else:
                x, y, z = local
            glVertex3f(pos[0] + x, pos[1] + y, pos[2] + z)
        glEnd()

    for j in range(segments):
        phi = 2 * math.pi * j / segments
        glBegin(GL_LINE_STRIP)
        for i in range(rings + 1):
            theta = math.pi * i / rings
            local = (
                radius * math.sin(theta) * math.cos(phi),
                radius * math.cos(theta),
                radius * math.sin(theta) * math.sin(phi)
            )
            if orientation_matrix is not None:
                x, y, z = apply_matrix(orientation_matrix, local)
            else:
                x, y, z = local
            glVertex3f(pos[0] + x, pos[1] + y, pos[2] + z)
        glEnd()

    glEnable(GL_LIGHTING)
    
def render_depth(light_matrix, shadow_width=1024, shadow_height=1024):
    """Render scene into depth map from light POV."""
    glBindFramebuffer(GL_FRAMEBUFFER, state.depth_fbo)
    glViewport(0, 0, shadow_width, shadow_height)
    glClear(GL_DEPTH_BUFFER_BIT)

    glUseProgram(state.u_depthShader)
    glUniformMatrix4fv(state.u_modelViewProj, 1, GL_FALSE, light_matrix)

    # Draw all static objects
    for obj in getattr(state, "object_array", []):
        _safe_draw(obj.draw if hasattr(obj, "draw") else lambda: None)

    # Jeep body + wheels + headlights
    if getattr(state, "jeep_obj", None):
        _safe_draw(state.jeep_obj.draw)
        _safe_draw(state.jeep_obj.drawW1)
        _safe_draw(state.jeep_obj.drawW2)
        _safe_draw(state.jeep_obj.drawLight)

        if getattr(state, "debug_draw_bounds", False) and hasattr(state.jeep_obj, "draw_bounds"):
            _safe_draw(state.jeep_obj.draw_bounds)

    # Cones, stars, etc.
    for item_list in [getattr(state, "all_cones", []), getattr(state, "all_stars", [])]:
        for it in item_list:
            _safe_draw(it.draw if hasattr(it, "draw") else lambda: None)
            if getattr(state, "debug_draw_bounds", False) and hasattr(it, "draw_bounds"):
                _safe_draw(it.draw_bounds)

    glUseProgram(0)
    glBindFramebuffer(GL_FRAMEBUFFER, 0)
    
def render_depth_buffer():
    glDisable(GL_LIGHTING)
    glDisable(GL_DEPTH_TEST)

    glUseProgram(state.depth_program)

    glActiveTexture(GL_TEXTURE0)
    glBindTexture(GL_TEXTURE_2D, state.depth_tex_id)
    glUniform1i(state.u_depthTex_loc, 0)
    glUniform1f(state.u_near_loc, state.camera_near)
    glUniform1f(state.u_far_loc,  state.camera_far)

    # Fullscreen quad vertices
    quad = np.array([
        -1.0, -1.0,
         1.0, -1.0,
         1.0,  1.0,
        -1.0,  1.0
    ], dtype=np.float32)

    glEnableVertexAttribArray(0)
    glVertexAttribPointer(0, 2, GL_FLOAT, GL_FALSE, 0, quad)
    glDrawArrays(GL_TRIANGLE_FAN, 0, 4)
    glDisableVertexAttribArray(0)

    glUseProgram(0)

    glEnable(GL_DEPTH_TEST)
    glEnable(GL_LIGHTING)
    
def _safe_draw_depth(callable_draw):
    """Draw helper for depth pass: isolates GL state per object draw."""
    glMatrixMode(GL_MODELVIEW)
    glPushMatrix()
    glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_TEXTURE_BIT | GL_LIGHTING_BIT | GL_DEPTH_BUFFER_BIT)
    try:
        callable_draw()
    except Exception:
        pass
    glPopAttrib()
    glPopMatrix()

def populate_depth_from_scene():
    """Render the current scene into the depth texture FBO using fixed-function pipeline."""
    if not state.depth_fbo or not state.depth_tex_id:
        return  # depth not initialized yet

    # Bind depth FBO, set viewport to texture size
    glBindFramebuffer(GL_FRAMEBUFFER, state.depth_fbo)
    glViewport(0, 0, state.window_width, state.window_height)

    # Depth-only: no color writes
    glColorMask(GL_FALSE, GL_FALSE, GL_FALSE, GL_FALSE)
    glDisable(GL_LIGHTING)   # lighting not needed for depth
    glEnable(GL_DEPTH_TEST)
    glClear(GL_DEPTH_BUFFER_BIT)

    # Use fixed-function transforms already in place.
    # Draw the same scene objects you draw in display.render_scene()
    for obj in getattr(state, "object_array", []):
        _safe_draw_depth(obj.draw if hasattr(obj, "draw") else lambda: None)

    if getattr(state, "jeep_obj", None):
        _safe_draw_depth(state.jeep_obj.draw)
        _safe_draw_depth(state.jeep_obj.drawW1)
        _safe_draw_depth(state.jeep_obj.drawW2)
        _safe_draw_depth(state.jeep_obj.drawLight)

        if getattr(state, "debug_draw_bounds", False) and hasattr(state.jeep_obj, "draw_bounds"):
            _safe_draw_depth(state.jeep_obj.draw_bounds)

    for item_list in [getattr(state, "all_cones", []), getattr(state, "all_stars", [])]:
        for it in item_list:
            _safe_draw_depth(it.draw if hasattr(it, "draw") else lambda: None)
            if getattr(state, "debug_draw_bounds", False) and hasattr(it, "draw_bounds"):
                _safe_draw_depth(it.draw_bounds)

    # Restore color writes and states, unbind FBO
    glColorMask(GL_TRUE, GL_TRUE, GL_TRUE, GL_TRUE)
    glBindFramebuffer(GL_FRAMEBUFFER, 0)
