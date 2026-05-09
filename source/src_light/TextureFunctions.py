from OpenGL.GL import *
import PIL.Image as Image

def loadTexture(imageName):
    """
    Loads an image file and creates an OpenGL texture.
    Supports fallback to RGBA if RGBX fails.
    """
    try:
        texturedImage = Image.open(imageName)
        imgX, imgY = texturedImage.size
        img = texturedImage.tobytes("raw", "RGBX", 0, -1)
    except Exception as e:
        print(f"Texture load error for {imageName}: {e}")
        print("Switching to RGBA mode.")
        texturedImage = Image.open(imageName)
        imgX, imgY = texturedImage.size
        img = texturedImage.tobytes("raw", "RGBA", 0, -1)

    textureID = glGenTextures(1)
    glBindTexture(GL_TEXTURE_2D, textureID)

    # Texture wrapping and filtering
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_MIRRORED_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_MIRRORED_REPEAT)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
    glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)

    glPixelStorei(GL_UNPACK_ALIGNMENT, 1)

    # Upload texture to GPU
    glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, imgX, imgY, 0, GL_RGBA, GL_UNSIGNED_BYTE, img)

    return textureID

def loadAllTextures():
    return {
        "grass": loadTexture("grass.png"),
        "road": loadTexture("road2.png"),
        "panel": loadTexture("panel.png")
    }