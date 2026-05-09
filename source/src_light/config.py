# ──────────────── Window Settings ────────────────
WINDOW_WIDTH = 600
WINDOW_HEIGHT = 600
DISPLAY_MODES = ["Windowed", "Windowed Fullscreen", "Fullscreen"]
RESOLUTION_PRESETS = {
    "16:9": (1067, 620),
    "4:3": (800, 600),
    "1:1": (600, 600)
}
DEFAULT_RESOLUTION = "16:9"
DEFAULT_DISPLAY_MODE = "Windowed"

# ──────────────── Lighting Settings ────────────────
APPLY_LIGHTING = True
FOV = 30.0
ATTENUATION = 1.0

LIGHT0_POSITION = [0.0, 1.0, 1.0, 1.0]
LIGHT0_INTENSITY = [0.75, 0.75, 0.75, 0.25]

LIGHT1_POSITION = [0.0, 0.0, 0.0, 0.0]
LIGHT1_INTENSITY = [0.25, 0.25, 0.25, 0.25]

MATERIAL_AMBIENT = [1.0, 1.0, 1.0, 1.0]
MATERIAL_DIFFUSE = [0.5, 0.5, 0.5, 1.0]
MATERIAL_SPECULAR = [0.5, 0.5, 0.5, 1.0]
MATERIAL_SHININESS = 100.0

# ──────────────── Scene Settings ────────────────
LAND_HALF_WIDTH = 20
SCENE_DEPTH_MULTIPLIER = 10
GRAVITY = 9.8

# ──────────────── Camera Defaults ────────────────
DEFAULT_EYE_POS = (0.0, 2.0, 10.0)
DEFAULT_RADIUS = 10.0
DEFAULT_ANGLE = 0.0
DEFAULT_PHI = 0.0

# ──────────────── Game Items ────────────────
CONE_AMOUNT = 15
STAR_AMOUNT = 5
DIAMOND_AMOUNT = 1
COLLISION_RADIUS = 5.0

# ──────────────── Lighting Modes ────────────────
LIGHTING_MODES = {
    0: "Ambient Only",
    1: "Point Light",
    2: "Directional Light",
    3: "Spotlight"
}
DEFAULT_LIGHTING_MODE = 0

# ──────────────── Input Keys ────────────────
MOVEMENT_KEYS = [b"w", b"a", b"s", b"d"]

# ──────────────── Debug Flags ────────────────
VERBOSE = False