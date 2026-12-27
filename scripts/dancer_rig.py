"""Rig for the banner dancer, an original silhouette.

Choreography over one 16 s loop: run in, grand jete, land, salute, double
pirouette, arabesque, finale leap, bow, run out. She wears a strapless dress
with a short front, ruffles and two long tails, and has a wavy bob.

Standard library only. `banner(...)` returns the SVG pieces for the profile
banner; run the file to write a preview of the dancer alone:
    python3 scripts/dancer_rig.py out.svg

How it stays fluid:
  * legs are solved with two-bone IK, and planted feet are locked to the floor
  * keys are joined with a monotone cubic, so joints ease in and out without overshoot
  * the pelvis follows a real parabola while airborne
  * forearms and hands trail the shoulders by a few frames
  * hair, ruffles and skirt tails are simulated, so they lag, swing and settle
  * a turn mirrors the joints through the body axis while widths stay full
"""
import math
import pathlib
import sys

T, FPS = 16.0, 20
GROUND = 362
THIGH, SHIN, FOOT = 50, 50, 17
# (take off, land, height of the arc)
FLIGHTS = [(2.15, 3.15, 112), (9.50, 10.60, 62)]

RUN_A = (14, 0, 0, (36, 94), (-42, 92), 80, 20, (-40, 10), (45, 95), 0)
PASS_A = (12, 0, 0, (2, 98), (-10, 62), 90, 10, (0, 55), (5, 60), 0)
RUN_B = (14, 0, 0, (-42, 92), (36, 94), 20, 80, (45, 95), (-40, 10), 0)
PASS_B = (12, 0, 0, (-10, 62), (2, 98), 10, 90, (5, 60), (0, 55), 0)
SALUTE = (-4, -15, 18, (2, 99), (-14, 94), 88, 38, (168, 188), (-52, -12))
ARABESQUE = (40, -14, 26, (-2, 98), (-106, 99), 88, -100, (112, 122), (-78, -86), 2)

# t, pelvis x, pelvis y (0 while airborne), lean, arch, head,
# near leg (angle, reach), far leg (angle, reach), near foot, far foot,
# near arm (upper, fore), far arm (upper, fore), turns
# Angles in degrees: 0 points down, 90 forward, 180 up.
KEYS = [
    (1.00, -90, 266, *RUN_A), (1.22, -30, 258, *PASS_A), (1.44, 30, 266, *RUN_B), (1.66, 90, 258, *PASS_B),
    (1.92, 162, 276, 18, 4, -4, (-38, 80), (26, 88), 30, 90, (-55, -30), (-35, 0), 0),
    (2.15, 228, 258, 6, -4, 4, (58, 96), (-30, 99), 75, 35, (40, 85), (-20, 20), 0),
    (2.38, 305, 0, 0, -9, 10, (86, 99), (-70, 99), 88, -55, (88, 100), (-95, -110), 0),
    (2.64, 392, 0, -6, -16, 16, (98, 99), (-102, 99), 97, -95, (104, 112), (-128, -146), 0),
    (2.92, 485, 0, 0, -10, 8, (68, 99), (-92, 99), 70, -85, (100, 118), (-110, -122), 0),
    (3.15, 560, 268, 8, -4, 0, (20, 96), (-72, 98), 75, -60, (80, 108), (-92, -96), 0),
    (3.40, 594, 290, 18, 2, -6, (8, 76), (-66, 96), 90, -48, (62, 92), (-84, -74), 0),
    (3.78, 604, 264, 2, -6, 6, (2, 97), (-30, 92), 88, 25, (110, 160), (-60, -30), 0),
    (4.15, 606, 258, *SALUTE, 0), (4.85, 607, 260, *SALUTE, 0),
    # pirouette: passe leg, arms open, two full turns
    (5.22, 606, 274, 6, -2, 0, (4, 90), (-12, 86), 85, 30, (75, 100), (-75, -100), 0),
    (5.55, 606, 258, 0, -6, 8, (0, 100), (48, 58), 75, 10, (95, 150), (-95, -150), 0.28),
    (6.30, 606, 256, 0, -8, 10, (0, 100), (50, 56), 75, 10, (150, 182), (-150, -182), 1.25),
    (6.95, 606, 260, 2, -4, 4, (0, 99), (24, 70), 80, 20, (100, 120), (-100, -120), 2),
    (7.60, 606, 262, *ARABESQUE), (8.50, 606, 261, *ARABESQUE),
    (9.15, 606, 292, 14, 4, -8, (12, 72), (-20, 74), 90, 55, (35, 55), (-35, -55), 2),
    (9.50, 606, 256, 0, -6, 6, (4, 99), (-6, 99), 30, 20, (95, 140), (-95, -140), 2),
    (10.05, 606, 0, -10, -22, 26, (68, 56), (-108, 98), 10, -102, (162, 176), (-166, -180), 2),
    (10.60, 606, 270, 6, -2, 0, (6, 94), (-30, 90), 85, 40, (90, 110), (-90, -110), 2),
    (10.90, 606, 292, 16, 4, -8, (10, 74), (-42, 80), 90, 30, (60, 80), (-60, -80), 2),
    (11.55, 606, 260, -4, -14, 16, (2, 99), (-22, 92), 88, 30, (150, 168), (-100, -132), 2),
    # curtsy
    (12.35, 606, 290, 24, 8, -18, (14, 78), (-36, 84), 88, 25, (62, 40), (-72, -95), 2),
    (13.20, 606, 260, -3, -10, 12, (2, 99), (-16, 94), 88, 35, (35, 110), (-50, -15), 2),
    (13.95, 626, 274, 14, 2, 0, (30, 90), (-24, 90), 85, 30, (40, 80), (-20, 25), 2),
    (14.22, 704, 258, *PASS_A[:-1], 2), (14.46, 776, 266, *RUN_B[:-1], 2), (14.70, 848, 258, *PASS_B[:-1], 2),
    (14.94, 920, 266, *RUN_A[:-1], 2), (15.18, 992, 258, *PASS_A[:-1], 2), (15.60, 1110, 266, *RUN_B[:-1], 2),
]
# (leg, from, to): while planted, the ankle does not slide.
PLANTS = [(1, 1.90, 2.17), (0, 3.15, 5.05), (0, 7.45, 9.45), (0, 10.60, 13.75)]


