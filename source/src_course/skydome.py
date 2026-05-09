# skydome.py
import math
from OpenGL.GL import *
import state

class Skydome:
    def __init__(self, texture_id, radius=500.0, stacks=32, slices=64):
        self.texture_id = texture_id
        self.radius = radius
        self.stacks = stacks
        self.slices = slices
        self.vertices = []   # [(x,y,z)]
        self.texcoords = []  # [(u,v)]
        self._build_mesh()

    def _build_mesh(self):
        # Hemisphere: theta in [0, pi/2], phi in [0, 2pi]
        # theta = elevation from horizon up; phi = azimuth
        r = self.radius
        S = self.stacks
        T = self.slices

        # Precompute vertex grid for (S+1) x (T+1)
        for i in range(S + 1):
            theta = (i / S) * (math.pi / 2.0)  # 0..pi/2 (top hemisphere)
            cos_t = math.cos(theta)
            sin_t = math.sin(theta)

            row_v = []
            row_uv = []
            for j in range(T + 1):
                phi = (j / T) * (2.0 * math.pi)  # 0..2pi
                cos_p = math.cos(phi)
                sin_p = math.sin(phi)

                x = r * cos_t * cos_p
                y = r * sin_t
                z = r * cos_t * sin_p

                # Texture coordinates: wrap azimuth across u, map elevation to v
                u = j / T
                v = 1.0 - (i / S)  # 1 at horizon, 0 at zenith

                row_v.append((x, y, z))
                row_uv.append((u, v))
            self.vertices.append(row_v)
            self.texcoords.append(row_uv)

    def draw(self):
        if not self.texture_id:
            return

        # Sky is self-lit; ensure visible inside
        glDisable(GL_LIGHTING)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.texture_id)

        # Force texture to be used directly, not tinted
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_REPLACE)
        glColor3f(1.0, 1.0, 1.0)

        # Prevent the dome from occluding the scene
        glDepthMask(GL_FALSE)

        # Ensure inside is visible regardless of winding/culling
        cull_enabled = glIsEnabled(GL_CULL_FACE)
        if cull_enabled:
            glDisable(GL_CULL_FACE)

        glPushMatrix()
        if hasattr(state, "camera_pos") and state.camera_pos:
            try:
                glTranslatef(*state.camera_pos)
            except Exception:
                pass

        # Draw latitude bands as triangle strips
        S = self.stacks
        T = self.slices
        for i in range(S):
            glBegin(GL_TRIANGLE_STRIP)
            for j in range(T + 1):
                # Upper vertex
                x2, y2, z2 = self.vertices[i + 1][j]
                u2, v2 = self.texcoords[i + 1][j]
                glTexCoord2f(u2, v2)
                glVertex3f(x2, y2, z2)

                # Lower vertex
                x1, y1, z1 = self.vertices[i][j]
                u1, v1 = self.texcoords[i][j]
                glTexCoord2f(u1, v1)
                glVertex3f(x1, y1, z1)
            glEnd()
        glPopMatrix()

        # Restore states
        if cull_enabled:
            glEnable(GL_CULL_FACE)
        glDepthMask(GL_TRUE)
        glDisable(GL_TEXTURE_2D)
        glEnable(GL_LIGHTING)

        # Restore texture environment for other objects
        glTexEnvi(GL_TEXTURE_ENV, GL_TEXTURE_ENV_MODE, GL_MODULATE)