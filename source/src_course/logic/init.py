import random
import state
import config
import render.scene as scene
import objects.cone as cone
import objects.jeep as jeep
import objects.course as course
import objects.course_clean as course_clean

def initialize_game_objects():
    """Initializes all game objects and display lists."""
    # ───── Create Course ─────
    state.course_obj = course.course()
    state.course_obj.makeDisplayLists()
    state.course_obj.posX = 0
    state.course_obj.posY = 0
    state.course_obj.posZ = 0
    state.course_obj.sizeX = 10.0
    state.course_obj.sizeY = 10.0
    state.course_obj.sizeZ = 10.0
    state.course_obj.rotation = 0
    
    state.course_clean_obj = course_clean.course_clean()
    state.course_clean_obj.makeDisplayLists()
    state.course_clean_obj.posX = 0.0
    state.course_clean_obj.posY = 0.0
    state.course_clean_obj.posZ = -123.5
    state.course_clean_obj.sizeX = 10.0
    state.course_clean_obj.sizeY = 10.0
    state.course_clean_obj.sizeZ = 10.0
    state.course_clean_obj.rotation = 0.0
    
    # ───── Create Jeeps ─────
    state.jeep1_obj = jeep.jeep('p') # Purple
    state.jeep2_obj = jeep.jeep('g') # Green
    state.jeep3_obj = jeep.jeep('r') # Red
    state.all_jeeps = [state.jeep1_obj, state.jeep2_obj, state.jeep3_obj]
    state.jeep_obj = state.all_jeeps[state.jeep_num]

    for j in state.all_jeeps:
        j.makeDisplayLists()

    # ───── Generate Cones ─────
    for _ in range(config.CONE_AMOUNT):
        x = random.randint(-config.LAND_HALF_WIDTH, config.LAND_HALF_WIDTH)
        z = random.randint(10, config.LAND_HALF_WIDTH * config.SCENE_DEPTH_MULTIPLIER)
        add_cone(x, z)

    for c in state.all_cones:
        c.makeDisplayLists()

    # ───── Register Dynamic Objects for Physics ─────
    state.dynamic_objects = []
    if state.jeep_obj:
        state.dynamic_objects.append(state.jeep_obj)
    state.dynamic_objects.extend(state.all_cones)

    # ───── Static Scene ─────
    scene.static_objects()

def add_cone(x, z):
    """Adds a cone obstacle and stores its position."""
    new_cone = cone.cone(x, z)
    state.all_cones.append(new_cone)
    state.obstacle_coord.append((x, z))