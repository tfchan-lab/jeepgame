import random
import state
import config
import render.scene as scene
import objects.cone as cone
import objects.jeep as jeep

def initialize_game_objects():
    """Initializes all game objects and display lists."""
    # ───── Create Jeeps ─────
    state.jeep1_obj = jeep.jeep('p')
    state.jeep2_obj = jeep.jeep('g')
    state.jeep3_obj = jeep.jeep('r')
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