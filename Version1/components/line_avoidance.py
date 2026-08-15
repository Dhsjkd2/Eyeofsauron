import math

LINE_SAFE_DIST_PX = 275.0
LINE_STOP_DIST_PX = 240.0

__all__ = ["apply_line_avoidance"]


def apply_line_avoidance(move_dir, move_pwr, line_points,
                          safe_dist=LINE_SAFE_DIST_PX, stop_dist=LINE_STOP_DIST_PX):
    if not line_points or move_pwr <= 0:
        return move_dir, move_pwr

    dx = move_pwr * math.cos(math.radians(move_dir))
    dy = move_pwr * math.sin(math.radians(move_dir))

    span = max(safe_dist - stop_dist, 1e-6)
    for point in line_points:
        if point.dist >= safe_dist:
            continue
        closeness = min(max((safe_dist - point.dist) / span, 0.0), 1.0)
        theta = math.radians(point.dir)
        ux, uy = math.cos(theta), math.sin(theta)  # unit vector toward this bit of line
        outward = dx * ux + dy * uy                # component of desired move heading into it
        if outward > 0:
            dx -= outward * closeness * ux
            dy -= outward * closeness * uy

    new_pwr = math.hypot(dx, dy)
    if new_pwr < 1e-6:
        return move_dir, 0.0
    new_dir = math.degrees(math.atan2(dy, dx)) % 360.0
    return new_dir, min(new_pwr, move_pwr)
