from OpenGL.GL import *
import state

class Scene:
    """Static scene elements: axis lines only (road plane removed)."""

    axis_color = (0.5, 0.5, 0.5, 0.5)
    axis_length = 50

    def draw(self):
        self.draw_axis()

    def draw_axis(self):
        glColor4f(*self.axis_color)
        glBegin(GL_LINES)
        glVertex(-self.axis_length, 0, 0)
        glVertex(self.axis_length, 0, 0)
        glVertex(0, -self.axis_length, 0)
        glVertex(0, self.axis_length, 0)
        glVertex(0, 0, -self.axis_length)
        glVertex(0, 0, self.axis_length)
        glEnd()

def static_objects():
    """Adds static scene objects to the global object array."""
    state.object_array.append(Scene())
    print("Scene object appended.")