def pchip(points, t):
    """Monotone cubic through [(t, value)]: smooth, and never past a key."""
    ts, vs = [p[0] for p in points], [p[1] for p in points]
    if t <= ts[0]:
        return vs[0] + (t - ts[0]) * (vs[1] - vs[0]) / (ts[1] - ts[0])
    if t >= ts[-1]:
        return vs[-1]
    i = max(k for k in range(len(ts) - 1) if ts[k] <= t)

    def slope(k):
        if k == 0 or k == len(ts) - 1:
            a = 0 if k == 0 else k - 1
            return (vs[a + 1] - vs[a]) / (ts[a + 1] - ts[a])
        d0 = (vs[k] - vs[k - 1]) / (ts[k] - ts[k - 1])
        d1 = (vs[k + 1] - vs[k]) / (ts[k + 1] - ts[k])
        return 0 if d0 * d1 <= 0 else 2 * d0 * d1 / (d0 + d1)

    h = ts[i + 1] - ts[i]
    u = (t - ts[i]) / h
    u2, u3 = u * u, u * u * u
    return ((2 * u3 - 3 * u2 + 1) * vs[i] + (u3 - 2 * u2 + u) * h * slope(i)
            + (-2 * u3 + 3 * u2) * vs[i + 1] + (u3 - u2) * h * slope(i + 1))


def channel(t, col, sub=None):
    if t >= KEYS[-1][0]:
        t = KEYS[-1][0]
    return pchip([(k[0], k[col] if sub is None else k[col][sub]) for k in KEYS], t)


def pelvis(t):
    x = channel(t, 1)
    ground_keys = [(k[0], k[2]) for k in KEYS if k[2]]
    for off, on, lift in FLIGHTS:
        if off < t < on:
            u = (t - off) / (on - off)
            y0, y1 = pchip(ground_keys, off), pchip(ground_keys, on)
            return x, y0 + (y1 - y0) * u - 4 * lift * u * (1 - u)
    return x, pchip(ground_keys, min(t, KEYS[-1][0]))


def vec(angle, length=1.0):
    a = math.radians(angle)
    return math.sin(a) * length, math.cos(a) * length


def add(p, q):
    return p[0] + q[0], p[1] + q[1]


