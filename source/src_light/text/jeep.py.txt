from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math
import objects.ImportObject as ImportObject

class jeep:
    # Model components
    obj = 0
    wheel1 = 0
    wheel2 = 0
    dimL = 0
    litL = 0

    # Display lists
    displayList = 0
    wheel1DL = 0
    wheel2DL = 0
    dimDL = 0
    litDL = 0

    # Wheel animation
    wheelTurn = 0.0
    revWheelTurn = 360.0
    wheelDir = 'stop'  # 'fwd', 'back', or 'stop'

    # Position and orientation
    posX = 0.0
    posY = 1.75
    posZ = 0.0
    rotation = 0.0 # Yaw
    rotX = 0.0 # Pitch
    rotZ = 0.0 # Roll

    # Size scaling
    sizeX = 1.0
    sizeY = 1.0
    sizeZ = 1.0
    
    # Physics
    weight = 1000.0          # kilograms (example scale)
    radius = 1.6             # collision sphere radius
    velX = 0.0
    velY = 0.0
    velZ = 0.0

    # Movement multiplier to velocity (not raw teleport)
    drive_accel = 12.0       # units/s^2 along heading
    turn_rate = 0.0          # keep as rotation via move()

    # Lighting state
    lightOn = False

    def __init__(self, color):
        """
        Initializes the jeep with a specific color variant.
        """
        if color == 'p': # Purple (Player Default)
            self.obj = ImportObject.ImportedObject("./objects/jeepbare")
        elif color == 'g': # Green
            self.obj = ImportObject.ImportedObject("./objects/jeepbare2")
        elif color == 'r': # Red
            self.obj = ImportObject.ImportedObject("./objects/jeepbare3")

        self.wheel1 = ImportObject.ImportedObject("./objects/frontwheel")
        self.wheel2 = ImportObject.ImportedObject("./objects/backwheel")
        self.dimL = ImportObject.ImportedObject("./objects/dimlight") #, verbose = True)
        self.litL = ImportObject.ImportedObject("./objects/litlight") #, verbose = True)

    def makeDisplayLists(self):
        """
        Loads all OBJ models and compiles them into OpenGL display lists.
        Also centers wheel meshes at their axle so rotation pivots are correct.
        """
        # Load geometry
        self.obj.loadOBJ()
        self.wheel1.loadOBJ()
        self.wheel2.loadOBJ()
        self.dimL.loadOBJ()
        self.litL.loadOBJ()

        # Jeep body bounds (for radius/bbox)
        bounds = self.obj.compute_bounds()
        if bounds:
            min_x, max_x, min_y, max_y, min_z, max_z = bounds
            width = max_x - min_x
            depth = max_z - min_z
            self.radius = 0.5 * math.sqrt(width**2 + depth**2)
            self.bounds = bounds

        # Compute wheel centers
        w1_bounds = self.wheel1.compute_bounds()
        if w1_bounds:
            min_x, max_x, min_y, max_y, min_z, max_z = w1_bounds
            w1_cx = 0.5 * (min_x + max_x)
            w1_cy = 0.5 * (min_y + max_y)
            w1_cz = 0.5 * (min_z + max_z)
        else:
            w1_cx = w1_cy = w1_cz = 0.0

        w2_bounds = self.wheel2.compute_bounds()
        if w2_bounds:
            min_x, max_x, min_y, max_y, min_z, max_z = w2_bounds
            w2_cx = 0.5 * (min_x + max_x)
            w2_cy = 0.5 * (min_y + max_y)
            w2_cz = 0.5 * (min_z + max_z)
        else:
            w2_cx = w2_cy = w2_cz = 0.0

        # Build display lists
        self.displayList = glGenLists(1)
        glNewList(self.displayList, GL_COMPILE)
        self.obj.drawObject()
        glEndList()

        # Wheel 1: pre-translate so the axle is at the display list origin
        self.wheel1DL = glGenLists(1)
        glNewList(self.wheel1DL, GL_COMPILE)
        glPushMatrix()
        glTranslatef(-w1_cx, -w1_cy, -w1_cz)
        self.wheel1.drawObject()
        glPopMatrix()
        glEndList()

        # Wheel 2: pre-translate so the axle is at the display list origin
        self.wheel2DL = glGenLists(1)
        glNewList(self.wheel2DL, GL_COMPILE)
        glPushMatrix()
        glTranslatef(-w2_cx, -w2_cy, -w2_cz)
        self.wheel2.drawObject()
        glPopMatrix()
        glEndList()

        self.dimDL = glGenLists(1)
        glNewList(self.dimDL, GL_COMPILE)
        self.dimL.drawObject()
        glEndList()

        self.litDL = glGenLists(1)
        glNewList(self.litDL, GL_COMPILE)
        self.litL.drawObject()
        glEndList()

    def draw(self):
        """
        Draws the main jeep body.
        """
        glPushMatrix()
        glTranslatef(self.posX, self.posY, self.posZ)
        glRotatef(self.rotation, 0.0, 1.0, 0.0)  # yaw (heading)
        glRotatef(self.rotX, 1.0, 0.0, 0.0)   # pitch (up/down tilt)
        glRotatef(self.rotZ, 0.0, 0.0, 1.0)   # roll (left/right tilt)
        glScalef(self.sizeX, self.sizeY, self.sizeZ)
        glCallList(self.displayList)
        glPopMatrix()

    def drawW1(self):
        """Front wheel relative to jeep body."""
        glPushMatrix()
        # Jeep body transform
        glTranslatef(self.posX, self.posY, self.posZ)
        glRotatef(self.rotation, 0.0, 1.0, 0.0)  # yaw
        glRotatef(self.rotX,    1.0, 0.0, 0.0)  # pitch
        glRotatef(self.rotZ,    0.0, 0.0, 1.0)  # roll
        glScalef(self.sizeX, self.sizeY, self.sizeZ)

        # Local offset to front wheel (relative to jeep origin)
        glTranslatef(0.0, -0.5646, 2.9845)

        # Spin around local X axis
        if self.wheelDir == 'fwd':
            glRotatef(self.revWheelTurn, 1.0, 0.0, 0.0)
        elif self.wheelDir == 'back':
            glRotatef(self.wheelTurn, 1.0, 0.0, 0.0)

        glCallList(self.wheel1DL)
        glPopMatrix()

    def drawW2(self):
        glPushMatrix()
        glTranslatef(self.posX, self.posY, self.posZ)
        glRotatef(self.rotation, 0.0, 1.0, 0.0)  # yaw
        glRotatef(self.rotX,    1.0, 0.0, 0.0)  # pitch
        glRotatef(self.rotZ,    0.0, 0.0, 1.0)  # roll
        glScalef(self.sizeX, self.sizeY, self.sizeZ)

        glTranslatef(0.0, -0.6896, -3.4845)  # rear wheel offset
        if self.wheelDir == 'fwd':
            glRotatef(self.revWheelTurn, 1.0, 0.0, 0.0)
        elif self.wheelDir == 'back':
            glRotatef(self.wheelTurn, 1.0, 0.0, 0.0)

        glCallList(self.wheel2DL)
        glPopMatrix()

    def rotateWheel(self, deltaTheta):
        """
        Updates wheel rotation angle for animation.
        """
        self.wheelTurn = (self.wheelTurn + deltaTheta) % 360
        self.revWheelTurn = 360 - self.wheelTurn

    def drawLight(self):
        glPushMatrix()
        glTranslatef(self.posX, self.posY, self.posZ)
        glRotatef(self.rotation, 0.0, 1.0, 0.0)  # yaw
        glRotatef(self.rotX,    1.0, 0.0, 0.0)  # pitch
        glRotatef(self.rotZ,    0.0, 0.0, 1.0)  # roll
        glScalef(self.sizeX, self.sizeY, self.sizeZ)

        if self.lightOn:
            glCallList(self.litDL)
        else:
            glCallList(self.dimDL)
        glPopMatrix()

    def move(self, isRotation, value):
        """
        Moves or rotates the jeep:
        - If isRotation is False, applies acceleration along heading (adds to velocity).
        - If isRotation is True, rotates the jeep in place.
        """
        if not isRotation:
            rad = math.radians(self.rotation)
            # value is a "speed intent" factor; convert to acceleration
            ax = value * math.sin(rad) * self.drive_accel
            az = value * math.cos(rad) * self.drive_accel
            self.velX += ax
            self.velZ += az
        else:
            self.rotation -= value

    def integrate(self, dt, damping=0.92):
        """Advance position from velocity and apply damping."""
        self.posX += self.velX * dt
        self.posY += self.velY * dt
        self.posZ += self.velZ * dt

        # Apply simple damping so velocity decays (stability)
        self.velX *= damping
        self.velY *= damping
        self.velZ *= damping

    def apply_impulse(self, jx, jy, jz):
        """Apply an instantaneous velocity change based on impulse (already divided by weight)."""
        self.velX += jx
        self.velY += jy
        self.velZ += jz

    def apply_force(self, fx, fy, fz, dt):
        """Apply a continuous force over dt: Δv = F/m * dt."""
        inv_m = 1.0 / max(self.weight, 1e-6)
        self.velX += fx * inv_m * dt
        self.velY += fy * inv_m * dt
        self.velZ += fz * inv_m * dt
        
    def draw_bounds(self):
        """Draw the actual rotated cuboid with thin white lines (matches cone)."""
        wc = self.get_world_bounds()
        if not wc:
            return

        bottom = [0, 1, 2, 3]
        top = [4, 5, 6, 7]
        vertical_pairs = [(0, 4), (1, 5), (2, 6), (3, 7)]

        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_LIGHTING_BIT | GL_LINE_BIT | GL_TEXTURE_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glColor3f(1.0, 1.0, 1.0)

        glBegin(GL_LINE_LOOP)
        for idx in bottom:
            x, y, z = wc[idx]
            glVertex3f(x, y, z)
        glEnd()

        glBegin(GL_LINE_LOOP)
        for idx in top:
            x, y, z = wc[idx]
            glVertex3f(x, y, z)
        glEnd()

        glBegin(GL_LINES)
        for i, j in vertical_pairs:
            x1, y1, z1 = wc[i]
            x2, y2, z2 = wc[j]
            glVertex3f(x1, y1, z1)
            glVertex3f(x2, y2, z2)
        glEnd()

        glPopAttrib()
        
    def get_world_footprint(self):
        """
        Returns (cx, cz, hx, hz, angle_rad) for AABB-on-XZ after yaw rotation.
        hx/hz are half extents projected into world axes considering yaw.
        """
        # Require bounds
        if not hasattr(self, "bounds") or not self.bounds:
            # fallback: use radius as circular footprint
            return (self.posX, self.posZ, getattr(self, "radius", 0.5), getattr(self, "radius", 0.5), math.radians(self.rotation))

        min_x, max_x, min_y, max_y, min_z, max_z = self.bounds
        half_w = 0.5 * (max_x - min_x) * self.sizeX
        half_d = 0.5 * (max_z - min_z) * self.sizeZ
        ang = math.radians(self.rotation)
        c, s = math.cos(ang), math.sin(ang)
        # Project OBB onto world X/Z axes: resulting AABB half extents
        hx = abs(c) * half_w + abs(s) * half_d
        hz = abs(s) * half_w + abs(c) * half_d
        return (self.posX, self.posZ, hx, hz, ang)
        
    def get_world_bounds(self):
        """
        Returns the 8 world-space corners of the jeep’s local AABB cuboid,
        transformed by scale, yaw (rotation around Y), and translation.
        """
        if not hasattr(self, "bounds") or not self.bounds:
            return None
        min_x, max_x, min_y, max_y, min_z, max_z = self.bounds
        local = [
            (min_x, min_y, min_z), (max_x, min_y, min_z),
            (max_x, min_y, max_z), (min_x, min_y, max_z),
            (min_x, max_y, min_z), (max_x, max_y, min_z),
            (max_x, max_y, max_z), (min_x, max_y, max_z),
        ]

        sx, sy, sz = self.sizeX, self.sizeY, self.sizeZ
        ax = math.radians(getattr(self, "rotX", 0.0))
        ay = math.radians(getattr(self, "rotation", 0.0))
        az = math.radians(getattr(self, "rotZ", 0.0))

        cx, sxn = math.cos(ax), math.sin(ax)
        cy, syn = math.cos(ay), math.sin(ay)
        cz, szn = math.cos(az), math.sin(az)

        def rotate_xyz(x, y, z):
            x *= sx; y *= sy; z *= sz
            # Rz
            x2 = cz * x - szn * y
            y2 = szn * x + cz * y
            z2 = z
            # Rx
            x3 = x2
            y3 = cx * y2 - sxn * z2
            z3 = sxn * y2 + cx * z2
            # Ry
            xr = cy * x3 + syn * z3
            yr = y3
            zr = -syn * x3 + cy * z3
            return xr, yr, zr

        corners = []
        for lx, ly, lz in local:
            rx, ry, rz = rotate_xyz(lx, ly, lz)
            corners.append((rx + self.posX, ry + self.posY, rz + self.posZ))
        return corners
        
    def get_lowest_point(self):
        """Return the lowest Y among the jeep's rotated bounding box corners."""
        corners = self.get_world_bounds()
        if not corners:
            return self.posY
        return min(y for (_, y, _) in corners)
        
    def update_body_tilt(self, terrain):
        ang = math.radians(self.rotation)
        c, s = math.cos(ang), math.sin(ang)

        # Local offsets
        FL = ( +0.8, -0.5646,  2.9845 )
        FR = ( -0.8, -0.5646,  2.9845 )
        RL = ( +0.8, -0.6896, -3.4845 )
        RR = ( -0.8, -0.6896, -3.4845 )

        def world_height(dx, dz):
            rx = c*dx + s*dz
            rz = -s*dx + c*dz
            wx = self.posX + rx
            wz = self.posZ + rz
            return terrain.get_height(wx, wz)

        # Heights
        hFL = world_height(FL[0], FL[2])
        hFR = world_height(FR[0], FR[2])
        hRL = world_height(RL[0], RL[2])
        hRR = world_height(RR[0], RR[2])

        # Pitch: front vs rear averages
        front_avg = 0.5 * (hFL + hFR)
        rear_avg  = 0.5 * (hRL + hRR)
        dy_pitch  = front_avg - rear_avg
        wheelbase = 2.9845 + 3.4845
        self.rotX = -math.degrees(math.atan2(dy_pitch, wheelbase))

        # Roll: left vs right averages
        left_avg  = 0.5 * (hFL + hRL)
        right_avg = 0.5 * (hFR + hRR)
        dy_roll   = left_avg - right_avg
        track     = 1.6  # ~0.8 + 0.8
        self.rotZ = math.degrees(math.atan2(dy_roll, track))

        # Vertical placement: average of all four wheel heights + clearance
        avg_h = 0.25 * (hFL + hFR + hRL + hRR)
        self.posY = avg_h + 1.625
        
    def compute_camera(self, terrain):
        # Body orientation
        ang_y = math.radians(self.rotation)
        cy, sy = math.cos(ang_y), math.sin(ang_y)
        ang_x = math.radians(self.rotX)
        cx, sx = math.cos(ang_x), math.sin(ang_x)
        ang_z = math.radians(self.rotZ)
        cz, sz = math.cos(ang_z), math.sin(ang_z)

        # Local camera boom (back and up from the cabin)
        cam_local = (0.0, 1.8, -4.0)   # (dx, dy, dz)
        tgt_local = (0.0, 1.4,  3.0)   # slight forward and below eye

        def rotate_local(v):
            x, y, z = v
            # Apply yaw -> pitch -> roll in jeep-local frame
            # yaw (Y)
            x, z = (cy*x + sy*z, -sy*x + cy*z)
            # pitch (X)
            y, z = (cx*y - sx*z, sx*y + cx*z)
            # roll (Z)
            x, y = (cz*x - sz*y, sz*x + cz*y)
            return x, y, z

        cx_world = self.posX
        cy_world = self.posY
        cz_world = self.posZ

        ex_dx, ex_dy, ex_dz = rotate_local(cam_local)
        tx_dx, tx_dy, tx_dz = rotate_local(tgt_local)

        eye  = (cx_world + ex_dx, cy_world + ex_dy, cz_world + ex_dz)
        targ = (cx_world + tx_dx, cy_world + tx_dy, cz_world + tx_dz)

        # Terrain clamp to avoid ground clipping
        ground_eye  = terrain.get_height(eye[0],  eye[2])
        ground_targ = terrain.get_height(targ[0], targ[2])
        margin = 0.25  # raise at least 25 cm above ground
        eye  = (eye[0],  max(eye[1],  ground_eye  + margin), eye[2])
        targ = (targ[0], max(targ[1], ground_targ + 0.10),   targ[2])

        return eye, targ