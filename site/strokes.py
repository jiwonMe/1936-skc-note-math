# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools==4.69.1", "skia-pathops==0.9.2", "numpy==2.3.5", "scipy==1.16.3", "pillow==13.0.0"]
# ///
"""Turn typeset glyphs and line art into ordered pen strokes for the intro page.

The page draws real strokes, not outlines, so every glyph is thinned to its
centre line. The pen radius comes from the distance to the outline."""
import json
import math
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pathops
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from PIL import Image, ImageChops, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter1d

FONT, STAGE = Path('dist/1936SKCNoteMath-Regular.ttf'), 'site/stage.typ'
PX = .5  # raster pixels per font unit

def raster(path, box):
    """Fill a pathops path into a boolean array, y down."""
    x0, y0, x1, y1 = box
    size = math.ceil((x1-x0)*PX), math.ceil((y1-y0)*PX)
    image = Image.new('1', size)
    p = pathops.Path()
    p.addPath(path)
    p.simplify()
    p.convertConicsToQuads()
    for contour in p.contours:
        points, here = [], None
        for verb, args in contour.segments:
            if verb == 'moveTo':
                here = args[0]
                points.append(here)
            elif verb == 'lineTo':
                here = args[0]
                points.append(here)
            elif verb in ('qCurveTo', 'curveTo'):
                chain = [here, *args]
                if verb == 'qCurveTo' and len(args) > 2:
                    quads, a = [], here
                    for i in range(len(args)-1):
                        b = args[i]
                        c = args[i+1] if i == len(args)-2 else tuple((u+v)/2 for u, v in zip(args[i], args[i+1]))
                        quads.append([a, b, c])
                        a = c
                else:
                    quads = [chain]
                for ctrl in quads:
                    for t in np.linspace(0, 1, 13)[1:]:
                        level = [np.array(q, float) for q in ctrl]
                        while len(level) > 1:
                            level = [a*(1-t)+b*t for a, b in zip(level, level[1:])]
                        points.append(tuple(level[0]))
                here = args[-1]
        layer = Image.new('1', size)
        ImageDraw.Draw(layer).polygon([((x-x0)*PX, (y1-y)*PX) for x, y in points], fill=1)
        image = ImageChops.logical_xor(image, layer)
    return np.array(image)

def skeletonize(mask):
    """Zhang-Suen thinning down to lines one pixel wide."""
    a = np.pad(mask, 1).astype(np.uint8)
    ring = (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1), (-1, -1)
    while True:
        before = int(a.sum())
        for keep in (((0, 2, 4), (2, 4, 6)), ((0, 2, 6), (0, 4, 6))):
            n = [np.roll(a, (-r, -c), (0, 1)) for r, c in ring]
            count = sum(n)
            turns = sum((n[i] == 0) & (n[(i+1) % 8] == 1) for i in range(8))
            gone = (a == 1) & (count >= 2) & (count <= 6) & (turns == 1)
            for i, j, k in keep:
                gone &= n[i]*n[j]*n[k] == 0
            a[gone] = 0
        if int(a.sum()) == before:
            return a[1:-1, 1:-1].astype(bool)

