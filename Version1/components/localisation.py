"""
Robot field localisation from goal range/bearing.

Estimates the robot's (x, y) position on the field from distance+direction
readings to whichever goal(s) are currently visible, then derives an estimated
direction/distance to the *nearest boundary edge* from known field geometry.
This is meant to be cross-checked against (not replace) the vision-based
white-line detection in tracker.py -- goal-based localisation degrades near
the goal itself (steep viewing angle, occlusion) and vision-based line
detection has its own blind spots (see the line-avoidance work elsewhere in
this repo), so combining the two should be more robust than either alone.

Field geometry defaults are taken from the RoboCupJunior Soccer Vision field
specification:
  https://robocup-junior.github.io/soccer-rules/master/field_specification.html
    - playing field: 158 cm x 219 cm (bounded by the white line itself)
    - goals: 60 cm wide, centred on each of the two 158 cm ends, with the
      goal posts sitting directly over the boundary line (i.e. the line is
      "open" across the goal mouth, not a wall to avoid there)
Re-measure and override FIELD_WIDTH/FIELD_LENGTH/GOAL_WIDTH below if the
practice field doesn't match regulation size -- the bench/practice area used
earlier in this project clearly wasn't full regulation dimensions.

UNIT WARNING: attackgoaldist/defencegoaldist (and this module's FIELD_* /
GOAL_WIDTH constants) need to be in the same distance unit. The existing
goal-distance pipeline (geometry.py: distance_equation) does not obviously
output calibrated centimetres -- its thresholds elsewhere in the codebase
(e.g. "< 8000") don't correspond to plausible cm values on a ~2 m field.
DIST_UNIT_SCALE below converts FIELD_*/GOAL_WIDTH (defined in cm) into
whatever unit attackgoaldist/defencegoaldist actually report. It defaults to
1.0 (i.e. "assume they already match") -- this is almost certainly wrong and
needs calibrating on the real robot: park it at a known distance from a goal,
compare the reported goaldist to the measured cm distance, and set
DIST_UNIT_SCALE = reported_goaldist / measured_cm.

YAW/BEARING WARNING: estimate_position() assumes `yaw` and the goal `dir`
fields share the same zero-reference and rotation sign (both degrees,
counter-clockwise positive), matching the cos/sin convention already used for
move_dir in line_avoidance.py. This is unverified against real telemetry --
confirm it before trusting the output, a sign/offset error here will silently
mirror or rotate the estimated position.
"""
import math
from dataclasses import dataclass
from typing import Optional

from .state import LinePoint

__all__ = [
    "FIELD_WIDTH", "FIELD_LENGTH", "GOAL_WIDTH", "DIST_UNIT_SCALE",
    "attackgoaldir", "attackgoaldist", "defencegoaldir", "defencegoaldist",
    "RobotFieldPosition", "estimate_position", "estimate_line_point",
    "update_localisation", "LAST_POSITION", "LAST_LINE_ESTIMATE",
]

# ---- Field geometry (cm), RCJ Soccer Vision spec -- see module docstring ----
FIELD_WIDTH = 158.0   # short side, goals mounted here -- the field-frame x-axis
FIELD_LENGTH = 219.0  # long side, direction of play -- the field-frame y-axis
GOAL_WIDTH = 60.0     # centred on each short (FIELD_WIDTH) wall

FIELD_HALF_WIDTH = FIELD_WIDTH / 2.0
FIELD_HALF_LENGTH = FIELD_LENGTH / 2.0
GOAL_HALF_WIDTH = GOAL_WIDTH / 2.0

# NEEDS CALIBRATION ON THE REAL ROBOT -- see UNIT WARNING above.
DIST_UNIT_SCALE = 1.0


# ---- attack/defence goal accessors, same naming + signature as PassiveAttack ----
def attackgoaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
    if target_yellow and yellowgoal_found:
        return yellowdir
    elif target_blue and bluegoal_found:
        return bluedir
    return 0.0


def attackgoaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found):
    if target_yellow and yellowgoal_found:
        return yellowdist
    elif target_blue and bluegoal_found:
        return bluedist
    return 0.0


def defencegoaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found):
    if target_yellow and yellowgoal_found:
        return bluedir
    elif target_blue and bluegoal_found:
        return yellowdir
    return 0.0


def defencegoaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found):
    if target_yellow and yellowgoal_found:
        return bluedist
    elif target_blue and bluegoal_found:
        return yellowdist
    return 0.0


@dataclass
class RobotFieldPosition:
    x: float = 0.0     # +/- across the field (cm), 0 = centreline between the side walls
    y: float = 0.0     # +/- along the field (cm), +y = toward the attack goal
    valid: bool = False  # False if neither goal was visible enough to estimate


# Module-level results other files can read directly, e.g.:
#   from components import localisation
#   pos = localisation.LAST_POSITION
# (import the module, not these names with `from x import y` -- that binds a
# stale snapshot at import time instead of tracking updates.)
LAST_POSITION = RobotFieldPosition()
LAST_LINE_ESTIMATE: Optional[LinePoint] = None


