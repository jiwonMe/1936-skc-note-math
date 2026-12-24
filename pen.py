"""A pen with pressure, for drawing new glyphs in the hand of the original ones.

A plain stroke has one width and round ends. Measured along the centre line, the
original letters and syllables vary by about 10%: the pen lands with its full
width and often a small head, thins right after, presses into sharp turns, is
heavier going down to the right than up to the right, and leaves at 70 to 80% of
its width. Their ends are cut at an angle. draw() writes a path that way.

An end that lies on another stroke is a joint: no head, no thinning, a round cap.
Strokes that run side by side share their pressure, as two bars of one sign do.

Lengths below are in units of a 55-unit pen, so any weight keeps the proportions."""
import math
import zlib

import numpy as np
import pathops
from fontTools.pens.recordingPen import RecordingPen
from fontTools.svgLib.path import parse_path

NIB = 55
STEP = 3  # distance between points along a centre line


def flatten(d, scale):
    """Subpaths as (points, {corner index: turn}, closed), evenly spaced."""
    recording, runs = RecordingPen(), []
    parse_path(d, recording)
    for verb, args in recording.value:
        if verb == 'moveTo':
            runs.append([[np.array([args[0]], float)*scale], [], (0, False), None])
        elif verb == 'closePath':
            pieces, turns, _, _ = runs[-1]
            gap = pieces[0][0]-pieces[-1][-1]
            if np.hypot(*gap) > 1:
                turns.append(turn(pieces[-1], np.vstack([[0, 0], gap]), True))
                pieces.append(np.linspace(pieces[-1][-1], pieces[0][0], 9))
            runs[-1][2] = turn(pieces[-1], pieces[1], verb != runs[-1][3]), True
        elif args:
            pieces, turns, _, last = runs[-1]
            control = np.vstack([pieces[-1][-1:], np.array(args, float)*scale])
            if np.hypot(*np.diff(control, axis=0).T).sum() < 1e-6:
                continue
            sharp = not verb == last == 'curveTo'
            t = np.linspace(0, 1, 200)[:, None]
            while len(control) > 1:  # De Casteljau for every t at once
                control = [a*(1-t)+b*t for a, b in zip(control, control[1:])]
            if len(pieces) > 1:
                turns.append(turn(pieces[-1], control[0], sharp))
            pieces.append(control[0])
            runs[-1][3] = verb
    for pieces, turns, (first, closed), _ in runs:
        # Smooth across every join that is not a corner.
        parts, bends = [pieces[1]], []
        for piece, angle in zip(pieces[2:], turns):
            if angle:
                parts.append(piece)
                bends.append(angle)
            else:
                parts[-1] = np.vstack([parts[-1], piece[1:]])
        whole = closed and not bends and not first
        points, corners = None, {0: first or .1} if closed and not whole else {}
        for part, angle in zip(parts, [None, *bends]):
            s = along(part)
            even = np.linspace(0, s[-1], max(4, round(s[-1]/STEP)+1))
            part = np.column_stack([np.interp(even, s, part[:, k]) for k in (0, 1)])
            part = blur(part, 10, whole, True)
            if points is not None:
                corners[len(points)-1] = angle
                part = np.vstack([points, part[1:]])
            points = part
        yield points, corners, closed


def turn(before, after, sharp):
    """The change of direction between two pieces, or 0 where they run on."""
    a, b = before[-1]-before[-2], after[1]-after[0]
    angle = abs(math.remainder(math.atan2(b[1], b[0])-math.atan2(a[1], a[0]), math.tau))
    return angle if angle > math.radians(12 if sharp else 34) else 0


def along(points):
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])


def blur(values, width, closed=False, odd=False):
    """Gaussian smoothing over `width` units. With `odd`, end points stay put."""
    n = len(values)
    reach = min(n-1, round(3*width/STEP))
    k = np.exp(-(np.arange(-reach, reach+1)*STEP/width)**2/2)
    k /= k.sum()
    flat = values.reshape(n, -1)
    if closed:
        flat = np.vstack([flat[-1-reach:-1], flat, flat[1:reach+1]])
    else:
        flat = np.pad(flat, ((reach, reach), (0, 0)), 'reflect', reflect_type='odd' if odd else 'even')
    return np.column_stack([np.convolve(c, k, 'valid') for c in flat.T]).reshape(values.shape)