def graph(skeleton):
    """Edges between end points and junctions, as lists of (row, col)."""
    on = {tuple(p) for p in np.argwhere(skeleton)}
    def around(p):
        r, c = p
        near = [(r+a, c+b) for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1)) if (r+a, c+b) in on]
        # A diagonal next to a straight neighbour is the same step twice.
        near += [(r+a, c+b) for a in (-1, 1) for b in (-1, 1)
                 if (r+a, c+b) in on and (r+a, c) not in on and (r, c+b) not in on]
        return near
    links = {p: around(p) for p in on}
    joint = {p for p in on if len(links[p]) > 2}
    # Neighbouring junction pixels are one node.
    node, nodes = {}, []
    for p in joint:
        if p in node:
            continue
        stack, cluster = [p], []
        while stack:
            q = stack.pop()
            if q in node:
                continue
            node[q] = len(nodes)
            cluster.append(q)
            stack += [n for n in links[q] if n in joint]
        nodes.append(tuple(np.mean(cluster, axis=0)))
    for p in on:
        if len(links[p]) == 1 or not links[p]:
            node[p] = len(nodes)
            nodes.append(p)
    edges, used = [], set()
    for start in list(node):
        for first in links[start]:
            if first in node and node[first] == node[start] or (start, first) in used:
                continue
            chain, before, here = [start, first], start, first
            while here not in node:
                step = [n for n in links[here] if n != before]
                if not step:
                    break
                before, here = here, step[0]
                chain.append(here)
            used |= {(start, first), (chain[-1], chain[-2])}
            if here in node:
                chain[0], chain[-1] = nodes[node[start]], nodes[node[here]]
                edges.append([node[start], node[here], chain])
        used.add(start)
    seen = {q for *_, chain in edges for q in chain} | set(node)
    for p in on - seen:  # closed loops without any node
        if p in seen:
            continue
        chain, before, here = [p], None, p
        while True:
            seen.add(here)
            step = [n for n in links[here] if n != before and (n not in seen or n == p and len(chain) > 2)]
            if not step:
                break
            before, here = here, step[0]
            chain.append(here)
            if here == p:
                break
        nodes.append(p)
        edges.append([len(nodes)-1, len(nodes)-1, chain])
    return edges

def length(chain):
    a = np.array(chain, float)
    return float(np.hypot(*np.diff(a, axis=0).T).sum()) if len(a) > 1 else 0

def heading(chain, reach):
    """Direction in which a chain leaves its first point."""
    a = np.array(chain, float)
    far = min(len(a)-1, max(2, int(reach)))
    d = a[far]-a[0]
    return d/(np.hypot(*d) or 1)

