from OpenGL.GL import *
from OpenGL.GLUT import *

def draw_text_bitmap(text, x, y):
    """Renders 2D bitmap text at the specified screen coordinates."""
    glRasterPos2f(x, y)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))

def text3d(text, x, y, z):
    """Renders 3D bitmap text at the specified world coordinates."""
    glRasterPos3f(x, y, z)
    for ch in text:
        glutBitmapCharacter(GLUT_BITMAP_HELVETICA_18, ord(ch))