"""Function names and units written as one word: lim, cos, arcsin, km, ml.

The letters are the original outlines. They are moved together until the hand
would run on, and the upstroke that carries it to the next letter is drawn with
the pen of pen.py. Letters that the hand lifts after are only set closer."""
import math

import numpy as np
import pathops

import pen

FUNCTIONS = '''lim limsup liminf sup inf max min argmax argmin
sin cos tan sec csc cot ctg tg sinc arcsin arccos arctan arccot arcsec arccsc
sinh cosh tanh coth sech csch arsinh arcosh artanh
log ln lg exp det dim deg gcd lcm hom ker arg mod tr rank sgn sign
div curl grad rot diag span supp adj Pr Re Im im Tr Ker Hom Var Cov erf erfc id const'''.split()
UNITS = '''nm mm cm dm km pm fm μm mg kg μg ng ml mL dL cL kL μL cc ha
ms μs ns ps fs min sec hr Hz kHz MHz GHz THz kN Pa hPa kPa MPa GPa mmHg atm bar
mN mJ kJ MJ GJ cal kcal eV keV MeV GeV TeV kW MW GW Wh kWh mW μW mV μV kV mA μA nA mAh mC μC nC mF μF nF pF kΩ MΩ mT μT nT Wb mH μH
mol mmol μmol rad mrad sr dB cd lm lx Bq Sv mSv μSv Gy ppm ppb rpm bps kbps Mbps Gbps kB MB GB TB KB'''.split()
WORDS = list(dict.fromkeys(FUNCTIONS+UNITS))

# Where the last stroke of a letter leaves: a point inside its end, the end
# itself and the direction there in degrees. The foot of a d or k is cut off
# and drawn again, so that the stroke turns there instead of starting anew.
LEAVE = {'a': ((505, 112), (548, 168), 52), 'c': ((372, 78), (424, 113), 30), 'd': ((374, 34), (404, -42), -104),
         'e': ((372, 66), (424, 96), 28), 'g': ((520, 226), (578, 268), 32), 'h': ((528, 86), (584, 138), 45),
         'i': ((150, 8), (200, 34), 22), 'k': ((424, 60), (462, -4), -71), 'l': ((444, 62), (474, 94), 48),
         'm': ((722, 88), (784, 150), 42), 'n': ((520, 116), (584, 160), 32), 't': ((366, 168), (412, 216), 47),
         'u': ((520, 66), (572, 108), 40)}
# Where the next letter takes the stroke up: at its first point, or for a bowl
# or stem at whatever height the stroke arrives.
ENTER = {'i': (156, 306), 'm': (84, 362), 'n': (88, 334), 'r': (146, 330), 'u': (142, 322), 'x': (84, 354),
         'p': (164, 340), 'z': (86, 356)}
SIDE = {'a': (70, 250), 'b': (70, 330), 'c': (70, 270), 'd': (70, 250), 'e': (70, 180), 'g': (172, 260),
        'h': (70, 330), 'k': (70, 330), 'o': (120, 280), 'q': (100, 300), 't': (70, 280)}
GAP = 44  # white between letters, but for the stroke that joins them
CAPITAL = 68  # in front of a capital, whose long stem would read as one with the last
CLOSE = {'rt': 30, 'rf': 30}  # the arm of the r reaches for the bar
CLOSE |= {c+'B': 116 for c in 'dkMGTK'}  # wider than the gap inside the B
LIFT = {'kg'}  # no room for a stroke between these
# The upstroke in front of an l is left out where the last letter brings one.
LEAD = [(-200, -100), (240, -60), (216, 104), (197, 134), (170, 152), (150, 178), (-200, 190)]


def samples(path):
    solid = pathops.Path()
    solid.addPath(path)
    solid.convertConicsToQuads()
    points = [np.vstack(list(pen.trace(c))) for c in solid.contours]
    dense = []
    for p in points:
        ring = np.vstack([p, p[:1]])
        s = pen.along(ring)
        even = np.arange(0, s[-1], 7)
        dense.append(np.column_stack([np.interp(even, s, ring[:, k]) for k in (0, 1)]))
    return np.vstack(dense)


def distance(a, b):
    return np.sqrt(((a[:, None]-b[None])**2).sum(2).min())


def without(path, points):
    return pathops.op(path, pen.polygon(points), pathops.PathOp.DIFFERENCE, fix_winding=True)


def edge(path, y):
    """The left side of a letter at height y."""
    band = pen.polygon([(-999, y-1), (-999, y+1), (2999, y+1), (2999, y-1)])
    part = pathops.op(path, band, pathops.PathOp.INTERSECTION, fix_winding=True)
    return min(c.bounds[0] for c in part.contours)


