# ──────────────── Game State ────────────────
begin_time = 0
count_time = 0
score = 0
final_score = 0
can_start = False
tick_time = 0
prev_time = 0
delta_seconds = 0.0
used_diamond = False

# ──────────────── Input State ────────────────
key_state = {
    b"w": False,
    b"s": False,
    b"a": False,
    b"d": False,
    b"b": False
}

# Mouse drag deltas
mouse_dx = 0.0
mouse_dy = 0.0

# Sensitivity baseline multiplier
MOUSE_SENSITIVITY = 1.0 

# ──────────────── Camera State ────────────────
eye_x, eye_y, eye_z = 0.0, 2.0, 10.0
mid_down = False
top_view = False
behind_view = False
now_x, now_y = 0.0, 0.0
angle = 0.0
radius = 10.0
phi = 0.0
centered = True
game_terrain = None

# Camera projection parameters
camera_near = 0.1
camera_far  = 100.0

# ──────────────── Window State ────────────────
main_win = 0
help_window = False
help_win = 0
lighting_window = False
lighting_win = 0
resolution_window = False
resolution_win = 0
current_resolution = "1:1"
current_display_mode = "Windowed"
suppress_reshape = False

# Definition values of framebuffer and depthbuffer should not be the same or `textures.init_depth_texture()` breaks
window_width = 600
window_height = 600
depth_width  = 0
depth_height = 0

# ──────────────── Lighting State ────────────────
lighting_mode = 0

# User-adjustable light intensities
ambient_strength = 0.5
rear_light_strength = 0.5
spotlight_strength = 0.5
sunlight_strength = 0.5

# ──────────────── Physics Params ────────────────
physics_enabled = True
impulse_strength = 1.0        # global scale for collision impulses
restitution = 0.15            # bounciness on impact (0 = stick, 1 = elastic)
friction_ground = 0.98        # per-frame ground friction multiplier

# ──────────────── Object References ────────────────
object_array = []
all_cones = []
all_stars = []
obstacle_coord = []
reward_coord = []
jeep1_obj = None
jeep2_obj = None
jeep3_obj = None
all_jeeps = []
jeep_num = 0
jeep_obj = None
diamond_obj = None
course_obj = None
course_clean_obj = None

# ──────────────── Dynamic Objects ────────────────
# This list will be populated during initialization (e.g. in main.py setup)
dynamic_objects = []


# ──────────────── Collision Detection ────────────────
ck_sense = 5.0
over_reason = ""

# ──────────────── Texture Handles ────────────────
road_texture_id = None
sky_texture_id = None
ribbon_texture_id = None
empty_texture_id = None

# ──────────────── Shader States ────────────────
# --- Phong resources ---
phong_program = None
u_diffuseTex = None
u_lightEnabled = None
light_enabled = [0] * 8  # mirror of enabled lights (GL_LIGHT0..7)
u_useTexture = None

# --- Depth resources ---
# Texture object ids
depth_tex_id = None
depth_fbo    = None

# Shader program + uniform locations
depth_program   = None
u_depthTex_loc  = None
u_near_loc      = None
u_far_loc       = None

# ──────────────── Debug States ────────────────
debug_draw_bounds = False
debug_draw_wireframes = False
in_title_mode = True
title_start_time = 0.0
last_light_change = 0.0