def bump(s, at, width):
    return np.exp(-((s-at)/width)**2)


def waver(rng, s, step, closed=False):
    """Smooth noise of unit variance with one knot about every `step`."""
    count = max(4, round(s[-1]/step))
    knots = rng.standard_normal(count+1)
    if closed:
        knots[-1] = knots[0]
        knots = np.concatenate([knots[-3:-1], knots, knots[1:3]])
        at = np.arange(-2, count+3)*s[-1]/count
    else:
        knots = np.concatenate([knots[:1], knots, knots[-1:]])
        at = np.arange(-1, count+2)*s[-1]/count
    i = np.clip(np.searchsorted(at, s, 'right')-1, 1, len(at)-3)
    t = (s-at[i])/(at[i+1]-at[i])
    a, b, c, d = knots[i-1], knots[i], knots[i+1], knots[i+2]
    return b+t*(c-a+t*(2*a-5*b+4*c-d+t*(3*(b-c)+d-a)))/2


def temper(rng, like=None):
    """How one stroke is written. A stroke beside another differs only a little."""
    own = dict(crest=rng.uniform(.2, .7), head=rng.uniform(.07, .24), broad=rng.uniform(36, 58),
               stop=rng.random() < .25, end=rng.uniform(0, 1), swing=rng.uniform(.085, .11), phase=rng.uniform(-.6, .6))
    if like:
        near = dict(stop=1, crest=.45, phase=.45)  # alike at the ends, not copies of each other
        own = {k: like[k]+(1-near.get(k, .8))*(v-like[k]) for k, v in own.items()}
    return own


def pressure(rng, how, points, s, corners, closed, joints, still):
    """Half widths left and right of the centre line, 1 on average."""
    length = s[-1]
    way = np.gradient(points, axis=0)
    angle = np.arctan2(way[:, 1], way[:, 0])
    # The nib is broader across a stroke to the lower right.
    f = .05*np.cos(2*(angle-math.radians(130)))
    bend = np.abs(np.gradient(np.unwrap(angle)))/STEP
    for i in corners:
        bend[max(0, i-2):i+3] = 0
    if closed and corners:
        bend[-3:] = 0
    bend = blur(np.clip(bend/.016, 0, 1), 16, closed)
    f += .09*bend
    hold = still(points) if still is not None else np.ones(len(s))
    piece = (hold < .5).mean() > .15  # cut to meet a level piece of any length
    if closed:
        f += .10*np.cos(math.tau*s/length-how['phase'])
    elif piece:
        f -= f[hold < .5].mean()
    else:
        # The middle of the stroke, somewhere, carries the most ink.
        crest = length*how['crest']
        f += (.09 if all(joints) else .16)*min(1, length/330)*np.where(s < crest, np.sin(math.pi/2*s/crest),
                                             np.sin(math.pi/2*(length-s)/(length-crest)))
    f = blur(f, 14, closed)
    apart = {i: np.minimum(abs(s-s[i]), length-abs(s-s[i])) if closed else s-s[i] for i in corners}
    ends = sum(((.05 if closed else .09)*min(1, a/1.4)*bump(apart[i], 0, 46) for i, a in corners.items()), np.zeros(len(s)))
    if not closed:
        first, last = min(corners, default=len(s)-1), max(corners, default=0)  # the outer legs
        first, last = s[first], length-s[last]
        if not joints[0]:
            ends += how['head']*min(1, first/170)*(1-.5*bend[0])*bump(s, 4, how['broad'])
        if not joints[1]:
            if how['stop'] and length > 200:  # some strokes stop instead of leaving
                ends += (.05+.12*how['end'])*min(1, last/200)*bump(length-s, 4, 42)
            else:
                ends -= (.13+.11*how['end'])*min(1, last/260)*np.exp(-(length-s)/60)
    # Long plain strokes would come out flatter than the letters beside them.
    inside = (s > 25) & (s < length-25) if length > 120 else s >= 0
    swing = how['swing']*(.65 if all(joints) else 1)
    gain = 1 if piece else min(np.linspace(1, 1.65, 11), key=lambda g: abs((g*f+ends)[inside].std()-swing))
    f = gain*f+ends
    f -= 0 if piece else f.mean()
    step = 120*max(1, (length/900)**.6)
    f += .03*waver(rng, s, step, closed)
    side = .013*waver(rng, s, .7*step, closed)
    for i in corners:  # both edges have to meet the round of the corner
        side = side*(1-bump(apart[i], 0, 20))
    for joint, far in zip(joints, (s, length-s)):
        if joint:
            f = f*(1-np.exp(-(far/70)**2))
    f, side = f*hold, side*hold
    return np.clip(1+f+side, .72, 1.34), np.clip(1+f-side, .72, 1.34)


