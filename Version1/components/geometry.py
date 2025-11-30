import math

def get_distance(center, x, y):
    dx = x - center[0]
    dy = y - center[1]
    dist = math.hypot(dx, dy) / 19.6
    adj = 0.0111 * (dist ** 2) + 67
    theta = math.atan2(dist, adj)
    return dist, theta

def get_angle(center, x, y):
    dx = x - center[0]
    dy = y - center[1]
    angle = (math.degrees(math.atan2(dy, dx)) + 360) % 360
    return (angle + 90) % 360

def distance_equation(theta):
    cot = 1 / math.tan(theta)
    expr = cot - math.sqrt(cot**2 - 2.975)
    return ((expr / 0.0444)**2 + 175.2) * math.tan(2 * math.atan(expr) + theta) + (expr / 0.0222)

def compute_vector(center, x, y):
    _, theta = get_distance(center, x, y)
    balldir = get_angle(center, x, y)
    truedist = distance_equation(theta)
    x_comp = math.cos(math.radians(balldir))
    y_comp = math.sin(math.radians(balldir))
    return balldir, truedist, x_comp, y_comp