def solve_leg(hip, target):
    dx, dy = target[0] - hip[0], target[1] - hip[1]
    d = max(8.0, min(math.hypot(dx, dy), THIGH + SHIN - 0.05))
    base = math.degrees(math.atan2(dx, dy))
    bend = math.degrees(math.acos((THIGH**2 + d * d - SHIN**2) / (2 * THIGH * d)))
    knee = add(hip, vec(base + bend, THIGH))
    ankle = add(hip, vec(base, d))
    shin = math.atan2(ankle[0] - knee[0], ankle[1] - knee[1])
    return knee, (knee[0] + math.sin(shin) * SHIN, knee[1] + math.cos(shin) * SHIN)


def free_ankle(t, leg):
    col = 6 + leg
    return add(pelvis(t), vec(channel(t, col, 0), channel(t, col, 1)))


def ankle_target(t, leg):
    target = free_ankle(t, leg)
    for which, a, b in PLANTS:
        if which == leg and a - 0.12 < t < b + 0.12:
            lock = free_ankle(a, leg)[0], GROUND - 8
            w = max(0.0, min(1.0, (t - a + 0.12) / 0.12, (b + 0.12 - t) / 0.12))
            w = w * w * (3 - 2 * w)
            target = tuple(f + (l - f) * w for f, l in zip(target, lock))
    return target[0], min(target[1], GROUND - 8)


def skeleton(t):
    """Every joint at time t. Index 0 is the near side, 1 the far side."""
    s = {"pelvis": pelvis(t)}
    breath = math.sin(t * 4.2) * (1.6 if 3.15 < t < 3.95 else 0)
    lean, arch = channel(t, 3), channel(t, 4) + breath
    s["waist"] = add(s["pelvis"], vec(180 - lean, 19))
    s["chest"] = add(s["waist"], vec(180 - lean - arch * 0.6, 21))
    s["shoulder"] = add(s["chest"], vec(180 - lean - arch, 13))
    s["neck"] = add(s["shoulder"], vec(180 - lean - arch * 0.7, 7))
    s["head_angle"] = lean + channel(t - 0.04, 5) * -0.8
    s["head"] = add(s["neck"], vec(180 - s["head_angle"] * 0.7, 17))
    for leg in (0, 1):
        hip = add(s["pelvis"], (2 - 4 * leg, 0))
        knee, ankle = solve_leg(hip, ankle_target(t, leg))
        foot = channel(t, 8 + leg)
        toe = add(ankle, vec(foot, FOOT))
        if toe[1] > GROUND:
            toe = toe[0], GROUND
        s[f"leg{leg}"] = [hip, knee, ankle, toe]
    for arm in (0, 1):
        col = 10 + arm
        root = add(s["shoulder"], (1 - 4 * arm, 1))
        upper, fore = channel(t, col, 0), channel(t - 0.055, col, 1)
        hand = channel(t - 0.11, col, 1)
        elbow = add(root, vec(upper, 29))
        wrist = add(elbow, vec(fore, 28))
        s[f"arm{arm}"] = [root, elbow, wrist, add(wrist, vec(hand, 10))]
        s[f"aim{arm}"] = hand
    # a turn: every joint swings through the vertical axis of the body
    k = math.cos(math.tau * channel(t, 12))
    axis = s["pelvis"][0]
    swung = lambda p: (axis + (p[0] - axis) * k, p[1])
    for name in ("pelvis", "waist", "chest", "shoulder", "neck", "head"):
        s[name] = swung(s[name])
    for name in ("leg0", "leg1", "arm0", "arm1"):
        s[name] = [swung(p) for p in s[name]]
    s["k"] = k
    s["face"] = math.copysign(max(.55, abs(k)), k)
    return s


# ---------------------------------------------------------------- secondary motion
CHAINS = {
    # name: (segments, segment length, rest angle, follow, gravity, stiffness, drag)
    # two long skirt tails and the ruffled bustle
    "tail_far": (9, 18, -4, 0.30, 950, 0.0012, 0.979),
    "tail_near": (9, 17, -48, 0.20, 620, 0.0008, 0.982),
    "bustle": (3, 14, -72, 0.25, 420, 0.0120, 0.975),
    # short wavy locks
    "lock_top": (4, 9, -42, 0.0, 420, 0.0170, 0.975),
    "lock_back": (4, 9, -24, 0.0, 460, 0.0150, 0.975),
    "lock_low": (4, 8, -6, 0.0, 480, 0.0170, 0.975),
    "lock_side": (4, 8, 4, 0.0, 480, 0.0220, 0.972),
}
# where each chain starts: on the head (turns with it) or on the hips
ON_HEAD = {"lock_top": (-16, -8), "lock_back": (-17, 1), "lock_low": (-11, 8), "lock_side": (-3, 6)}
ON_HIPS = {"tail_far": (-4, -5), "tail_near": (-8, -8), "bustle": (-6, -6)}