def trace(mask, spur=1.1, reach=1.6, tip=0):
    """Ordered centre lines of a filled drawing, in pixels, with radii."""
    mask = np.pad(mask, 3)
    depth, lines = distance_transform_edt(mask), skeletonize(mask)
    edges, pen = graph(lines), float(np.median(depth[lines]))
    while True:  # short side branches are corners of the nib, not strokes
        degree = {}
        for a, b, _ in edges:
            degree[a] = degree.get(a, 0)+1
            degree[b] = degree.get(b, 0)+1
        spurs = [e for e in edges if e[0] != e[1] and (degree[e[0]] == 1) != (degree[e[1]] == 1)
                 and length(e[2]) < spur*pen+(depth[tuple(int(round(v)) for v in e[2][0 if degree[e[1]] == 1 else -1])])]
        if not spurs:
            break
        edges.remove(min(spurs, key=lambda e: length(e[2])))
    # Two outlines that meet in a sharp point run together before they get
    # there. Give the point back to both of them instead of a separate stub.
    while tip:
        degree = {}
        for a, b, _ in edges:
            degree[a] = degree.get(a, 0)+1
            degree[b] = degree.get(b, 0)+1
        stubs = [e for e in edges if {degree[e[0]], degree[e[1]]} == {1, 3} and length(e[2]) < tip*pen]
        if not stubs:
            break
        stub = min(stubs, key=lambda e: length(e[2]))
        edges.remove(stub)
        fork, chain = (stub[0], stub[2]) if degree[stub[1]] == 1 else (stub[1], stub[2][::-1])
        for e in edges:
            for side in (0, 1):
                if e[side] == fork:
                    e[2] = chain[:0:-1]+list(e[2]) if not side else list(e[2])+chain[1:]
    # Thinning splits a crossing into two forks a few pixels apart. Join them.
    while True:
        degree = {}
        for a, b, _ in edges:
            degree[a] = degree.get(a, 0)+1
            degree[b] = degree.get(b, 0)+1
        short = [e for e in edges if e[0] != e[1] and min(degree[e[0]], degree[e[1]]) > 2 and length(e[2]) < 2.3*pen]
        if not short:
            break
        gone = min(short, key=lambda e: length(e[2]))
        edges.remove(gone)
        a, b, chain = gone
        middle = tuple(np.array(chain[len(chain)//2], float))
        for e in edges:
            for side, end in ((0, 0), (1, -1)):
                if e[side] in (a, b):
                    e[side], e[2][end] = a, middle
    # Let each stroke run straight through a crossing.
    chains = [list(c) for *_, c in edges]
    ends = {}
    for i, (a, b, _) in enumerate(edges):
        ends.setdefault(a, []).append((i, 0))
        ends.setdefault(b, []).append((i, 1))
    partner = {}
    for at in ends.values():
        pairs = []
        for n, u in enumerate(at):
            for v in at[n+1:]:
                directions = [heading(chains[i] if not side else chains[i][::-1], reach*2*pen) for i, side in (u, v)]
                pairs.append((float(directions[0] @ directions[1]), u, v))
        free = set(at)
        for score, u, v in sorted(pairs, key=lambda p: p[0]):
            if u in free and v in free and (score < -.55 or len(at) == 2):
                partner[u], partner[v] = v, u
                free -= {u, v}
    strokes, done = [], set()
    starts = [(i, s) for i in range(len(edges)) for s in (0, 1) if (i, s) not in partner]
    for i, side in starts + [(i, 0) for i in range(len(edges))]:
        if i in done:
            continue
        points = []
        while i not in done:
            done.add(i)
            chain = chains[i] if not side else chains[i][::-1]
            points += chain if not points else chain[1:]
            nxt = partner.get((i, 1-side))
            if not nxt:
                break
            i, side = nxt
        strokes.append(np.array(points, float))
    # Leftovers inside a joint are covered by the strokes that meet there.
    if len(strokes) > 1:
        strokes = [s for s in strokes if length(s) > 1.5*pen or not any(
            t is not s and np.hypot(*(t-s[len(s)//2]).T).min() < 1.5*pen for t in strokes)]
    out = []
    for s in strokes:
        rows, cols = np.clip(np.rint(s).astype(int), 0, np.array(mask.shape)-1).T
        radius = np.maximum(depth[rows, cols], .5)
        closed = len(s) > 3 and np.allclose(s[0], s[-1])
        if closed:  # start a loop at its top, and close it with an overlap
            top = int(np.argmin(s[:, 0]-.2*s[:, 1]))
            s, radius = np.roll(s[:-1], -top, axis=0), np.roll(radius[:-1], -top)
            s, radius = np.vstack([s, s[:1]]), np.append(radius, radius[0])
        sigma = min(pen*.42, len(s)/7)
        mode = 'wrap' if closed else 'nearest'
        if sigma > .4 and not closed:
            first, last = s[0].copy(), s[-1].copy()
            pad = int(sigma*4)+1  # reflect through the ends so they stay put
            head, tail = 2*first-s[1:pad+1][::-1], 2*last-s[-pad-1:-1][::-1]
            s = gaussian_filter1d(np.vstack([head, s, tail]), sigma, axis=0)[len(head):len(head)+len(s)]
            radius = gaussian_filter1d(radius, sigma, mode=mode)
        elif sigma > .4:
            s = np.vstack([gaussian_filter1d(s[:-1], sigma, axis=0, mode=mode), [[0, 0]]])
            s[-1] = s[0]
        out.append((s-3, radius))
    return out, pen

def thin(points, radius, tolerance):
    """Douglas-Peucker over position and pen radius."""
    data = np.column_stack([points, radius])
    keep, stack = {0, len(data)-1}, [(0, len(data)-1)]
    while stack:
        a, b = stack.pop()
        if b-a < 2:
            continue
        line, rel = data[b]-data[a], data[a+1:b]-data[a]
        size = line @ line
        gap = rel - np.outer(np.clip(rel @ line/size, 0, 1), line) if size else rel
        far = np.linalg.norm(gap, axis=1)
        i = int(np.argmax(far))
        if far[i] > tolerance:
            keep.add(a+1+i)
            stack += [(a, a+1+i), (a+1+i, b)]
    return data[sorted(keep)]

def pen_order(strokes):
    """Start each stroke at its upper left end, and go from upper left on."""
    ready = []
    for s in strokes:
        a, b = s[0], s[-1]
        if (b[1]-a[1])*1.0-(b[0]-a[0])*.55 > 0 and not np.allclose(a[:2], b[:2]):
            s = s[::-1]
        ready.append(s)
    top = max((s[:, 1].max() for s in ready), default=0)
    return sorted(ready, key=lambda s: s[0][0]*.75+(top-s[0][1]))

def strokes_of(path, tolerance=1.1):
    """Centre lines of a glyph in font units: arrays of x, y, radius."""
    box = path.bounds
    if box[2]-box[0] < 1:
        return []
    box = box[0]-6, box[1]-6, box[2]+6, box[3]+6
    found, _ = trace(raster(path, box))
    result = []
    for points, radius in found:
        s = thin(points, radius, tolerance*PX)
        result.append(np.column_stack([s[:, 1]/PX+box[0]+1, box[3]-s[:, 0]/PX-1, s[:, 2]/PX]))
    return pen_order(result)

def typeset():
    """Compile stage.typ and read back every glyph with its position."""
    base = ['--ignore-system-fonts', '--font-path', str(FONT.parent)]
    names = json.loads(subprocess.run(['typst', 'query', *base, STAGE, '<name>', '--field', 'value'],
                                      check=True, capture_output=True, text=True).stdout)
    cache, items = {}, {}
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(['typst', 'compile', *base, '--format', 'svg', STAGE, f'{folder}/{{p}}.svg'], check=True)
        for page, name in enumerate(names, 1):
            svg = Path(folder, f'{page}.svg').read_text()
            shapes = dict(re.findall(r'<symbol id="(\w+)"[^>]*><path d="([^"]*)"', svg))
            width, height = (float(v) for v in re.search(r'viewBox="0 0 ([\d.]+) ([\d.]+)"', svg).groups())
            parts, body = [], svg.split('<defs>')[0]
            pattern = (r'<g transform="matrix\(1 0 0 -1 ([-\d.]+) ([-\d.]+)\)">(.*?)</g>'
                       r'|<path fill="none"[^>]*stroke-width="([\d.]+)"[^>]*transform="translate\(([-\d.]+) ([-\d.]+)\)" d="M 0 0h ([-\d.]+)"')
            for m in re.finditer(pattern, body, flags=re.S):
                if m[4]:  # a fraction bar or the top of a radical
                    w, x, y, run = (float(m[i])*10 for i in (4, 5, 6, 7))
                    parts.append([np.array([[x, height*10-y, w/2], [x+run, height*10-y, w/2]])])
                    continue
                for ref, x, y in re.findall(r'href="#(\w+)" x="([-\d.]+)" y="([-\d.]+)"', m[3]):
                    if ref not in cache:
                        path = pathops.Path()
                        parse_path(shapes[ref], TransformPen(path.getPen(), (10, 0, 0, 10, 0, 0)))
                        cache[ref] = strokes_of(path)
                    dx, dy = (float(m[1])+float(x))*10, (height-float(m[2])+float(y))*10
                    parts.append([s+[dx, dy, 0] for s in cache[ref]])
            items[name] = {'size': [width*10, height*10], 'strokes': [s for part in parts for s in part]}
    return items

def brackets():
    """All sixteen drawn sizes of the round bracket, centred on the axis."""
    font = TTFont(FONT)
    glyphs, result = font['glyf'], []
    for i in range(16):
        path = pathops.Path()
        glyphs['parenleft' if not i else f'parenleft.mv{i}'].draw(path.getPen(), glyphs)
        result.append([s-[0, 285, 0] for s in strokes_of(path, .5)])
    return result

def drawing(path, tolerance=1.3, box=None):
    """Centre lines of a black line drawing, in pixels with y up."""
    grey = Image.open(path).convert('L')
    grey = grey.crop(box) if box else grey
    mask = np.array(grey.resize((grey.width*2, grey.height*2), Image.LANCZOS)) < 128
    found, _ = trace(mask, spur=2.4, reach=2.2, tip=16)
    result = []
    for points, radius in found:
        s = thin(points, radius, tolerance*2)
        result.append(np.column_stack([s[:, 1]/2, grey.height-s[:, 0]/2, s[:, 2]/2]))
    return {'size': list(grey.size), 'strokes': [s for s in result if length(s[:, :2]) > 14]}

def columns(path, gap=24):
    """The boxes of drawings that stand side by side in one image."""
    ink = np.array(Image.open(path).convert('L')) < 128
    filled, found = np.flatnonzero(ink.any(axis=0)), []
    for part in np.split(filled, np.flatnonzero(np.diff(filled) > gap)+1):
        rows = np.flatnonzero(ink[:, part[0]:part[-1]+1].any(axis=1))
        found.append((int(part[0])-6, int(rows[0])-6, int(part[-1])+7, int(rows[-1])+7))
    return found

def grow(strokes, seed):
    """Order a plant from the seed outward: each stroke starts where, and when,
    the stroke that carries it gets there. Returns (start, stroke) pairs."""
    left, done, reached = list(strokes), [], [(np.array([seed]), np.array([0.]))]
    while left:
        best = None
        for i, s in enumerate(left):
            closed = np.allclose(s[0, :2], s[-1, :2])
            for j in range(len(s)-1) if closed else (0, len(s)-1):
                for points, times in reached:
                    d = np.hypot(*(points-s[j, :2]).T)
                    k = int(np.argmin(d))
                    if best is None or d[k] < best[0]-1e-6:
                        best = d[k], times[k]+d[k], i, j, closed
        _, start, i, j, closed = best
        s = left.pop(i)
        s = np.vstack([s[j:-1], s[:j+1]]) if closed else s if not j else s[::-1]
        fine, times, at = [s[0, :2]], [start], start
        for a, b in zip(s, s[1:]):  # dense enough for a branch to attach anywhere
            run = float(np.hypot(*(b-a)[:2]))
            for k in range(1, int(run//6)+2):
                f = k/(int(run//6)+1)
                fine.append(a[:2]+(b-a)[:2]*f)
                times.append(at+run*f)
            at += run
        reached.append((np.array(fine), np.array(times)))
        done.append((start, s))
    return done

def pack(stroke):
    """x, y, radius as integers, each relative to the point before it."""
    a = np.rint(stroke).astype(int)
    return np.vstack([a[:1], np.diff(a, axis=0)]).ravel().tolist()

if __name__ == '__main__':
    data = {name: {'w': round(item['size'][0]), 'h': round(item['size'][1]), 's': [pack(s) for s in item['strokes']]}
            for name, item in typeset().items()}
    for i, bracket in enumerate(brackets()):
        data[f'b{i}'] = {'w': 0, 'h': 0, 's': [pack(s) for s in bracket]}
    oak = drawing('site/oak.png')
    plant = grow(oak['strokes'], (490, 240))
    # Drawn at 1.6 units a pixel, so that its line is as thick as the letters.
    data['oak'] = {'w': 1638, 'h': 2458, 's': [pack(s*1.6) for _, s in plant], 't': [round(t*1.6) for t, _ in plant]}
    # Roadside trees are one em tall, and stand with the trunk on the origin.
    boxes, foot = columns('site/trees.png'), 0
    for i, box in enumerate(boxes):
        tree = drawing('site/trees.png', .7, box)
        high = max(s[:, 1].max() for s in tree['strokes'])
        base = [s[j, 0] for s in tree['strokes'] for j in (0, -1) if s[j, 1] < 24]
        foot, k = float(np.mean(base)), 1000/high
        rows = grow(tree['strokes'], (foot, 0))
        data[f'tree{i}'] = {'w': 1000, 'h': 1000, 's': [pack((s-[foot, 0, 0])*k) for _, s in rows], 't': [round(t*k) for t, _ in rows]}
    out = Path('docs/assets/strokes.json')
    out.write_text(json.dumps(data, separators=(',', ':')))
    print(len(data), 'drawings', sum(len(d['s']) for d in data.values()), 'strokes', out.stat().st_size, 'bytes;',
          'oak', len(plant), 'strokes, last ends at', round(max(t+length(s[:, :2]) for t, s in plant)))
