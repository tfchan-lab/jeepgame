from OpenGL.GL import *
from PIL import Image
import state

def load_texture(image_path):
    """Loads an image file and creates an OpenGL texture."""
    image = Image.open(image_path)
    try:
        img_x, img_y = image.size
        img_data = image.tobytes("raw", "RGBX", 0, -1)
        format = GL_RGBA
    except Exception:
        print("Error loading RGBX format. Switching to RGB.")
        img_x, img_y = image.size
        img_data = image.tobytes("raw", "RGB", 0, -1)
        format = GL_RGB

    texture_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture_id)

    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_MIRRORED_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_MIRRORED_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)

    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)
    glTexImage2D(GL_TEXTURE_2D, 0, 3, img_x, img_y, 0, format, GL_UNSIGNED_BYTE, img_data)

    return texture_id
    
def _make_empty_texture():
    texture_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, texture_id)
    data = (GLubyte * 4)(*[255, 255, 255, 255])  # RGBA 1x1 white
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, 1, 1, 0, GL_RGBA, GL_UNSIGNED_BYTE, data)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP)
    glBindTexture(GL_TEXTURE_2D, 0)
    return texture_id
    
def init_depth_texture():
    # Only reallocate if size changed
    if state.depth_width == state.window_width and state.depth_height == state.window_height:
        return  # no change, keep existing texture/FBO

    # Clean up old resources
    if state.depth_tex_id:
        glDeleteTextures([state.depth_tex_id])
    if state.depth_fbo:
        glDeleteFramebuffers(1, [state.depth_fbo])

    # Allocate new texture
    state.depth_tex_id = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, state.depth_tex_id)
    glTexImage2D(GL_TEXTURE_2D, 0, GL_DEPTH_COMPONENT,
                 state.window_width, state.window_height, 0,
                 GL_DEPTH_COMPONENT, GL_UNSIGNED_BYTE, None)

    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_COMPARE_MODE, GL_NONE)

    # Create FBO
    state.depth_fbo = glGenFramebuffers(1)
    glBindFramebuffer(GL_FRAMEBUFFER, state.depth_fbo)
    glFramebufferTexture2D(GL_FRAMEBUFFER, GL_DEPTH_ATTACHMENT,
                           GL_TEXTURE_2D, state.depth_tex_id, 0)

    glDrawBuffer(GL_NONE)
    glReadBuffer(GL_NONE)

    status = glCheckFramebufferStatus(GL_FRAMEBUFFER)
    if status != GL_FRAMEBUFFER_COMPLETE:
        raise RuntimeError("Depth FBO incomplete")

    glBindFramebuffer(GL_FRAMEBUFFER, 0)

    # Update stored dimensions
    state.depth_width  = state.window_width
    state.depth_height = state.window_height

def load_scene_textures():
    # Loads all scene textures
    state.road_texture_id = load_texture("./img/road2.png")
    state.sky_texture_id = load_texture("./img/sky_texture.png")
    state.ribbon_texture_id = load_texture("./img/grass.png")
    state.dash_texture_id = load_texture("./img/olg_dash3.png")
    state.empty_texture_id = _make_empty_texture()
    
    # Loads depth texture and initialize FBO
    init_depth_texture()