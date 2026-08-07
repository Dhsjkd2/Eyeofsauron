import math

# Distance (px) from the robot's own position at which boundary-line braking starts,
# and the distance at which it's fully stopped (no further motion toward the line).
# Both need field calibration - same as the tracker's line_min_radius/mirror_radius.
LINE_SAFE_DIST_PX = 270.0
LINE_STOP_DIST_PX = 225.0

__all__ = ["apply_line_avoidance"]


def apply_line_avoidance(move_dir, move_pwr, line_points,
                          safe_dist=LINE_SAFE_DIST_PX, stop_dist=LINE_STOP_DIST_PX):
    """
    Clamps a desired (move_dir deg, move_pwr) command so it never carries the robot
    further into any nearby detected boundary line, while leaving the tangential
    (along-the-line) component of motion untouched.

    For each detected line_points entry closer than `safe_dist`, the component of
    the desired movement vector pointing toward that bit of line is scaled down
    (linearly, based on how deep into the safe/stop band the line is) and
    subtracted out. Motion away from or alongside the line is never reduced.

    This needs no special case for "the ball is right next to the line" - the
    robot is still free to close in from a safe angle or slide along the boundary;
    it just can't be pushed past `stop_dist` from the line itself. A robot that's
    already inside the safe band (or resting against the line) degrades to the
    same formula rather than a separate branch.
    """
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
