import math

def dist_2d(pt1, pt2):
    """Computes Euclidean distance between two 2D points."""
    return math.sqrt((pt1[0] - pt2[0])**2 + (pt1[1] - pt2[1])**2)

def clamp(value, min_val, max_val):
    """Clamps a value between min and max."""
    return max(min_val, min(value, max_val))

def normalize_vec3(v):
    """Normalizes a 3D vector."""
    length = math.sqrt(sum(c**2 for c in v))
    return [c / length for c in v] if length != 0 else [0.0, 0.0, 0.0]

def deg_to_rad(degrees):
    """Converts degrees to radians."""
    return degrees * math.pi / 180.0

def rad_to_deg(radians):
    """Converts radians to degrees."""
    return radians * 180.0 / math.pi