def estimate_position(yaw: float,
                       attack_dir: float, attack_dist: float, attack_found: bool,
                       defence_dir: float, defence_dist: float, defence_found: bool) -> RobotFieldPosition:
    """
    Triangulate robot (x, y) from range+bearing to whichever goal(s) are
    visible. The attack goal is fixed at field position (0, +FIELD_HALF_LENGTH)
    and the defence goal at (0, -FIELD_HALF_LENGTH) -- "attack" always means
    whichever goal is currently targeted, matching attackgoaldir/attackgoaldist
    above, not a fixed yellow/blue side.

    If both goals are visible the two independent estimates are averaged
    (cheap noise reduction); if only one is visible that one is used alone.
    """
    estimates = []

    if attack_found and attack_dist > 0:
        dist = attack_dist * DIST_UNIT_SCALE
        bearing = math.radians(yaw + attack_dir)
        estimates.append((0.0 - dist * math.cos(bearing),
                           FIELD_HALF_LENGTH - dist * math.sin(bearing)))

    if defence_found and defence_dist > 0:
        dist = defence_dist * DIST_UNIT_SCALE
        bearing = math.radians(yaw + defence_dir)
        estimates.append((0.0 - dist * math.cos(bearing),
                           -FIELD_HALF_LENGTH - dist * math.sin(bearing)))

    if not estimates:
        return RobotFieldPosition(x=LAST_POSITION.x, y=LAST_POSITION.y, valid=False)

    x = sum(e[0] for e in estimates) / len(estimates)
    y = sum(e[1] for e in estimates) / len(estimates)
    return RobotFieldPosition(x=x, y=y, valid=True)


def estimate_line_point(pos: RobotFieldPosition, yaw: float) -> Optional[LinePoint]:
    """
    Given a valid position estimate, return a LinePoint (same dir/dist shape as
    tracker.py's vision_line_points) pointing at the nearest boundary edge --
    for fusing with or sanity-checking the vision-based white-line detection.

    The two goal-mouth walls are treated as "open" near the goal itself (the
    line runs under the posts, not across the mouth), matching the field spec.
    Returns None if there's no valid position to work from.
    """
    if not pos.valid:
        return None

    candidates = []
    candidates.append((FIELD_HALF_WIDTH - pos.x, 0.0))     # +x side wall
    candidates.append((FIELD_HALF_WIDTH + pos.x, 180.0))   # -x side wall

    if abs(pos.x) > GOAL_HALF_WIDTH:
        candidates.append((FIELD_HALF_LENGTH - pos.y, 90.0))    # attack-goal wall
        candidates.append((FIELD_HALF_LENGTH + pos.y, 270.0))   # defence-goal wall

    dist, abs_dir = min(candidates, key=lambda c: c[0])
    dist = dist / DIST_UNIT_SCALE if DIST_UNIT_SCALE else dist
    robot_relative_dir = (abs_dir - yaw) % 360.0
    return LinePoint(dir=robot_relative_dir, dist=dist)


def update_localisation(data_struct, data_lock) -> RobotFieldPosition:
    """
    Reads goal telemetry off the shared data_struct, updates the module-level
    LAST_POSITION / LAST_LINE_ESTIMATE, and prints them. Purely informational --
    does not feed into vision_line_points or line avoidance. Call this once
    per tick; it's wired into StateMachine.update().
    """
    global LAST_POSITION, LAST_LINE_ESTIMATE

    with data_lock:
        yaw = float(data_struct.yaw)
        target_yellow = data_struct.target_yellow
        target_blue = data_struct.target_blue
        yellowdir = float(data_struct.goal_yellow.dir)
        bluedir = float(data_struct.goal_blue.dir)
        yellowdist = float(data_struct.goal_yellow.dist)
        bluedist = float(data_struct.goal_blue.dist)
        yellowgoal_found = data_struct.goal_yellow.found
        bluegoal_found = data_struct.goal_blue.found

    a_dir = attackgoaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found)
    a_dist = attackgoaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found)
    a_found = (target_yellow and yellowgoal_found) or (target_blue and bluegoal_found)

    d_dir = defencegoaldir(target_yellow, target_blue, yellowdir, bluedir, yellowgoal_found, bluegoal_found)
    d_dist = defencegoaldist(target_yellow, target_blue, yellowdist, bluedist, yellowgoal_found, bluegoal_found)
    d_found = (target_yellow and bluegoal_found) or (target_blue and yellowgoal_found)

    pos = estimate_position(yaw, a_dir, a_dist, a_found, d_dir, d_dist, d_found)
    LAST_POSITION = pos
    LAST_LINE_ESTIMATE = estimate_line_point(pos, yaw)

    if LAST_LINE_ESTIMATE is not None:
        print(f"[localisation] pos=({pos.x:.1f}, {pos.y:.1f}) "
              f"line_estimate=(dir={LAST_LINE_ESTIMATE.dir:.1f}, dist={LAST_LINE_ESTIMATE.dist:.1f})")
    else:
        print(f"[localisation] pos=INVALID (no goal visible) -- no line estimate this tick")

    return pos