def cap(rng, way, left, right, level):
    """An end cut at an angle, with its corners just taken off."""
    across = np.array([-way[1], way[0]])
    # The same slant on the page wherever the stroke is heading.
    lean = rng.uniform(.10, .38)*(1 if way[0]-way[1] > 0 else -1)
    r, reach, square = (left+right)/2, rng.uniform(.72, .9), rng.uniform(2.1, 3)
    if level:
        lean, reach, square = 0, level, 2
    y = np.sin(np.linspace(math.pi/2, -math.pi/2, 15))
    x = r*(reach*(1-np.abs(y)**square)**(1/square)+lean*y*(1-y*y)**.35)
    return way*x[:, None]+across*(np.where(y > 0, left, right)*y)[:, None]


def polygon(points):
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo(tuple(points[0]))
    for point in points[1:]:
        pen.lineTo(tuple(point))
    pen.closePath()
    return p


def pebble(rng, centre, way, length):
    """A dot: the pen pressed down once."""
    t = np.linspace(0, math.tau, 40, endpoint=False)
    a, b = rng.uniform(0, math.tau, 2)
    r = NIB/2*(1+.05*np.cos(2*t-1.9)+.03*np.cos(3*t+a)+.012*np.cos(4*t+b))
    along = way*(r*np.cos(t)*(1+length/NIB))[:, None]
    return polygon(centre+along+np.array([-way[1], way[0]])*(r*np.sin(t))[:, None])


def beside(a, b):
    """Whether b is a, moved: same course, about the same length."""
    (p, corners, shut), (q, others, closed) = a, b
    m, n = along(p), along(q)
    if shut or closed or len(corners) != len(others) or abs(m[-1]-n[-1]) > .14*m[-1]:
        return False
    t = np.linspace(0, 1, 12)
    p, q = (np.column_stack([np.interp(t*s[-1], s, x[:, k]) for k in (0, 1)]) for x, s in ((p, m), (q, n)))
    return np.hypot(*((p-p.mean(0))-(q-q.mean(0))).T).max() < .08*m[-1]+6


