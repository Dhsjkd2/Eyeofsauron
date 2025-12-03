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
    a = 0.0111 #Mirror Equation
    c = 115 #Camera Heights
    m = 60 #Mirror Height
    cot_t = 1 / math.tan(theta)
    expr = cot_t - math.sqrt(cot_t**2 - 4*a*c)
    p = expr/(2*a)
    q = a*(expr / 2*a)**2 + c + m
    theta2 = math.atan(expr)
    d = q*math.tan(2*(theta2)+theta)+p
    return d

def compute_vector(center, x, y):
    _, theta = get_distance(center, x, y)
    balldir = get_angle(center, x, y)
    truedist = distance_equation(theta)
    x_comp = math.cos(math.radians(balldir))
    y_comp = math.sin(math.radians(balldir))
    return balldir, truedist, x_comp, y_comp

def compute_goal(center, x, y):
    heading, _, _, _ = compute_vector(center, x, y)
    return heading