def place(shape, origin, angle):
    c, s = math.cos(angle), math.sin(angle)
    return [(origin[0] + x * c - y * s, origin[1] + x * s + y * c) for x, y in shape]


def on_head(shape, s):
    """Points given relative to a right-facing head, turned and tilted with it."""
    face = s["face"]
    return place([(x * face, y) for x, y in shape], s["head"], math.radians(s["head_angle"] * face))


def anchor(name, s):
    if name in ON_HEAD:
        return on_head([ON_HEAD[name]], s)[0]
    x, y = ON_HIPS[name]
    return add(s["pelvis"], (x * s["k"], y))


def thigh_angle(s, leg):
    hip, knee = s[f"leg{leg}"][:2]
    return math.degrees(math.atan2(knee[0] - hip[0], knee[1] - hip[1]))


def rest_angle(name, s):
    _, _, rest, follow, *_ = CHAINS[name]
    return rest * s["k"] + thigh_angle(s, 1) * follow


def simulate(times):
    dt, start = 1 / 240, -1.0
    s = skeleton(start)
    state = {}
    for name, (n, length, *_) in CHAINS.items():
        a = anchor(name, s)
        pts = [add(a, vec(rest_angle(name, s), length * i)) for i in range(n + 1)]
        state[name] = [pts, list(pts)]
    out, t, pending = [], start, list(times)
    while pending:
        s = skeleton(t)
        for name, (n, length, _, _, gravity, stiff, drag) in CHAINS.items():
            pts, prev = state[name]
            pts[0] = anchor(name, s)
            angle = rest_angle(name, s)
            for i in range(1, n + 1):
                p = pts[i]
                vx, vy = (p[0] - prev[i][0]) * drag, (p[1] - prev[i][1]) * drag
                prev[i] = p
                goal = add(pts[i - 1], vec(angle, length))
                dx, dy = p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]
                d = math.hypot(dx, dy) or 1
                way = math.degrees(math.atan2(dx, dy))
                if name.startswith("tail"):
                    # a tail stays behind her and bends gently, so it never knots
                    if i > 1:
                        above = math.degrees(math.atan2(pts[i - 1][0] - pts[i - 2][0], pts[i - 1][1] - pts[i - 2][1]))
                        way = above + max(-13, min(13, (way - above + 180) % 360 - 180))
                    # ease back behind her, on whichever side that now is
                    side = 1 if s["k"] >= 0 else -1
                    back = max(-132, min(22, way * side)) * side
                    way += ((back - way + 180) % 360 - 180) * .025
                step = vec(way, length)
                pts[i] = (pts[i - 1][0] + step[0], min(pts[i - 1][1] + step[1], GROUND))
        if t >= pending[0] - 1e-9:
            out.append({name: list(v[0]) for name, v in state.items()})
            pending.pop(0)
        t += dt
    return out


