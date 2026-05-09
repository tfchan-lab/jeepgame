from OpenGL.GL import *
from OpenGL.GLUT import *
from OpenGL.GLU import *
import objects.ImportObject as ImportObject
import math

class course_clean:
    # Model components
    obj = 0

    # Display lists
    DL = 0

    # Bounds
    bounds = None

    # Position/orientation
    posX = 0.0
    posY = 0.0
    posZ = 0.0
    rotation = 0.0
    sizeX = 1.0
    sizeY = 1.0
    sizeZ = 1.0

    def __init__(self):
        """
        Initializes the course with its two mesh parts.
        """
        self.obj = ImportObject.ImportedObject("./objects/circuit_clean")

    def makeDisplayLists(self):
        """
        Loads both OBJ models and compiles them into OpenGL display lists.
        """
        # Load geometry
        self.obj.loadOBJ()

        # Compute bounds from mesh
        bounds = self.obj.compute_bounds()
        if bounds:
            self.bounds = bounds

        # Build display lists
        self.DL = glGenLists(1)
        glNewList(self.DL, GL_COMPILE)
        self.obj.drawObject()
        glEndList()

    def draw(self):
        """
        Draws the course.
        """
        glPushMatrix()
        glTranslatef(self.posX, self.posY, self.posZ)
        glRotatef(self.rotation, 0.0, 1.0, 0.0)
        glScalef(self.sizeX, self.sizeY, self.sizeZ)

        glCallList(self.DL)

        glPopMatrix()

    def draw_bounds(self):
        """
        Optional debug draw of the course bounding box.
        """
        if not self.bounds:
            return
        min_x, max_x, min_y, max_y, min_z, max_z = self.bounds
        corners = [
            (min_x, min_y, min_z), (max_x, min_y, min_z),
            (max_x, min_y, max_z), (min_x, min_y, max_z),
            (min_x, max_y, min_z), (max_x, max_y, min_z),
            (max_x, max_y, max_z), (min_x, max_y, max_z),
        ]
        bottom = [0,1,2,3]
        top    = [4,5,6,7]
        vertical_pairs = [(0,4),(1,5),(2,6),(3,7)]

        glPushAttrib(GL_ENABLE_BIT | GL_CURRENT_BIT | GL_LIGHTING_BIT | GL_LINE_BIT | GL_TEXTURE_BIT)
        glDisable(GL_LIGHTING)
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.5, 0.8, 1.0)  # light blue

        glBegin(GL_LINE_LOOP)
        for idx in bottom:
            glVertex3f(*corners[idx])
        glEnd()

        glBegin(GL_LINE_LOOP)
        for idx in top:
            glVertex3f(*corners[idx])
        glEnd()

        glBegin(GL_LINES)
        for i,j in vertical_pairs:
            glVertex3f(*corners[i])
            glVertex3f(*corners[j])
        glEnd()

        glPopAttrib()
        
    def compute_bounds(self):
        """
        Return axis-aligned bounding box of the course.
        Uses the ImportObject compute_bounds() for each part.
        """
        bounds = self.obj.compute_bounds()

        if bounds:
            min_x = bounds[0]
            max_x = bounds[1]
            min_y = bounds[2]
            max_y = bounds[3]
            min_z = mbounds[4]
            max_z = bounds[5]
            return (min_x, max_x, min_y, max_y, min_z, max_z)
        else:
            return None