def draw(d, weight, still=None, seed='', joined=False, back=False):
    """The ink of path `d`. `still` maps points to 0 where the pen is level, `joined`
    says that every end lies on a stroke drawn elsewhere, `back` writes from the end.
    Drawings with the same `seed` have the same temper."""
    scale = NIB/weight
    rng = np.random.default_rng(zlib.crc32((seed or d).encode()))
    ink = pathops.Path()
    calm = (lambda p: still(p/scale)) if still else None
    runs, tempers = list(flatten(d, scale)), []
    if back:
        runs = [(p[::-1], {len(p)-1-i: a for i, a in corners.items()}, closed) for p, corners, closed in runs]
    for k, (points, corners, closed) in enumerate(runs):
        s = along(points)
        like = next((tempers[j] for j in range(k) if beside(runs[j], runs[k])), None)
        how = temper(rng, like)
        tempers.append(how)
        if s[-1] < NIB*.7:
            way = points[-1]-points[0]
            ink.addPath(pebble(rng, points.mean(axis=0), way/np.hypot(*way), s[-1]))
            continue
        joints = [0, 0]
        elsewhere = [p for j, (p, _, _) in enumerate(runs) if j != k]
        # A turn in the middle of another stroke does not swell, or it would show through.
        inner = [p[NIB//STEP:-(NIB//STEP)] for p in elsewhere if len(p) > 3*NIB//STEP]
        buried = {i for i in corners if any(np.hypot(*(p-points[i]).T).min() < .2*NIB for p in inner)}
        corners = {i: 0 if i in buried else a for i, a in corners.items()}
        for n, end in enumerate((0, -1) if not closed else ()):
            others = elsewhere+[points[np.abs(s-s[end]) > 4*NIB]]
            gap = min((np.hypot(*(p-points[end]).T).min() for p in others if len(p)), default=NIB)
            # A cap on the other centre line must not show on its far side.
            joints[n] = .85 if joined or gap < .2*NIB else 1 if gap < .8*NIB else 0
            if any(min(np.hypot(*(p[m]-points[end])) for m in (0, -1)) < 2 for p in others[:-1]):
                joints[n] = 1
        left, right = pressure(rng, how, points, s, corners, closed, joints, calm)
        if closed:
            left[-1], right[-1] = left[0], right[0]
        left, right = left*NIB/2, right*NIB/2
        cuts = sorted({0, *corners, len(points)-1})
        level = [joints[n] or (calm is not None and calm(points)[end] < .5) for n, end in enumerate((0, -1))]
        shut = closed and not corners
        for i, j in zip(cuts, cuts[1:]):
            part = points[i:j+1]
            way = np.gradient(part, axis=0)
            if shut:
                way[0] = way[-1] = part[1]-part[-2]
            way /= np.hypot(*way.T)[:, None]
            across = np.column_stack([-way[:, 1], way[:, 0]])
            a, b = part+across*left[i:j+1, None], part-across*right[i:j+1, None]
            if shut:
                outer, inner = polygon(a), polygon(b)
                ink.addPath(pathops.op(*sorted((outer, inner), key=lambda p: -abs(p.area)), pathops.PathOp.DIFFERENCE, fix_winding=True))
                continue
            outline = [a]
            if j == len(points)-1 and not closed:
                outline.append(part[-1]+cap(rng, way[-1], left[j], right[j], level[1]))
            outline.append(b[::-1])
            if i == 0 and not closed:
                outline.append(part[0]+cap(rng, -way[0], right[0], left[0], level[0]))
            ribbon = polygon(np.vstack(outline))
            ribbon.simplify(fix_winding=True)
            ink.addPath(ribbon)
        for i in corners:
            t, size = np.linspace(0, math.tau, 32, endpoint=False), .8 if i in buried else 1
            ink.addPath(polygon(points[i]+size*(left[i]+right[i])/2*np.column_stack([np.cos(t), np.sin(t)])))
    solid = pathops.Path()
    for contour in ink.contours:
        part = pathops.Path()
        contour.draw(part.getPen())
        solid.addPath(part)
    solid.simplify(fix_winding=True)
    return smooth(solid).transform(1/scale, 0, 0, 1/scale, 0, 0)


def fit(points, start, end, error, out):
    """Schneider's curve fitting: as few cubics as the error allows."""
    if len(points) == 2:
        d = np.hypot(*(points[1]-points[0]))/3
        out.append((points[0]+start*d, points[1]+end*d, points[1]))
        return
    u = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(points, axis=0).T))])
    u /= u[-1]
    p0, p3 = points[0], points[-1]
    chord = np.hypot(*(p3-p0))
    for _ in range(4):
        b0, b1, b2, b3 = (1-u)**3, 3*u*(1-u)**2, 3*u*u*(1-u), u**3
        a1, a2 = b1[:, None]*start, b2[:, None]*end
        rest = points-(b0+b1)[:, None]*p0-(b2+b3)[:, None]*p3
        c00, c01, c11 = (a1*a1).sum(), (a1*a2).sum(), (a2*a2).sum()
        x0, x1 = (a1*rest).sum(), (a2*rest).sum()
        det = c00*c11-c01*c01
        h, k = ((x0*c11-x1*c01)/det, (c00*x1-c01*x0)/det) if abs(det) > 1e-9 else (0, 0)
        if h < chord*.05 or k < chord*.05 or h > chord*3 or k > chord*3:
            h = k = chord/3
        p1, p2 = p0+start*h, p3+end*k
        curve = b0[:, None]*p0+b1[:, None]*p1+b2[:, None]*p2+b3[:, None]*p3
        off = np.hypot(*(curve-points).T)
        worst = int(off.argmax())
        if off[worst] < error:
            out.append((p1, p2, p3))
            return
        if off[worst] > error*6:
            break
        v = 1-u
        d1 = 3*(v*v)[:, None]*(p1-p0)+6*(u*v)[:, None]*(p2-p1)+3*(u*u)[:, None]*(p3-p2)
        d2 = 6*v[:, None]*(p2-2*p1+p0)+6*u[:, None]*(p3-2*p2+p1)
        gap = curve-points
        under = (d1*d1).sum(1)+(gap*d2).sum(1)
        u = np.clip(u-np.where(np.abs(under) > 1e-9, (gap*d1).sum(1)/np.where(under == 0, 1, under), 0), 0, 1)
        u = np.maximum.accumulate(u)
    worst = min(max(worst, 1), len(points)-2)
    middle = points[worst-1]-points[worst+1]
    size = np.hypot(*middle)
    middle = middle/size if size else start
    fit(points[:worst+1], start, middle, error, out)
    fit(points[worst:], -middle, end, error, out)