def across(path, point, out):
    """Centre and width of the stroke that passes `point` in direction `out`."""
    side = np.array([-out[1], out[0]])
    probe = pen.polygon([point+side*u+out*v for u, v in ((-60, -1), (60, -1), (60, 1), (-60, 1))])
    part = pathops.op(path, probe, pathops.PathOp.INTERSECTION, fix_winding=True)
    spans = []
    for contour in part.contours:
        at = [(np.array(p)-point)@side for _, args in contour.segments for p in args]
        spans.append((min(at), max(at)))
    low, high = min(spans, key=lambda s: abs(s[0]+s[1]))
    return point+side*(low+high)/2, high-low


def fit(a, b, first, second):
    """Both letters as joined, how far the second moves, and the stroke between them."""
    joins = first+second not in LIFT and first in LEAVE and (second in ENTER or second in SIDE or second == 'l')
    if joins and second == 'l':
        b = without(b, LEAD)
    p, q = samples(a), samples(b)
    gap = CLOSE.get(first+second, CAPITAL if second.isupper() else GAP)
    def room(ink):
        dx = round(p[:, 0].max()-q[:, 0].min())+80
        for step in (40, 4):
            while distance(ink, q+(dx-step, 0)) >= gap:
                dx -= step
        return dx
    if not joins:
        return a, b, room(p), None, 0
    inside, tip, angle = (np.array(v, float) for v in LEAVE[first])
    out = np.array([math.cos(math.radians(angle)), math.sin(math.radians(angle))])
    body = p[np.hypot(*(p-tip).T) > 90]
    if second in ENTER:  # up to the top of the next stroke
        x, y = ENTER[second]
        dx, slope = max(round(tip[0]+(y-tip[1])*.46-x), room(p)), (.5, .87)
    elif second == 'l':  # straight into its loop
        x, y = 188, 184
        dx, slope = max(round(tip[0]+max(30, y-tip[1])-x), room(body)), (.72, .69)
    else:  # into the side of the bowl or stem
        low, high = SIDE[second]
        y, slope = min(max(tip[1]+24, low), high), (.8, .6)
        dx = max(round(tip[0]+34-edge(b, y)), room(body))
        for _ in range(3):  # the farther away, the higher it arrives
            y = min(max(tip[1]+.7*(edge(b, y)+dx-tip[0]), low), high)
        x = edge(b, y)+16
    # Take the blunt end off and go on from there at the same width.
    inside, nib = across(a, inside, out)
    nib = min(max(nib, 42), 70 if angle > 0 else 54)
    t = np.linspace(0, math.tau, 24, endpoint=False)
    reach = np.hypot(*(tip-inside))
    if angle < 0:  # a foot: narrow the stem down to the new stroke
        side = np.array([-out[1], out[0]])
        a = without(a, [inside+side*u+out*v for u, v in ((-60, 0), (60, 0), (60, 140), (-60, 140))])
        for k in (-1, 1):
            a = without(a, [inside+side*k*u+out*v for u, v in ((nib/2, 2), (nib/2-1, 0), (37, -70), (60, -70), (60, 2))])
    elif reach > 24:
        a = without(a, tip+out*6+reach*np.column_stack([np.cos(t), np.sin(t)]))
    end = np.array([x+dx, y])
    far = np.hypot(*(end-inside))
    (x1, y1), (x2, y2) = inside+out*far*.38, end-np.array(slope)*far*.38
    link = f'M{inside[0]:.0f} {inside[1]:.0f} C{x1:.0f} {y1:.0f} {x2:.0f} {y2:.0f} {end[0]:.0f} {end[1]:.0f}'
    return a, b, dx, link, nib


def compose(word, outline, width, stroke):
    """The ink of a word and its advance."""
    x, parts, last = 0, [], outline(word[0])
    for first, second in zip(word, word[1:]):
        last, following, dx, link, nib = fit(last, outline(second), first, second)
        parts.append(last.transform(1, 0, 0, 1, x, 0))
        if link:
            parts.append(stroke(link, nib, joined=True).transform(1, 0, 0, 1, x, 0))
        else:  # never farther apart than the letters by themselves
            dx = min(dx, width(first))
        x, last = x+dx, following
    return parts+[last.transform(1, 0, 0, 1, x, 0)], x+width(word[-1])


def rules(names, letters):
    """Feature code that swaps in a word only where it stands by itself."""
    lines = [f'@letter = [{" ".join(letters)}];', 'feature liga { lookup words {', "ignore sub @letter @letter';"]
    for sequence, glyph in sorted(names, key=lambda n: -len(n[0])):
        marked = ' '.join(f"{g}'" for g in sequence)
        lines += [f'ignore sub {marked} @letter;', f'sub {marked} by {glyph};']
    return '\n'.join(lines+['} words; } liga;'])