# ---------------------------------------------------------------- silhouette
def path(v):
    """Smooth closed curve through half-pixel integer vertices, with a fixed command count."""
    mid = lambda a, b: ((a[0] + b[0]) // 2, (a[1] + b[1]) // 2)
    at = mid(v[-1], v[0])
    d = f"M{at[0]} {at[1]}q"
    for i, p in enumerate(v):
        end = mid(p, v[(i + 1) % len(v)])
        d += f"{p[0] - at[0]} {p[1] - at[1]} {end[0] - at[0]} {end[1] - at[1]} "
        at = end
    return d.rstrip().replace(" -", "-") + "z"


def resample(points, per):
    out = []
    for a, b in zip(points, points[1:]):
        out += [(a[0] + (b[0] - a[0]) * k / per, a[1] + (b[1] - a[1]) * k / per) for k in range(per)]
    return out + [points[-1]]


def tube(joints, left, right, per=2, wave=0.0):
    """A limb, lock or fabric strip as one outline. Widths are given per joint, for each side."""
    pts = resample(joints, per)
    wl, wr = resample([(w, 0) for w in left], per), resample([(w, 0) for w in right], per)
    a, b = [], []
    for i, p in enumerate(pts):
        q, r = pts[max(i - 1, 0)], pts[min(i + 1, len(pts) - 1)]
        dx, dy = r[0] - q[0], r[1] - q[1]
        d = math.hypot(dx, dy) or 1
        nx, ny = -dy / d, dx / d
        curl = wave * math.sin(i * 1.45) * min(i / 3, 1)
        p = p[0] + nx * curl, p[1] + ny * curl
        a.append((p[0] + nx * wl[i][0], p[1] + ny * wl[i][0]))
        b.append((p[0] - nx * wr[i][0], p[1] - ny * wr[i][0]))
    return a + b[::-1]


def sharp(vertices):
    """Double every vertex so the smoothing keeps a corner."""
    return [v for v in vertices for _ in (0, 1)]


HEAD = [(-2, -15), (6, -14), (10, -9), (10, -4), (10.5, -1), (13.2, 3), (10.5, 4.5), (11, 7), (9.5, 8),
        (9.5, 11), (5, 12.5), (0, 10), (-6, 8), (-12, 3), (-15, -5), (-12, -12)]
# Shoulder-length wavy bob with a fringe: crown, back volume, then the fringe over the brow.
HAIR = [(12, -5), (13, -11), (9, -17), (1, -21), (-9, -20), (-17, -15), (-21, -7), (-19, -1), (-23, 5),
        (-19, 10), (-20, 16), (-14, 14), (-10, 17), (-8, 10), (-5, 6), (-6, -1), (-2, -7), (2, -5),
        (4, -9), (7, -6), (9, -9), (10, -4)]
# A short sawn-off shotgun, pointing along +x from the grip.
GUN = [(-8, 1), (-4, -4), (3, -6), (34, -6), (34, 0), (13, 0), (11, 3), (2, 3), (-4, 11), (-12, 9), (-5, 3)]

WINE, RED, DEEP, GOLD, FAR_GOLD = "#2e090f", "#c0262f", "#7c141d", "#d9aa9b", "#8f6a62"


def shapes(s, c):
    """Ordered far to near. Returns (fill or None for the silhouette black, vertices)."""
    out = []
    k = s["k"]

    def add_shape(fill, vertices):
        out.append((fill, [(round(x * 2), round(y * 2)) for x, y in vertices]))

    def arm(i):
        a = s[f"arm{i}"]
        aim, side = gun_aim(s, i)
        gun = [(x * 1.15, y * 1.15 * side) for x, y in GUN]
        add_shape(None, tube(a, [4.8, 3.0, 1.9, 1.2], [4.8, 3.2, 1.9, 1.2]))
        add_shape(GOLD if i == 0 else FAR_GOLD, place(sharp(gun), a[2], aim))

    def leg(i):
        hip, knee, ankle, toe = s[f"leg{i}"]
        calf = (knee[0] + (ankle[0] - knee[0]) * .3, knee[1] + (ankle[1] - knee[1]) * .3)
        thigh = (hip[0] + (knee[0] - hip[0]) * .35, hip[1] + (knee[1] - hip[1]) * .35)
        back, front = [9.6, 9, 4.5, 6.6, 2.6, .7], [8.6, 7.6, 4.8, 3.9, 2.5, 1.1]
        add_shape(None, tube([hip, thigh, knee, calf, ankle, toe], *((back, front) if k >= 0 else (front, back))))
        dx, dy = toe[0] - ankle[0], toe[1] - ankle[1]
        d = math.hypot(dx, dy) or 1
        ux, uy = dx / d, dy / d
        nx, ny = (-uy, ux) if k >= 0 else (uy, -ux)
        tip = (ankle[0] + nx * 12 - ux * 4, min(ankle[1] + ny * 12 - uy * 4, GROUND))
        add_shape(None, [(ankle[0] - ux * 4, ankle[1] - uy * 4), tip, tip, (ankle[0] + ux * 3, ankle[1] + uy * 3)])
        # red sole and an ankle strap
        add_shape(RED, tube([(ankle[0] + nx * 4, ankle[1] + ny * 4), (toe[0] + nx * 1.5, toe[1] + ny * 1.5)], [1.1, .5], [1.1, .5]))
        add_shape(RED, tube([(ankle[0] - nx * 3.4 - ux * 2, ankle[1] - ny * 3.4 - uy * 2),
                             (ankle[0] + nx * 3.4, ankle[1] + ny * 3.4)], [.9, .9], [.9, .9]))

    def lock(name, fill, width, shift=0.0):
        pts = [(x - shift * i / 4, y + shift * i / 4) for i, (x, y) in enumerate(c[name])]
        add_shape(fill, tube(pts, [width, width * 1.15, width * .8, width * .75, .3],
                             [width * .8, width * .7, width, width * .5, .3], 2, 2.6))

    # red underside of the hair, peeking out below the black locks
    lock("lock_back", RED, 5.6, 6)
    lock("lock_low", RED, 4.8, 7)

    # the two long tails, swung apart into a V: air alone would stack them
    def swing(pts, degrees):
        a, turn = pts[0], math.radians(degrees)
        return [(x, min(y, GROUND)) for x, y in place([(p[0] - a[0], p[1] - a[1]) for p in pts], a, -turn)]

    far, near = swing(c["tail_far"], 26 * k), swing(c["tail_near"], -7 * k)
    far_w = [6, 12, 17, 19, 18, 15, 11, 7, 3, .2]
    add_shape(RED, tube(far, far_w, [w * .5 for w in far_w], 2))
    add_shape(DEEP, tube(far, [w * .25 for w in far_w], [w * .35 for w in far_w], 2))
    near_w = [8, 14, 18, 19, 17, 14, 10, 6, 3, .2]
    add_shape(WINE, tube(near, near_w, [w * .6 for w in near_w], 2))
    add_shape(RED, tube(near, [-w * .34 for w in near_w], [w * .6 for w in near_w], 2))

    arm(1)
    leg(1)

    # strapless bodice on a slim waist
    front, rear = [6, 9.4, 5.2, 11.6, 6.2, 2.9, 3.2], [6, 12.6, 5.0, 7.2, 8, 3.0, 3.2]
    add_shape(None, tube(
        [add(s["pelvis"], (0, 6)), s["pelvis"], s["waist"], s["chest"], s["shoulder"], s["neck"], s["head"]],
        *((front, rear) if k >= 0 else (rear, front))))

    # layered ruffles behind the hips, bouncing on their own chain
    base = add(s["pelvis"], (-3 * k, -5))
    tip = c["bustle"][-1]
    way = math.degrees(math.atan2(tip[0] - c["bustle"][0][0], tip[1] - c["bustle"][0][1]))
    hang = -80 * k
    way = hang + max(-32, min(32, (way - hang + 180) % 360 - 180))
    for row, (radius, fill, turn) in enumerate(((54, RED, -6), (48, WINE, 0), (39, DEEP, 8), (31, WINE, 14))):
        hem = [add(base, vec(way + (turn - 46 + 9.2 * j) * s["face"], radius * (1 if j % 2 else .76) * (1 - .018 * abs(j - 4))))
               for j in range(11)]
        add_shape(fill, [base] + hem + [add(base, vec(way + (turn + 58) * s["face"], 9))])

    leg(0)

    # short front of the skirt, stretched between the thighs
    def along(leg_i, u, side):
        hip, knee = s[f"leg{leg_i}"][:2]
        a = thigh_angle(s, leg_i) + side
        return add((hip[0] + (knee[0] - hip[0]) * u, hip[1] + (knee[1] - hip[1]) * u), vec(a, 8.5))

    def beside(p, x, y):
        return add(p, (x * k, y))

    add_shape(WINE, [beside(s["waist"], -5, 7), beside(s["waist"], 6, 7), beside(s["pelvis"], 10, 2),
                     along(0, .42, 90), along(0, .46, -90), beside(s["pelvis"], 1, 17),
                     along(1, .34, -90), beside(s["pelvis"], -13, -1)])
    add_shape(RED, tube([beside(s["waist"], -7, 6), beside(s["waist"], 0, 9), beside(s["waist"], 8, 5)],
                        [1.8, 2.2, 1.8], [1.8, 2.2, 1.8], 2))
    # trim along the neckline
    add_shape(RED, tube([beside(s["chest"], -7, -3), beside(s["chest"], 2, 1), beside(s["chest"], 11, -3)],
                        [1, 1.3, 1], [1, 1.3, 1], 2))

    add_shape(None, on_head(HEAD, s))
    lock("lock_top", None, 5.2)
    lock("lock_back", None, 6.2)
    lock("lock_low", None, 5.0)
    add_shape(None, on_head([(x * 1.1 + .5, y * 1.08) for x, y in HAIR], s))
    lock("lock_side", None, 3.2)
    # a red streak in the crown and a rose pinned at the back
    add_shape(RED, on_head([(-14, -10), (-7, -16), (3, -17), (-5, -13.5), (-12, -6)], s))
    rose_at = on_head([(-13, -13)], s)[0]
    rose = [(math.cos(j * math.pi / 6) * (6 if j % 2 else 4.2), math.sin(j * math.pi / 6) * (6 if j % 2 else 4.2)) for j in range(12)]
    add_shape(RED, place(rose, rose_at, math.radians(s["head_angle"] * s["face"])))

    arm(0)
    return out


def gun_aim(s, i):
    """Screen angle of a gun (radians) and which way up it is held."""
    a = math.radians(s[f"aim{i}"])
    x, y = math.sin(a) * s["k"], math.cos(a)
    return math.atan2(y, x), 1 if x >= 0 else -1


def muzzle(t, i):
    """Where gun i ends at time t: (wrist, muzzle, angle in degrees), in rig units."""
    s = skeleton(t)
    wrist = s[f"arm{i}"][2]
    aim, _ = gun_aim(s, i)
    return wrist, (wrist[0] + math.cos(aim) * 40, wrist[1] + math.sin(aim) * 40), math.degrees(aim)


# ---------------------------------------------------------------- output
def thin(frames, tolerance=3):
    """Indexes of the frames to keep: the rest are within `tolerance` of a straight blend."""
    keep, i = [0], 0
    while i < len(frames) - 1:
        j = i + 1
        while j + 1 < len(frames) and j + 1 - i <= 30 and all(
                abs(a[c] + (b[c] - a[c]) * (m - i) / (j + 1 - i) - v[c]) <= tolerance
                for m in range(i + 1, j + 1)
                for a, b, v in zip(frames[i], frames[j + 1], frames[m]) for c in (0, 1)):
            j += 1
        keep.append(j)
        i = j
    return keep


def banner(still_at=4.5):
    """The dancer as SVG: animated paths, one still pose, and her shadow. All in rig units x2."""
    times = [i / FPS for i in range(round(T * FPS) + 1)]
    chains = simulate(times)
    drawn = [shapes(skeleton(t), c) for t, c in zip(times, chains)]
    live = still = ""
    pose = min(range(len(times)), key=lambda i: abs(times[i] - still_at))
    for n, (fill, _) in enumerate(drawn[0]):
        track = [frame[n][1] for frame in drawn]
        keep = thin(track)
        attr = f'fill="{fill}" ' if fill else ""
        live += (f'<path {attr}d="{path(track[keep[0]])}"><animate attributeName="d" dur="{T:g}s" repeatCount="indefinite" '
                 f'keyTimes="{";".join(f"{times[i] / T:.4g}" for i in keep)}" '
                 f'values="{";".join(path(track[i]) for i in keep)}"/></path>')
        still += f'<path {attr}d="{path(track[pose])}"/>'
    at = [pelvis(t) for t in times[::2]]
    near = [max(.25, 1 - max(0, 250 - y) / 130) for _, y in at]
    track = lambda name, values: (f'<animate attributeName="{name}" dur="{T:g}s" repeatCount="indefinite" '
                                  f'values="{";".join(values)}"/>')
    shadow = (f'<ellipse cy="{GROUND * 2 + 4}" ry="9" fill="#000">'
              + track("cx", [f"{x * 2:.0f}" for x, _ in at]) + track("rx", [f"{90 * n:.0f}" for n in near])
              + track("opacity", [f"{.45 * n:.2f}" for n in near]) + "</ellipse>")
    return live, still, shadow


def preview():
    live, _, shadow = banner()
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 400">'
        f'<defs><g id="body">{live}</g></defs><rect width="900" height="400" fill="#4a1b20"/><g transform="scale(.5)">{shadow}'
        '<use href="#body" fill="none" stroke="#ff6a5e" stroke-width="8" stroke-linejoin="round"/>'
        '<use href="#body" fill="#0b0506"/></g></svg>\n'
    )


if __name__ == "__main__":
    target = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "dancer.svg")
    target.write_text(preview())
    print(target, target.stat().st_size)
