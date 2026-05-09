import math
import state
import config
import logic.gameflow as gameflow
import terrain

def dist_2d(pt1, pt2):
    """Computes Euclidean distance between two 2D points."""
    return math.sqrt((pt1[0] - pt2[0])**2 + (pt1[1] - pt2[1])**2)

def check_collisions():
    """Checks for collisions with cones, boundaries, diamond, and finish line."""
    # ───── Obstacle Collision ─────
    for obstacle in state.obstacle_coord:
        if dist_2d((state.jeep_obj.posX, state.jeep_obj.posZ), obstacle) <= config.COLLISION_RADIUS:
            state.over_reason = "You hit an obstacle!"
            gameflow.game_over()
            return

    # ───── Off-Road Detection ─────
    if abs(state.jeep_obj.posX) >= config.LAND_HALF_WIDTH:
        state.over_reason = "You ran off the road!"
        gameflow.game_over()
        return

    # ───── Diamond Bonus ─────
    if state.diamond_obj and not state.used_diamond:
        if dist_2d((state.jeep_obj.posX, state.jeep_obj.posZ),
                   (state.diamond_obj.posX, state.diamond_obj.posZ)) <= config.COLLISION_RADIUS:
            print("Diamond bonus!")
            state.count_time /= 2
            state.used_diamond = True

    # ───── Finish Line ─────
    if state.jeep_obj.posZ >= config.LAND_HALF_WIDTH * config.SCENE_DEPTH_MULTIPLIER:
        gameflow.game_success()

def resolve_object_collisions(dt):
    """
    OBB vs OBB collision on XZ using SAT with axes derived from each object's rotation.
    Resolves minimal penetration axis with impulse; adds cone torque.
    """
    objs = getattr(state, "dynamic_objects", [])
    n = len(objs)
    if n <= 1:
        return

    restitution = getattr(state, "restitution", 0.15)
    impulse_scale = getattr(state, "impulse_strength", 1.0)

    # Reset contact flags before checking
    for obj in objs:
        if hasattr(obj, "in_contact_with_jeep"):
            obj.in_contact_with_jeep = False

    for i in range(n):
        a = objs[i]
        for j in range(i + 1, n):
            b = objs[j]

            ac = a.get_world_bounds()
            bc = b.get_world_bounds()
            if not ac or not bc:
                continue

            # Project all corners to XZ
            a_pts = [(x, z) for (x, _, z) in ac]
            b_pts = [(x, z) for (x, _, z) in bc]

            # Derive XZ axes from object rotation
            (aux, auz), (avx, avz) = _get_xz_axes_from_object(a)
            (bux, buz), (bvx, bvz) = _get_xz_axes_from_object(b)
            axes = [(aux, auz), (avx, avz), (bux, buz), (bvx, bvz)]

            # Compute centroids
            acx = sum(p[0] for p in a_pts) / len(a_pts)
            acz = sum(p[1] for p in a_pts) / len(a_pts)
            bcx = sum(p[0] for p in b_pts) / len(b_pts)
            bcz = sum(p[1] for p in b_pts) / len(b_pts)

            # SAT test
            min_pen = float("inf")
            min_axis = None
            min_dir = 0.0
            separated = False
            for ax in axes:
                a_min, a_max = _project_pts_on_axis(a_pts, ax)
                b_min, b_max = _project_pts_on_axis(b_pts, ax)
                if not _overlap_1d(a_min, a_max, b_min, b_max):
                    separated = True
                    break
                pen = min(a_max - b_min, b_max - a_min)
                if pen < min_pen:
                    min_pen = pen
                    pa = acx * ax[0] + acz * ax[1]
                    pb = bcx * ax[0] + bcz * ax[1]
                    min_dir = 1.0 if pb > pa else -1.0
                    min_axis = ax

            if separated or min_axis is None or min_pen <= 0.0:
                continue

            # Mark cone contact with jeep
            for obj, other in ((a, b), (b, a)):
                if getattr(other, "__class__", None).__name__.lower() == "jeep" and \
                   getattr(obj, "__class__", None).__name__.lower() == "cone":
                    obj.in_contact_with_jeep = True

            # Normal on XZ
            nx, nz = min_axis[0] * min_dir, min_axis[1] * min_dir

            # Relative velocity along normal
            rvx = getattr(a, "velX", 0.0) - getattr(b, "velX", 0.0)
            rvz = getattr(a, "velZ", 0.0) - getattr(b, "velZ", 0.0)
            rel_vel_n = rvx * nx + rvz * nz

            wa = max(getattr(a, "weight", 1.0), 1e-6)
            wb = max(getattr(b, "weight", 1.0), 1e-6)
            inv_ma = 1.0 / wa
            inv_mb = 1.0 / wb
            denom = inv_ma + inv_mb

            # Positional correction
            percent = 0.7
            slop = 0.005
            corr = max(min_pen - slop, 0.0) * percent
            if denom > 0.0:
                a.posX -= corr * nx * (inv_ma / denom)
                a.posZ -= corr * nz * (inv_ma / denom)
                b.posX += corr * nx * (inv_mb / denom)
                b.posZ += corr * nz * (inv_mb / denom)

            # Impulse if closing
            if rel_vel_n < 0.0 and denom > 0.0:
                j_imp = -(1.0 + restitution) * rel_vel_n
                j_imp /= denom
                j_imp *= impulse_scale
                a.apply_impulse(j_imp * nx * inv_ma, 0.0, j_imp * nz * inv_ma)
                b.apply_impulse(-j_imp * nx * inv_mb, 0.0, -j_imp * nz * inv_mb)

            # Cone torque (unchanged)
            for obj, other in ((a, b), (b, a)):
                if hasattr(obj, "apply_torque"):
                    ox = other.posX - obj.posX
                    oz = other.posZ - obj.posZ
                    torque_scale = 0.05
                    tx = oz * torque_scale
                    tz = -ox * torque_scale
                    obj.apply_torque(tx, tz)

