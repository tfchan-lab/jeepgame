from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import math, time
import objects.ImportObject as ImportObject


class cone:
    obj = 0
    displayList = 0
    
    posX = 0.0
    posY = 0.0
    posZ = 0.0

    sizeX = 1.0
    sizeY = 1.0
    sizeZ = 1.0

    rotation = 0.0
    
    # Physics
    weight = 25.0        # lighter than jeep
    radius = 0.6
    velX = 0.0
    velY = 0.0
    velZ = 0.0
    
    # Angular physics
    rotX = 0.0
    rotZ = 0.0
    angVelX = 0.0
    angVelZ = 0.0
    
    in_contact_with_jeep = False
    
    def __init__(self, x, z):
        self.obj = ImportObject.ImportedObject("./objects/cone")
        self.posX = x
        self.posZ = z
        
    def makeDisplayLists(self):
        self.obj.loadOBJ()
        # Compute bounds
        bounds = self.obj.compute_bounds()
        if bounds:
            min_x, max_x, min_y, max_y, min_z, max_z = bounds
            self.radius = 0.5 * (max_x - min_x)
            self.height = max_y - min_y
            # Store full bounds for draw_bounds()
            self.bounds = bounds

        self.displayList = glGenLists(1)
        glNewList(self.displayList, GL_COMPILE)
        self.obj.drawObject()
        glEndList()
    
    def draw(self):
        glPushMatrix()
        glTranslatef(self.posX, self.posY, self.posZ)
        # Apply angular rotations for topple effect
        glRotatef(self.rotX, 1.0, 0.0, 0.0)
        glRotatef(self.rotZ, 0.0, 0.0, 1.0)
        glScalef(self.sizeX, self.sizeY, self.sizeZ)
        glCallList(self.displayList)
        glPopMatrix()

    def integrate(self, dt, damping=0.90):
        """Advance position and rotation from velocity/angular velocity."""
        # Linear motion
        self.posX += self.velX * dt
        self.posY += self.velY * dt
        self.posZ += self.velZ * dt
        self.velX *= damping
        self.velY *= damping
        self.velZ *= damping

        # Angular motion
        self.rotX += self.angVelX * dt * 60.0  # scale for visible rotation
        self.rotZ += self.angVelZ * dt * 60.0
        self.angVelX *= damping
        self.angVelZ *= damping

    def apply_impulse(self, jx, jy, jz):
        """Apply instantaneous velocity change."""
        self.velX += jx
        self.velY += jy
        self.velZ += jz

    def apply_force(self, fx, fy, fz, dt):
        """Apply continuous force over dt."""
        inv_m = 1.0 / max(self.weight, 1e-6)
        self.velX += fx * inv_m * dt
        self.velY += fy * inv_m * dt
        self.velZ += fz * inv_m * dt

    def apply_torque(self, tx, tz):
        """Apply angular impulse to topple cone."""
        self.angVelX += tx
        self.angVelZ += tz

    def draw_bounds(self):
        """Draw the actual rotated cuboid with thin white lines."""
        wc = self.get_world_bounds()
        if not wc:
            return

        # Indexing for box edges: bottom loop (0..3), top loop (4..7), verticals
        bottom = [0, 1, 2, 3]
        top = [4, 5, 6, 7]
        vertical_pairs = [(0, 4), (1, 5), (2, 6), (3, 7)]

        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_LIGHTING_BIT | GL_LINE_BIT)
        glDisable(GL_LIGHTING)
        glColor3f(1.0, 1.0, 1.0)

        # Bottom face
        glBegin(GL_LINE_LOOP)
        for idx in bottom:
            x, y, z = wc[idx]
            glVertex3f(x, y, z)
        glEnd()

        # Top face
        glBegin(GL_LINE_LOOP)
        for idx in top:
            x, y, z = wc[idx]
            glVertex3f(x, y, z)
        glEnd()

        # Vertical edges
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
        
    def get_local_corners(self):
        """8 corners of the local AABB cuboid defined by self.bounds."""
        if not hasattr(self, "bounds") or not self.bounds:
            return None
        min_x, max_x, min_y, max_y, min_z, max_z = self.bounds
        return [
            (min_x, min_y, min_z), (max_x, min_y, min_z),
            (max_x, min_y, max_z), (min_x, min_y, max_z),
            (min_x, max_y, min_z), (max_x, max_y, min_z),
            (max_x, max_y, max_z), (min_x, max_y, max_z),
        ]

    def get_world_bounds(self):
        """
        Transform the 8 local corners by scale and full rotation (rotX, yaw, rotZ), then translate.
        Returns the 8 world-space corners of the actual toppled cuboid.
        """
        local = self.get_local_corners()
        if local is None:
            return None

        sx, sy, sz = self.sizeX, self.sizeY, self.sizeZ
        ax = math.radians(getattr(self, "rotX", 0.0))
        ay = math.radians(getattr(self, "rotation", 0.0))
        az = math.radians(getattr(self, "rotZ", 0.0))

        cx, sxn = math.cos(ax), math.sin(ax)
        cy, syn = math.cos(ay), math.sin(ay)
        cz, szn = math.cos(az), math.sin(az)

        def rotate_xyz(x, y, z):
            # scale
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
        """Return the lowest Y among the cone's rotated bounding box corners."""
        corners = self.get_world_bounds()
        if not corners:
            return self.posY
        return min(y for (_, y, _) in corners)