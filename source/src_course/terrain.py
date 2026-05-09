from OpenGL.GL import *
import numpy as np
import math
import state

class Terrain:
    def __init__(self, width, depth, scale=1.0, lod_steps=(1, 2, 4), lod_ranges=None):
        """
        Heightmap terrain centered at world origin, rendered via VBOs with LOD.
        """
        self.width  = int(width)
        self.depth  = int(depth)
        self.scale  = float(scale)

        self.heights = np.zeros((self.depth, self.width), dtype=np.float32)
        self.ribbons = []  # list of (x0, z0, x1, z1) world-space rectangles

        # Center the terrain around (0,0) in world
        self.origin_x = -0.5 * self.width * self.scale
        self.origin_z = -0.5 * self.depth * self.scale

        # CPU-side caches
        self.positions = None
        self.normals   = None
        self.texcoords = None

        # GL buffers
        self.vbo_positions = None
        self.vbo_normals   = None
        self.vbo_texcoords = None

        # LOD index buffers
        self.lod_steps   = tuple(sorted(set(int(s) for s in lod_steps if int(s) >= 1)))
        self.ebo_indices = {}
        self.index_counts = {}

        # LOD selection config
        self.lod_ranges = lod_ranges or [(0.0, 75.0, 1), (75.0, 150.0, 2), (150.0, 1e9, 4)]
        
        """
        # --- Build heightmap with flat + uphill road ---
        slope_start = int(0.4 * self.depth)   # where slope begins
        slope_end   = int(0.6 * self.depth)   # where slope ends
        slope_height = 20.0                   # total rise in world units

        for z in range(self.depth):
            for x in range(self.width):
                if z < slope_start:
                    h = 0.0
                elif z > slope_end:
                    h = slope_height
                else:
                    # Smooth interpolation between flat and slope
                    t = (z - slope_start) / float(slope_end - slope_start)
                    # Use smoothstep for bilinear-like easing
                    t = t * t * (3 - 2 * t)
                    h = slope_height * t
                self.heights[z, x] = h
        """

        # Build and upload
        self._rebuild_cpu_arrays()
        self._upload_gpu_static()
        self._build_all_lod_indices()

    # ---------- Public API ----------

    def set_height(self, x, z, h):
        """Set height at grid coordinate (x,z), rebuild normals and re-upload."""
        if 0 <= x < self.width and 0 <= z < self.depth:
            self.heights[z, x] = float(h)
            self._rebuild_cpu_arrays()
            self._upload_gpu_static()
            self._build_all_lod_indices()  # topology unchanged, normals updated

    def sculpt_rect(self, x0, z0, x1, z1, h):
        """Fill a rectangular region with height h, then re-upload."""
        x0, x1 = max(0, min(x0, x1)), min(self.width - 1, max(x0, x1))
        z0, z1 = max(0, min(z0, z1)), min(self.depth - 1, max(z0, z1))
        self.heights[z0:z1+1, x0:x1+1] = float(h)
        self._rebuild_cpu_arrays()
        self._upload_gpu_static()
        self._build_all_lod_indices()
        
    def sculpt_from_course_faces(self, course_obj, smooth_passes=1):
        """
        Stamp the course mesh faces into the terrain heightmap.
        Optionally run smoothing passes to blend the circuit into terrain.
        """
        sx, sy, sz = course_obj.sizeX, course_obj.sizeY, course_obj.sizeZ
        rot = math.radians(course_obj.rotation)
        cos_r, sin_r = math.cos(rot), math.sin(rot)

        for face in course_obj.obj.faces:
            if face[0] == -1:  # skip material markers
                continue
            if len(face) < 3:
                continue
            pts = []
            for v_idx, _, _ in face:
                vx, vy, vz = course_obj.obj.verts[v_idx]

                # Scale
                x = vx * course_obj.sizeX
                y = vy * course_obj.sizeY + course_obj.posY
                z = vz * course_obj.sizeZ

                # Rotation around Y
                rot = math.radians(course_obj.rotation)
                cos_r, sin_r = math.cos(rot), math.sin(rot)
                wx = course_obj.posX + cos_r * x + sin_r * z
                wz = course_obj.posZ - sin_r * x + cos_r * z
                wy = y

                pts.append((wx, wy, wz))
            if len(pts) >= 3:
                self._rasterize_triangle(pts[:3])

        # optional smoothing
        for _ in range(smooth_passes):
            self._smooth_heights()

        # rebuild buffers
        self._rebuild_cpu_arrays()
        self._upload_gpu_static()
        self._build_all_lod_indices()


    def _rasterize_triangle(self, pts):
        """
        Rasterize a triangle defined by 3 world-space points (wx, wy, wz).
        """
        (x0, y0, z0), (x1, y1, z1), (x2, y2, z2) = pts

        def world_to_grid(wx, wz):
            gx = int((wx - self.origin_x) / self.scale)
            gz = int((wz - self.origin_z) / self.scale)
            return gx, gz

        g0x, g0z = world_to_grid(x0, z0)
        g1x, g1z = world_to_grid(x1, z1)
        g2x, g2z = world_to_grid(x2, z2)

        min_x = max(min(g0x, g1x, g2x), 0)
        max_x = min(max(g0x, g1x, g2x), self.width - 1)
        min_z = max(min(g0z, g1z, g2z), 0)
        max_z = min(max(g0z, g1z, g2z), self.depth - 1)

        def barycentric(px, pz):
            denom = (z1 - z2)*(x0 - x2) + (x2 - x1)*(z0 - z2)
            if abs(denom) < 1e-8:
                return -1, -1, -1
            w0 = ((z1 - z2)*(px - x2) + (x2 - x1)*(pz - z2)) / denom
            w1 = ((z2 - z0)*(px - x2) + (x0 - x2)*(pz - z2)) / denom
            w2 = 1.0 - w0 - w1
            return w0, w1, w2

        for gz in range(min_z, max_z + 1):
            for gx in range(min_x, max_x + 1):
                wx = self.origin_x + gx * self.scale
                wz = self.origin_z + gz * self.scale
                w0, w1, w2 = barycentric(wx, wz)
                if w0 >= 0 and w1 >= 0 and w2 >= 0:
                    wy = w0*y0 + w1*y1 + w2*y2
                    self.heights[gz, gx] = wy


    def _smooth_heights(self):
        """
        Simple smoothing pass: replace each cell with the average of itself + neighbors.
        """
        H = self.heights
        newH = H.copy()
        for z in range(1, self.depth-1):
            for x in range(1, self.width-1):
                newH[z, x] = (
                    H[z, x] +
                    H[z-1, x] + H[z+1, x] +
                    H[z, x-1] + H[z, x+1]
                ) / 5.0
        self.heights = newH

    def set_lod_ranges(self, lod_ranges):
        """Replace LOD distance ranges; list of (min_dist, max_dist, step)."""
        self.lod_ranges = lod_ranges

    def get_height(self, world_x, world_z):
        """
        Sample terrain height at world coordinates (world_x, world_z).
        Uses bilinear interpolation of the four nearest grid vertices.
        """
        # Convert to local grid coordinates
        local_x = (world_x - self.origin_x) / self.scale
        local_z = (world_z - self.origin_z) / self.scale

        xi = int(math.floor(local_x))
        zi = int(math.floor(local_z))

        # Clamp to terrain bounds
        if xi < 0 or zi < 0 or xi >= self.width - 1 or zi >= self.depth - 1:
            return 0.0

        # Fractional offsets within the cell
        fx = local_x - xi
        fz = local_z - zi

        # Heights at the four corners of the cell
        h00 = float(self.heights[zi,     xi])
        h10 = float(self.heights[zi,     xi+1])
        h01 = float(self.heights[zi+1,   xi])
        h11 = float(self.heights[zi+1,   xi+1])

        # Bilinear interpolation
        h0 = h00 * (1 - fx) + h10 * fx
        h1 = h01 * (1 - fx) + h11 * fx
        h  = h0 * (1 - fz) + h1 * fz

        return h
        
    def get_normal(self, world_x, world_z):
        """
        Approximate terrain normal at (x,z) using height samples around the point.
        Returns a normalized 3D vector (nx, ny, nz).
        """
        # Sample 2D gradients via central differences
        eps = self.scale
        hL = self.get_height(world_x - eps, world_z)
        hR = self.get_height(world_x + eps, world_z)
        hD = self.get_height(world_x, world_z - eps)
        hU = self.get_height(world_x, world_z + eps)

        dhdx = (hR - hL) / (2.0 * eps)
        dhdz = (hU - hD) / (2.0 * eps)

        nx, ny, nz = -dhdx, 1.0, -dhdz
        length = math.sqrt(nx*nx + ny*ny + nz*nz) or 1.0
        return (nx/length, ny/length, nz/length)
        
    def draw(self):
        if not state.lighting_mode == 5: # Only render the actual terrain in depth visualization mode
            return
        # --- existing terrain draw ---
        step = self._select_lod_step()
        ebo = self.ebo_indices.get(step)
        count = self.index_counts.get(step, 0)
        if ebo is None or count == 0 or self.vbo_positions is None:
            return

        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, state.road_texture_id)
        glTexEnvf(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)

        glEnable(GL_LIGHTING)
        glEnable(GL_COLOR_MATERIAL)
        glColorMaterial(GL_FRONT, GL_AMBIENT_AND_DIFFUSE)
        glColor3f(1.0, 1.0, 1.0)

        glEnableClientState(GL_VERTEX_ARRAY)
        glEnableClientState(GL_NORMAL_ARRAY)
        glEnableClientState(GL_TEXTURE_COORD_ARRAY)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_positions)
        glVertexPointer(3, GL_FLOAT, 0, None)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_normals)
        glNormalPointer(GL_FLOAT, 0, None)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_texcoords)
        glTexCoordPointer(2, GL_FLOAT, 0, None)

        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
        glDrawElements(GL_TRIANGLES, count, GL_UNSIGNED_INT, None)

        glBindBuffer(GL_ARRAY_BUFFER, 0)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        glDisableClientState(GL_TEXTURE_COORD_ARRAY)
        glDisableClientState(GL_NORMAL_ARRAY)
        glDisableClientState(GL_VERTEX_ARRAY)
        glDisable(GL_COLOR_MATERIAL)
        glDisable(GL_TEXTURE_2D)

        # --- ribbon overlay pass ---
        if self.ribbons:
            glEnable(GL_LIGHTING)
            glEnable(GL_COLOR_MATERIAL)
            glColorMaterial(GL_FRONT, GL_AMBIENT_AND_DIFFUSE)
            glEnable(GL_TEXTURE_2D)
            glBindTexture(GL_TEXTURE_2D, state.ribbon_texture_id)

            glColor3f(0.6, 1.0, 0.6)  # tint

            glEnable(GL_POLYGON_OFFSET_FILL)
            glPolygonOffset(-1.0, -1.0)

            for (x0, z0, x1, z1) in self.ribbons:
                y0 = self.get_height(x0, z0)
                y1 = self.get_height(x1, z1)
                y = 0.5 * (y0 + y1)

                # Flat upward normal so spotlight can illuminate
                glBegin(GL_QUADS)
                glNormal3f(0.0, 1.0, 0.0)
                glTexCoord2f(0.0, 0.0); glVertex3f(x0, y, z0)
                glTexCoord2f(1.0, 0.0); glVertex3f(x1, y, z0)
                glTexCoord2f(1.0, 1.0); glVertex3f(x1, y, z1)
                glTexCoord2f(0.0, 1.0); glVertex3f(x0, y, z1)
                glEnd()

            glDisable(GL_POLYGON_OFFSET_FILL)
            glDisable(GL_TEXTURE_2D)
            glDisable(GL_COLOR_MATERIAL)
        
    def add_ribbon(self, x0, z0, x1, z1):
        """Add an acceleration ribbon defined by world-space rectangle."""
        self.ribbons.append((x0, z0, x1, z1))
        
    def is_on_ribbon(self, obj):
        """Return True if obj (e.g. jeep) overlaps any ribbon rectangle."""
        for (x0, z0, x1, z1) in self.ribbons:
            if x0 <= obj.posX <= x1 and z0 <= obj.posZ <= z1:
                return True
        return False

    # ---------- Internal: CPU arrays ----------

    def _rebuild_cpu_arrays(self):
        """Build positions, normals, texcoords (shared across LODs)."""
        W, D, S = self.width, self.depth, self.scale

        xs = np.arange(W, dtype=np.float32)
        zs = np.arange(D, dtype=np.float32)
        Xg, Zg = np.meshgrid(xs, zs, indexing='xy')

        Xw = self.origin_x + Xg * S
        Zw = self.origin_z + Zg * S
        Yw = self.heights

        self.positions = np.stack([Xw, Yw, Zw], axis=-1).astype(np.float32).reshape(-1, 3)

        U = Xg / float(W)
        V = Zg / float(D)
        self.texcoords = np.stack([U, V], axis=-1).astype(np.float32).reshape(-1, 2)

        # Normals via differences
        dhdx = np.zeros_like(Yw, dtype=np.float32)
        dhdz = np.zeros_like(Yw, dtype=np.float32)
        dhdx[:, 1:-1] = (Yw[:, 2:] - Yw[:, :-2]) / (2.0 * S)
        dhdx[:, 0]    = (Yw[:, 1]  - Yw[:, 0])    / (1.0 * S)
        dhdx[:, -1]   = (Yw[:, -1] - Yw[:, -2])   / (1.0 * S)
        dhdz[1:-1, :] = (Yw[2:, :] - Yw[:-2, :])  / (2.0 * S)
        dhdz[0, :]    = (Yw[1, :]  - Yw[0, :])    / (1.0 * S)
        dhdz[-1, :]   = (Yw[-1, :] - Yw[-2, :])   / (1.0 * S)

        nx = -dhdx
        ny = np.ones_like(Yw, dtype=np.float32)
        nz = -dhdz
        norm = np.sqrt(nx*nx + ny*ny + nz*nz)
        norm[norm == 0.0] = 1.0
        nx /= norm; ny /= norm; nz /= norm
        self.normals = np.stack([nx, ny, nz], axis=-1).astype(np.float32).reshape(-1, 3)

    # ---------- Internal: GPU static buffers ----------

    def _upload_gpu_static(self):
        """Create/update VBOs for positions, normals, texcoords."""
        if self.vbo_positions is None:
            self.vbo_positions = glGenBuffers(1)
            self.vbo_normals   = glGenBuffers(1)
            self.vbo_texcoords = glGenBuffers(1)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_positions)
        glBufferData(GL_ARRAY_BUFFER, self.positions.nbytes, self.positions, GL_STATIC_DRAW)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_normals)
        glBufferData(GL_ARRAY_BUFFER, self.normals.nbytes, self.normals, GL_STATIC_DRAW)

        glBindBuffer(GL_ARRAY_BUFFER, self.vbo_texcoords)
        glBufferData(GL_ARRAY_BUFFER, self.texcoords.nbytes, self.texcoords, GL_STATIC_DRAW)

        glBindBuffer(GL_ARRAY_BUFFER, 0)

    # ---------- Internal: LOD indices ----------

    def _build_all_lod_indices(self):
        """Create EBOs for all configured lod_steps."""
        # Release previous EBOs (optional: keep and overwrite)
        for step, ebo in list(self.ebo_indices.items()):
            try:
                glDeleteBuffers(1, [ebo])
            except Exception:
                pass
        self.ebo_indices.clear()
        self.index_counts.clear()

        for step in self.lod_steps:
            ebo, count = self._build_lod_indices(step)
            self.ebo_indices[step] = ebo
            self.index_counts[step] = count

    def _build_lod_indices(self, step):
        """
        Build an index buffer for a grid decimated by 'step'.
        We connect vertices at stride 'step' to form larger quads.
        """
        W, D = self.width, self.depth
        s = int(step)
        # The last usable x/z in decimated grid should not exceed W-1/D-1
        max_x = ((W - 1) // s) * s
        max_z = ((D - 1) // s) * s

        idx = []
        # Iterate decimated cells
        z = 0
        while z < max_z:
            base_z  = z * W
            base_zs = (z + s) * W
            x = 0
            while x < max_x:
                v00 = base_z  + x
                v10 = base_z  + (x + s)
                v01 = base_zs + x
                v11 = base_zs + (x + s)
                # Triangles of the decimated quad
                idx.extend([v00, v10, v01])
                idx.extend([v10, v11, v01])
                x += s
            z += s

        indices = np.array(idx, dtype=np.uint32)
        ebo = glGenBuffers(1)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, ebo)
        glBufferData(GL_ELEMENT_ARRAY_BUFFER, indices.nbytes, indices, GL_STATIC_DRAW)
        glBindBuffer(GL_ELEMENT_ARRAY_BUFFER, 0)
        return ebo, indices.size

    # ---------- Internal: LOD selection ----------

    def _select_lod_step(self):
        """
        Pick an LOD step based on distance from the camera eye to the terrain center.
        If camera position is not available in state, approximate with jeep position.
        """
        center_x = self.origin_x + 0.5 * self.width * self.scale
        center_z = self.origin_z + 0.5 * self.depth * self.scale

        # Try to read camera eye from state; if unavailable, use jeep position
        eye_x = getattr(state, 'camera_eye_x', None)
        eye_y = getattr(state, 'camera_eye_y', None)
        eye_z = getattr(state, 'camera_eye_z', None)

        if eye_x is None or eye_z is None:
            eye_x = getattr(state.jeep_obj, 'posX', 0.0)
            eye_z = getattr(state.jeep_obj, 'posZ', 0.0)

        dx = (eye_x - center_x)
        dz = (eye_z - center_z)
        dist = math.sqrt(dx*dx + dz*dz)

        # Find matching range
        step = self.lod_steps[0]
        for (dmin, dmax, s) in self.lod_ranges:
            if dmin <= dist < dmax:
                step = int(s)
                break
        # Safety: if step not in prebuilt list, fall back
        if step not in self.ebo_indices:
            step = self.lod_steps[0]
        return step

def apply_collision(obj, terrain):
    corners = obj.get_world_bounds()
    if not corners:
        return

    ground_h = terrain.get_height(obj.posX, obj.posZ)
    min_y = min(y for (_, y, _) in corners)
    penetration = ground_h - min_y

    if penetration > 0.0:
        obj.posY += penetration
        if hasattr(obj, "velY") and obj.velY < 0.0:
            obj.velY = 0.0

    # --- Face contact torque for cones ---
    if getattr(obj, "__class__", None).__name__.lower() == "cone":
        touching_floor = penetration > 0.0 or abs(min_y - ground_h) < 1e-2
        free_of_jeep = not getattr(obj, "in_contact_with_jeep", False)

        if touching_floor and free_of_jeep:
            apply_face_contact_torque(obj, terrain)

    # --- Ribbon slowdown for jeep ---
    if getattr(obj, "__class__", None).__name__.lower() == "jeep":
        if terrain.is_on_ribbon(obj):
            # Apply slowdown factor directly to velocity
            obj.velX *= 0.5
            obj.velZ *= 0.5

def apply_face_contact_torque(obj, terrain, strength=0.4):
    """
    Apply a gentle torque so the cone's base face settles flat.
    Strength is scaled down if the cone is still moving fast.
    """
    # Desired orientation: base face down (world up)
    desired_up = (0.0, 1.0, 0.0)

    # Current up from rotX/rotZ
    ax = math.radians(getattr(obj, "rotX", 0.0))
    az = math.radians(getattr(obj, "rotZ", 0.0))
    ux = -math.sin(az) * math.cos(ax)
    uy =  math.cos(az) * math.cos(ax)
    uz =  math.sin(ax)

    # Cross product between current up and desired up
    cx = uy * desired_up[2] - uz * desired_up[1]
    cz = ux * desired_up[1] - uy * desired_up[0]

    # Scale torque by motion speed so it doesn’t fight gravity too much
    speed = abs(obj.velX) + abs(obj.velY) + abs(obj.velZ)
    ang_speed = abs(obj.angVelX) + abs(obj.angVelZ)
    factor = 1.0 / (1.0 + speed + ang_speed)

    if hasattr(obj, "angVelX"):
        obj.angVelX += strength * cx * factor
    if hasattr(obj, "angVelZ"):
        obj.angVelZ += strength * cz * factor