def trace(contour):
    """Points along a closed contour of lines and curves."""
    recording = RecordingPen()
    contour.draw(recording)
    t, here = np.linspace(0, 1, 9)[1:, None], None
    for verb, args in recording.value:
        args = np.array(args, float).reshape(-1, 2)
        if verb == 'qCurveTo':
            for i, off in enumerate(args[:-1]):
                on = args[-1] if i == len(args)-2 else (off+args[i+1])/2
                yield here*(1-t)**2+2*off*t*(1-t)+on*t*t
                here = on
        elif verb == 'curveTo':
            a, b, c = args
            yield here*(1-t)**3+3*a*t*(1-t)**2+3*b*t*t*(1-t)+c*t**3
            here = c
        elif len(args):
            here = args[-1]
            yield args[-1:]


def smooth(path, error=.7):
    """Curves through the dense outline, keeping the corners where strokes meet."""
    result = pathops.Path()
    pen = result.getPen()
    for contour in path.contours:
        points = np.vstack([np.empty((0, 2)), *trace(contour)])
        keep = np.hypot(*(points-np.roll(points, 1, axis=0)).T) > .3
        points = points[keep]
        if len(points) < 4 or abs(polygon(points).area) < 40:
            continue
        # Resample evenly so that corners are judged over the same distance.
        ring = np.vstack([points, points[:1]])
        s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(ring, axis=0).T))])
        count = max(12, int(s[-1]/3))
        even = np.linspace(0, s[-1], count, endpoint=False)
        points = np.column_stack([np.interp(even, s, ring[:, k]) for k in (0, 1)])
        back, on = points-np.roll(points, 2, axis=0), np.roll(points, -2, axis=0)-points
        turn = np.abs(np.arctan2(back[:, 0]*on[:, 1]-back[:, 1]*on[:, 0], (back*on).sum(1)))
        peaks = [i for i in range(count) if turn[i] > math.radians(48)
                 and turn[i] >= max(turn[(i+k) % count] for k in range(-3, 4))]
        corners = [i for n, i in enumerate(peaks) if not n or i-peaks[n-1] > 3] or [0]
        whole = turn[corners[0]] <= math.radians(48)
        points = np.roll(points, -corners[0], axis=0)
        corners = [i-corners[0] for i in corners]+[count]
        points = np.vstack([points, points[:1]])
        pen.moveTo(tuple(points[0]))
        for i, j in zip(corners, corners[1:]):
            run = points[i:j+1]
            start, end = run[min(2, len(run)-1)]-run[0], run[-min(3, len(run))]-run[-1]
            if whole:
                start = run[1]-run[-2]
                end = -start
            out = []
            fit(run, start/np.hypot(*start), end/np.hypot(*end), error, out)
            for p1, p2, p3 in out:
                pen.curveTo(tuple(p1), tuple(p2), tuple(p3))
        pen.closePath()
    return result