def _get_xz_axes_from_object(obj):
    """
    Returns two orthonormal XZ axes (u, v) representing the object's OBB footprint.
    For jeep: yaw only via obj.rotation.
    For cone: yaw + topple via obj.rotX and obj.rotZ if present.
    The axes are built by transforming local unit axes (1,0,0) and (0,0,1).
    """
    # Gather rotations
    rot_y = math.radians(getattr(obj, "rotation", 0.0))
    rot_x = math.radians(getattr(obj, "rotX", 0.0)) if hasattr(obj, "rotX") else 0.0
    rot_z = math.radians(getattr(obj, "rotZ", 0.0)) if hasattr(obj, "rotZ") else 0.0

    cx, sx = math.cos(rot_x), math.sin(rot_x)
    cy, sy = math.cos(rot_y), math.sin(rot_y)
    cz, sz = math.cos(rot_z), math.sin(rot_z)

    def rotate_xyz(x, y, z):
        # Rz
        x2 = cz * x - sz * y
        y2 = sz * x + cz * y
        z2 = z
        # Rx
        x3 = x2
        y3 = cx * y2 - sx * z2
        z3 = sx * y2 + cx * z2
        # Ry
        xr = cy * x3 + sy * z3
        yr = y3
        zr = -sy * x3 + cy * z3
        return xr, yr, zr

    # Transform local X and Z unit axes
    x_world = rotate_xyz(1.0, 0.0, 0.0)  # (X,Y,Z)
    z_world = rotate_xyz(0.0, 0.0, 1.0)

    # Project to XZ plane and normalize
    ux, uz = x_world[0], x_world[2]
    vx, vz = z_world[0], z_world[2]

    u_len = math.sqrt(ux * ux + uz * uz) or 1.0
    v_len = math.sqrt(vx * vx + vz * vz) or 1.0
    ux /= u_len; uz /= u_len
    vx /= v_len; vz /= v_len

    # Ensure orthonormal by recomputing v as perpendicular to u if needed
    # (in practice, rotated unit axes are orthonormal already)
    return (ux, uz), (vx, vz)

def _project_pts_on_axis(pts_xz, ax):
    axx, azz = ax
    mins = float('inf'); maxs = -float('inf')
    for x, z in pts_xz:
        p = x * axx + z * azz
        if p < mins: mins = p
        if p > maxs: maxs = p
    return mins, maxs

def _overlap_1d(a_min, a_max, b_min, b_max):
    return not (a_max < b_min or b_max < a_min)

def resolve_floor_collisions():
    """
    Clamp dynamic objects to terrain floor so they don't clip through.
    Uses each object's rotated bounding box to find its lowest corner,
    and compares against bilinear‑interpolated terrain height.
    """
    for obj in getattr(state, "dynamic_objects", []):
        corners = obj.get_world_bounds()
        if not corners:
            continue

        # Lowest Y of the rotated cuboid
        min_y = min(y for (_, y, _) in corners)

        # Interpolated terrain height at the object's XZ
        terrain_y = state.terrain.get_height(obj.posX, obj.posZ)

        if min_y < terrain_y:
            # Shift object upward so lowest corner sits on terrain
            delta = terrain_y - min_y
            obj.posY += delta

            # Stop downward velocity
            if hasattr(obj, "velY"):
                obj.velY = max(obj.velY, 0.0)

def update_physics(dt):
    """
    Integrate simple physics for all dynamic objects:
    - Apply gravity to vertical velocity
    - Integrate position
    - Then resolve collisions (object-object and floor)
    """
    objs = getattr(state, "dynamic_objects", [])
    if not objs:
        return

    for obj in objs:
        # Gravity
        if hasattr(obj, "velY"):
            obj.velY -= config.GRAVITY * dt
            obj.posY += obj.velY * dt

        # Horizontal integration (already handled elsewhere if you have drive logic)
        if hasattr(obj, "velX"):
            obj.posX += obj.velX * dt
        if hasattr(obj, "velZ"):
            obj.posZ += obj.velZ * dt

    # Resolve collisions after integration
    resolve_object_collisions(dt)
    resolve_floor_collisions()