from OpenGL.GL import *
from OpenGL.GLU import *
from OpenGL.GLUT import *
import math
import state
import config

def set_view():
    """Static/top/behind camera — matches monolith behavior."""
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(90, 1, 0.1, 200)

    if state.top_view:
        gluLookAt(
            0, 10, config.LAND_HALF_WIDTH * config.SCENE_DEPTH_MULTIPLIER / 2,
            0, state.jeep_obj.posY, config.LAND_HALF_WIDTH * config.SCENE_DEPTH_MULTIPLIER / 2,
            0, 1, 0
        )
    elif state.behind_view:
        jeep = state.jeep_obj

        # Orientation (yaw→pitch→roll in jeep-local)
        ay = math.radians(jeep.rotation)
        ax = math.radians(jeep.rotX)
        az = math.radians(jeep.rotZ)
        cy, sy = math.cos(ay), math.sin(ay)
        cx, sx = math.cos(ax), math.sin(ax)
        cz, sz = math.cos(az), math.sin(az)

        def rotate_local(dx, dy, dz):
            # yaw (Y)
            x, z = cy*dx + sy*dz, -sy*dx + cy*dz
            dx, dz = x, z
            # pitch (X)
            y, z = cx*dy - sx*dz, sx*dy + cx*dz
            dy, dz = y, z
            # roll (Z)
            x, y = cz*dx - sz*dy, sz*dx + cz*dy
            return x, y, dz

        # Boom offsets: eye slightly up and behind; target forward
        eye_off   = (0.0, 1.6, -3.0)
        targ_off  = (0.0, 1.2,  2.0)

        ex, ey, ez = rotate_local(*eye_off)
        tx, ty, tz = rotate_local(*targ_off)

        eye  = (jeep.posX + ex, jeep.posY + ey, jeep.posZ + ez)
        targ = (jeep.posX + tx, jeep.posY + ty, jeep.posZ + tz)

        # Terrain clamps
        ground_eye  = state.game_terrain.get_height(eye[0],  eye[2])
        ground_targ = state.game_terrain.get_height(targ[0], targ[2])
        margin_eye, margin_targ = 0.25, 0.15
        eye  = (eye[0],  max(eye[1],  ground_eye  + margin_eye),  eye[2])
        targ = (targ[0], max(targ[1], ground_targ + margin_targ), targ[2])

        gluLookAt(eye[0], eye[1], eye[2],
                  targ[0], targ[1], targ[2],
                  0, 1, 0)
    else:
        gluLookAt(
            state.eye_x, state.eye_y, state.eye_z,
            0, 0, 0,
            0, 1, 0
        )

    glMatrixMode(GL_MODELVIEW)
    glutPostRedisplay()

def set_obj_view():
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    gluPerspective(90, 1, 0.1, 200)

    jeep = state.jeep_obj
    cam_x = jeep.posX + state.radius * math.sin(state.angle)
    cam_z = jeep.posZ + state.radius * math.cos(state.angle)

    # Base height above jeep body
    base_y = jeep.posY + 2.0

    # Terrain clamp at camera position and jeep center
    ground_cam   = state.game_terrain.get_height(cam_x, cam_z)
    ground_jeep  = state.game_terrain.get_height(jeep.posX, jeep.posZ)
    clearance_cam  = 0.30
    clearance_targ = 0.20

    cam_y = max(base_y, ground_cam + clearance_cam)
    targ_y = max(jeep.posY, ground_jeep + clearance_targ)

    gluLookAt(
        cam_x, cam_y, cam_z,
        jeep.posX, targ_y, jeep.posZ,
        0, 1, 0
    )

    glMatrixMode(GL_MODELVIEW)
    glutPostRedisplay()
    
def set_headlight_view():
    jeep = state.jeep_obj

    ay = math.radians(jeep.rotation)
    ax = math.radians(jeep.rotX)
    az = math.radians(jeep.rotZ)
    cy, sy = math.cos(ay), math.sin(ay)
    cx, sx = math.cos(ax), math.sin(ax)
    cz, sz = math.cos(az), math.sin(az)

    def rotate_local(dx, dy, dz):
        # yaw (Y)
        x, z = cy*dx + sy*dz, -sy*dx + cy*dz
        dx, dz = x, z
        # pitch (X)
        y, z = cx*dy - sx*dz, sx*dy + cx*dz
        dy, dz = y, z
        # roll (Z)
        x, y = cz*dx - sz*dy, sz*dx + cz*dy
        return x, y, dz

    # Eye at headlight bar; look 1.5m forward in local space
    eye_local  = (0.0, 1.2, 0.8)
    fwd_local  = (0.0, 0.0, 1.5)

    ex, ey, ez = rotate_local(*eye_local)
    fx, fy, fz = rotate_local(*fwd_local)

    cam_x = jeep.posX + ex
    cam_y = jeep.posY + ey
    cam_z = jeep.posZ + ez

    center_x = cam_x + fx
    center_y = cam_y + fy
    center_z = cam_z + fz

    # Terrain clamps
    ground_cam   = state.game_terrain.get_height(cam_x, cam_z)
    ground_center= state.game_terrain.get_height(center_x, center_z)
    cam_y     = max(cam_y,     ground_cam    + 0.20)
    center_y  = max(center_y,  ground_center + 0.10)

    gluLookAt(cam_x, cam_y, cam_z,
              center_x, center_y, center_z,
              0.0, 1.0, 0.0)
              
def set_topdown_view(offset_x=0.0, offset_z=0.0, zoom=200.0):
    """
    Orthographic top-down camera for alignment/debug.
    offset_x, offset_z: pan the view over the course
    zoom: half-width of the view volume (larger = zoom out)
    """
    glMatrixMode(GL_PROJECTION)
    glLoadIdentity()
    # Orthographic projection: no perspective distortion
    glOrtho(-zoom, zoom, -zoom, zoom, -1000, 1000)

    glMatrixMode(GL_MODELVIEW)
    glLoadIdentity()
    # Eye above scene, looking straight down
    gluLookAt(offset_x, 500.0, offset_z,   # eye position
              offset_x, 0.0, offset_z,     # look at ground directly below
              0.0, 0.0, -1.0)              # up vector so +Z points down screen

    glutPostRedisplay()