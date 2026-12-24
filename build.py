# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools==4.69.1", "skia-pathops==0.9.2", "pillow==13.0.0", "brotli==1.2.0", "numpy==2.3.5"]
# ///
"""Build cumulative design proofs from the unmodified source (1000 units/em)."""
import argparse
from contextlib import contextmanager
from copy import copy, deepcopy
from pathlib import Path
import re
import shutil
import subprocess
import unicodedata
from zipfile import ZIP_DEFLATED, ZipFile

from PIL import Image, ImageChops

import pathops
from fontTools import subset
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.otlLib import builder
from fontTools.otlLib.builder import buildMathTable
from fontTools.pens.areaPen import AreaPen
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.otlLib.maxContextCalc import maxCtxFont
from fontTools.ttLib import TTFont
from fontTools.ttLib.tables import otTables
from fontTools.ttLib.tables._g_l_y_f import GlyphCoordinates

import fraktur
import pen
import words

SOURCE = Path('draft-composite-songijeong-math.ttf')
TARGET = Path('dist/1936SKCNoteMath-Regular.ttf')
FAMILY = '1936 SKC Note Math'
WEB = Path('docs/assets')
COPYRIGHT = 'Modifications © 2026 Jiwon Park (park@jiwon.me).'
LICENSE = ('This Font Software is licensed under the SIL Open Font License, Version 1.1. '
           'This license is available with a FAQ at: https://openfontlicense.org')
# Order of the 58 Greek slots in each styled block of Mathematical Alphanumerics.
GREEK = 'ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡϴΣΤΥΦΧΨΩ∇αβγδεζηθικλμνξοπρςστυφχψω∂ϵϑϰϕϱϖ'
SETS = {'ss01': 'Math in browsers', 'ss02': 'Upright function names'}
# Pieces of a glyph assembly always share this length; see scarf().
LAP, SEAM = 80, 11
RING = 'M0 1 C-.56 1 -1 .55 -1 0 C-1 -.59 -.54 -1 0 -1 C.58 -1 1 -.57 1 0 C1 .56 .57 1 0 1 Z'

def version_of(stage):
    # v1.019 renamed the family without a drawing round of its own.
    return f'1.{stage + (stage > 18):03}'


def stroke(d, weight=56, still=None, **how):
    # Up to round 24 every added stroke had one width. Round 25 writes the same
    # paths with a pen that presses and lifts; `still` holds it level somewhere.
    if stroke.pressed:
        return pen.draw(d, weight, still, stroke.seed, **how)
    p = pathops.Path()
    parse_path(d, p.getPen())
    p.stroke(weight, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 2)
    p.convertConicsToQuads()
    return p


stroke.pressed = False
stroke.seed = ''


def evenly(draw):
    # The height a sign had with the even pen. Programs choose a size by it, so
    # keeping it makes old documents choose the same one.
    stroke.pressed, before = False, stroke.pressed
    glyph = draw()
    stroke.pressed = before
    ys = [y for _, y in glyph.coordinates]
    return max(ys)-min(ys)


@contextmanager
def sizes_of(char):
    # All sizes and pieces of one sign are written in the same temper.
    stroke.seed = char.translate(str.maketrans(')]}⌉⌋⟩⟧⟫', '([{⌈⌊⟨⟦⟪'))
    yield
    stroke.seed = ''


def held(axis, low=-99999, high=99999, ramp=140):
    # Full pressure between low and high, a level pen beyond the ramps.
    def hold(points):
        at = points[:, 'xy'.index(axis)]
        return ((at-low+ramp)/ramp).clip(0, 1)*((high+ramp-at)/ramp).clip(0, 1)
    return hold


def union(*paths):
    # Original outlines and new strokes may wind in opposite directions. Added
    # as they are, the two would cancel out where they cross.
    p = pathops.Path()
    for path in paths:
        part = pathops.Path()
        part.addPath(path)
        part.simplify(clockwise=True)
        p.addPath(part)
    p.simplify(clockwise=True)
    return p

def ink(*paths):
    pen = TTGlyphPen(None)
    union(*paths).draw(Cu2QuPen(pen, max_err=0.65))
    return tidy(pen.glyph())

def tidy(glyph):
    # Integer rounding can put a point on top of its neighbour. Drop repeated
    # on-curve points, control points that no longer bend their segment, and
    # the hairline slivers that boolean operations leave behind.
    points, flags, ends, start = [], [], [], 0
    for end in glyph.endPtsOfContours:
        contour = [(xy, flag & 1) for xy, flag in
                   zip(glyph.coordinates[start:end+1], glyph.flags[start:end+1])]
        done = False
        while not done:
            done = True
            for i, (xy, on) in enumerate(contour):
                (before, on1), (after, on2) = contour[i-1], contour[(i+1) % len(contour)]
                if (on and on1 and xy == before) or (not on and on1 and on2 and xy in (before, after)):
                    del contour[i]
                    done = False
                    break
        area = sum(a[0]*b[1]-b[0]*a[1] for (a, _), (b, _) in zip(contour, contour[1:]+contour[:1]))/2
        if len(contour) > 2 and abs(area) > 12:
            points += [xy for xy, _ in contour]
            flags += [on for _, on in contour]
            ends.append(len(points)-1)
        start = end+1
    glyph.coordinates, glyph.endPtsOfContours = GlyphCoordinates(points), ends
    glyph.flags, glyph.numberOfContours = bytearray(flags), len(ends)
    return glyph

def heavier(path, grow):
    # The same handwriting with a thicker nib: move both edges out by `grow`.
    if abs(grow) < .5:
        return path
    edge = pathops.Path()
    edge.addPath(path)
    edge.stroke(2*abs(grow), pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 2)
    edge.convertConicsToQuads()
    mode = pathops.PathOp.UNION if grow > 0 else pathops.PathOp.DIFFERENCE
    return pathops.op(path, edge, mode, fix_winding=True)

def cut(path, left=-9999, bottom=-9999, right=9999, top=9999):
    return pathops.op(path, shape((left, bottom), (left, top), (right, top), (right, bottom)),
                      pathops.PathOp.INTERSECTION, fix_winding=True)

def shape(*points):
    p = pathops.Path()
    pen = p.getPen()
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return p

def section(path, x):
    # Where the ink crosses a vertical line, as (low, high) pairs.
    return sorted((c.bounds[1], c.bounds[3]) for c in cut(path, left=x-1, right=x+1).contours)

def shaft(path, at):
    """Split an arrow at x=at, with a level piece of its own shaft between.

    The original ends stay as drawn. Only the slope of the shaft is taken out,
    because repeated pieces have to meet at one height."""
    near, far = LAP/2, LAP/2+50
    level = section(path, at)
    for x in (at-far, at+far):
        bands = section(path, x)
        assert len(bands) == len(level) and all(h-l < 90 for l, h in bands), 'not a plain shaft'
    middle = lambda x: sum(l+h for l, h in section(path, x))
    slope = (middle(at+far)-middle(at-far))/len(level)/4/far
    path = path.transform(1, -slope, 0, 1, 0, slope*at)
    level = section(path, at)
    if stroke.pressed:  # repeat the average line, not the place where it was cut
        rows = [section(path, at+x) for x in range(-90, 91, 15)]
        level = [tuple(sum(row[i][k] for row in rows)/len(rows) for k in (0, 1)) for i in range(len(level))]
        # At the pen's own width: a long even line looks heavier than a short swell.
        level = [((l+h-min(h-l, 54))/2, (l+h+min(h-l, 54))/2) for l, h in level]
    def bands(x0, edges0, x1, edges1):
        p = pathops.Path()
        for (l0, h0), (l1, h1) in zip(edges0, edges1):
            p.addPath(shape((x0, l0), (x0, h0), (x1, h1), (x1, l1)))
        return p
    def flat(x0, x1):
        return bands(x0, level, x1, level)
    # A short wedge eases each drawn edge into the level one.
    tail = union(cut(path, right=at-far+1), flat(at-near-1, at+near),
                 bands(at-far, section(path, at-far), at-near, level))
    head = union(cut(path, left=at+far-1), flat(at-near, at+near+1),
                 bands(at+near, level, at+far, section(path, at+far)))
    return tail, flat, head

def scarf(path, end, side):
    """Cut an end diagonally, like a scarf joint in wood.

    Renderers paint every piece separately, so a plain overlap darkens the
    antialiased edges into a dot at each joint, and butted ends leave a gap.
    Diagonal ends share only a SEAM-thick sliver, which balances the two."""
    for low, high in section(path, end-side*LAP/2):
        run = (LAP-6)/(high-low)
        x = end+(3-LAP if side > 0 else 3-SEAM*run)
        path = pathops.op(path, shape((x-10*run, high+10), (x+(high-low+10)*run, low-10),
                                      (end+side*40, low-10), (end+side*40, high+10)),
                          pathops.PathOp.DIFFERENCE, fix_winding=True)
    return path

def pen_width(path):
    # Twice the area over the perimeter: close to the nib for one-line drawing.
    p = pathops.Path()
    p.addPath(path)
    p.simplify()
    area, length = AreaPen(), PerimeterPen()
    p.draw(area)
    p.draw(length)
    return 2*abs(area.value)/length.value


def subtable_records(subtable):
    # Every place in a contextual substitution that names another lookup.
    found, todo = [], [getattr(subtable, 'ExtSubTable', subtable)]
    while todo:
        item = todo.pop()
        if isinstance(item, otTables.SubstLookupRecord):
            found.append(item)
        elif isinstance(item, list):
            todo += item
        elif hasattr(item, '__dict__') and not isinstance(item, otTables.Coverage):
            todo += [v for v in vars(item).values() if isinstance(v, list) or hasattr(v, '__dict__')]
    return found

def variants(table, axis):
    return {g: [(r.VariantGlyph, r.AdvanceMeasurement) for r in construction.MathGlyphVariantRecord or []]
            for g, construction in zip(getattr(table, axis+'GlyphCoverage').glyphs,
                                       getattr(table, axis+'GlyphConstruction'))}


class Design:
    def __init__(self):
        self.font = f = TTFont(SOURCE, recalcTimestamp=False)
        assert f['head'].unitsPerEm == 1000
        self.glyf, self.metrics = f['glyf'], f['hmtx']
        self.cmap = f.getBestCmap()
        # The draft's coverage arrays are out of GID order. Read paired
        # records as stored, then let buildMathTable sort each pair together.
        m = f['MATH'].table
        self.constants = {k: getattr(v, 'Value', v) for k, v in vars(m.MathConstants).items()}
        info = m.MathGlyphInfo
        it, acc = info.MathItalicsCorrectionInfo, info.MathTopAccentAttachment
        self.italic = {g: v.Value for g, v in zip(it.Coverage.glyphs, it.ItalicsCorrection)}
        self.accent = {g: v.Value for g, v in zip(acc.TopAccentCoverage.glyphs, acc.TopAccentAttachment)}
        kern = info.MathKernInfo
        self.kerns = {g: {key.removesuffix('MathKern'): ([v.Value for v in side.CorrectionHeight],
                                                          [v.Value for v in side.KernValue])
                          for key, side in vars(rec).items() if side}
                      for g, rec in zip(kern.MathKernCoverage.glyphs, kern.MathKernInfoRecords)}
        self.extended = set(info.ExtendedShapeCoverage.glyphs)
        self.vert = variants(m.MathVariants, 'Vert')
        self.horiz = variants(m.MathVariants, 'Horiz')
        # Gathered by the rounds and written once by export().
        self.dotless, self.scripts, self.only_math, self.only_web = {}, {}, {}, {}
        self.upright, self.tabular, self.lines, self.ligatures = {}, {}, {}, ''
        self.assembly = {'Vert': {}, 'Horiz': {}}


    def name(self, char):
        return self.cmap[ord(char)]

    def put(self, name, width, glyph):
        self.glyf[name] = glyph
        glyph.recalcBounds(self.glyf)
        self.metrics[name] = (round(width), glyph.xMin)
        return name

    def map_char(self, char):
        cp = ord(char)
        name = self.cmap.get(cp, f'uni{cp:04X}' if cp <= 65535 else f'u{cp:X}')
        for table in self.font['cmap'].tables:
            if table.isUnicode() and (cp <= 65535 or table.format == 12):
                table.cmap[cp] = name
        return name

    def symbol(self, char, width, *paths):
        return self.put(self.map_char(char), width, ink(*paths))

    def alias(self, char, name):
        # A second character for an existing drawing.
        cp = ord(char)
        for table in self.font['cmap'].tables:
            if table.isUnicode() and (cp <= 65535 or table.format == 12):
                table.cmap[cp] = name

    def outline(self, name):
        p = pathops.Path()
        self.glyf[name].draw(p.getPen(), self.glyf)
        return p

    def joined(self, char, axis, width, parts):
        """Record an assembly, from bottom to top or from left to right.

        Each part is (suffix, path, length, open at start, open at end). The
        part called 'x' repeats. Columns are passed and cut as rows."""
        base, records = self.name(char), []
        for suffix, path, length, start, end in parts:
            name = f'{base}.{axis[0].lower()}{suffix}'
            if name not in self.glyf.glyphs:
                path = cut(path, left=0 if start else -9999, right=length if end else 9999)
                if start:
                    path = scarf(path, 0, -1)
                if end:
                    path = scarf(path, length, 1)
                if axis == 'Vert':
                    path = path.transform(0, 1, 1, 0, 0, 0)
                self.put(name, width if axis == 'Vert' else length, ink(path))
            records.append((name, suffix == 'x', LAP*start, LAP*end, length))
        self.assembly[axis][base] = records, 0

    def lengthen(self, char, at, axis='Horiz', path=None, size=None):
        # Same ends, longer shaft.
        base = self.name(char)
        path = path or self.outline(base)
        if axis == 'Vert':
            _, bottom, _, top = path.bounds
            path, size = path.transform(0, 1, 1, 0, -bottom, 0), top-bottom
        size = round(size or self.metrics[base][0])
        tail, flat, head = shaft(path, at)
        self.joined(char, axis, self.metrics[base][0], [
            ('b' if axis == 'Vert' else 'l', tail, at+LAP//2, 0, 1), ('x', flat(-1, 201), 200, 1, 1),
            ('t' if axis == 'Vert' else 'r', head.transform(1, 0, 0, 1, LAP//2-at, 0), size-at+LAP//2, 1, 0)])

    def feature(self, tag, mapping, only=None):
        """Append a substitution for every script, keeping the original GSUB."""
        table = self.font['GSUB'].table
        lookups = table.LookupList.Lookup
        if isinstance(mapping, str):  # feature code: its lookups move behind ours
            draft = TTFont()
            draft.setGlyphOrder(self.font.getGlyphOrder())
            addOpenTypeFeaturesFromString(draft, mapping)
            code = draft['GSUB'].table
            first, added = len(lookups), code.LookupList.Lookup
            for lookup in added:
                for subtable in lookup.SubTable:
                    for record in subtable_records(subtable):
                        record.LookupListIndex += first
            index = [first+i for i in code.FeatureList.FeatureRecord[0].Feature.LookupListIndex]
            lookups.extend(added)
        else:
            many = isinstance(next(iter(mapping.values())), list)
            subtable = (builder.buildAlternateSubstSubtable if many
                        else builder.buildSingleSubstSubtable)(mapping)
            index = [len(lookups)]
            lookups.append(builder.buildLookup([subtable]))
        record = otTables.FeatureRecord()
        record.FeatureTag, record.Feature = tag, otTables.Feature()
        record.Feature.FeatureParams = None
        if tag in SETS:
            record.Feature.FeatureParams = params = otTables.FeatureParamsStylisticSet()
            params.Version = 0
            params.UINameID = self.font['name'].addName(SETS[tag], platforms=((3, 1, 0x409),))
        record.Feature.LookupListIndex = index
        scripts = table.ScriptList.ScriptRecord
        if 'math' not in [s.ScriptTag for s in scripts]:
            script = otTables.ScriptRecord()
            script.ScriptTag, script.Script = 'math', otTables.Script()
            script.Script.LangSysRecord = []
            script.Script.DefaultLangSys = lang = otTables.DefaultLangSys()
            default = next(s.Script.DefaultLangSys for s in scripts if s.ScriptTag == 'DFLT')
            lang.ReqFeatureIndex, lang.FeatureIndex = 0xffff, list(default.FeatureIndex)
            scripts.append(script)
            scripts.sort(key=lambda s: s.ScriptTag)
        # Feature records are stored by tag, so every index after it moves.
        # Compare identities: the draft repeats equal records for each script.
        old = table.FeatureList.FeatureRecord
        new = sorted(old + [record], key=lambda r: r.FeatureTag)
        place = {id(r): i for i, r in enumerate(new)}
        table.FeatureList.FeatureRecord = new
        for script in scripts:
            lang = script.Script.DefaultLangSys
            lang.FeatureIndex = sorted([place[id(old[i])] for i in lang.FeatureIndex]
                                       + [place[id(record)]]*(only in (None, script.ScriptTag)))

    def step01(self):
        # U+2212 (not hyphen-minus), U+22C5. Match pen width and slight rise.
        self.symbol('−', 588, stroke('M76 278 Q246 297 514 289', 57))
        self.symbol('⋅', 295, stroke('M142 272 L151 301', 100))
        self.symbol('∓', 590, stroke('M84 488 Q290 495 506 490 M87 188 Q310 206 505 201 M305 368 L286 28'))

    def step02(self):
        # Open, gently rising crossbars; keep relations on the same axis.
        self.symbol('+', 590, stroke('M80 275 Q311 298 510 289 M309 497 Q290 316 286 77'))
        equal = stroke('M83 369 Q302 391 516 382 M77 184 Q302 201 505 194', 54)
        self.symbol('=', 595, equal)
        self.symbol('≠', 595, equal, stroke('M442 557 Q311 311 154 21', 52))
        self.symbol('±', 590, stroke('M87 357 Q265 376 507 368 M313 560 Q293 360 289 176 M78 33 Q305 52 494 44', 54))
        self.symbol('×', 552, stroke('M112 442 Q250 302 434 131 M448 460 Q267 304 105 120', 55))
        self.symbol('÷', 588, stroke('M76 278 Q246 297 514 289'), stroke('M296 479 l5 16 M281 76 l4 16', 89))
        self.symbol('≈', 633, stroke('M77 341 C236 533 369 255 559 435 M72 144 C235 331 365 64 553 237', 54))

    def step03(self):
        # Numeric side bearings from ink, not the draft's inconsistent advances.
        # A leading tick separates one from a division slash or lowercase ell.
        self.symbol('1', 409, stroke('M77 440 Q165 491 286 593 Q223 355 119 5', 60))
        for char in '023456789':
            g = self.name(char)
            outline = self.glyf[g]
            pad = 48 if char in '0468' else 42
            width = outline.xMax - outline.xMin + pad*2
            outline.coordinates.translate((pad-outline.xMin, 0))
            self.put(g, width, outline)
        for char in '0123456789':
            g = self.name(char)
            self.accent[g] = self.metrics[g][0]//2
            self.italic[g] = 0

    def sizes(self, char, heights, draw):
        base = self.map_char(char)
        records = []
        for i, h in enumerate(heights):
            name = base if i == 0 else f'{base}.mv{i}'
            with sizes_of(char):
                width, glyph = draw(h)
            self.put(name, width, glyph)
            records.append((name, evenly(lambda: draw(h)[1])))
        self.vert[base] = records

    def step04(self):
        # Draw at each height, keeping a short check and a constant nib size.
        def radical(h):
            y = -100
            top = h+y-28
            knee = y+min(435, round(h*.40))
            shoulder = 465+min(210, h//11)
            w = shoulder+118
            path = (f'M49 {knee-54} Q118 {knee-8} 152 {knee} '
                    f'Q217 {knee-138} 295 {y+28} '
                    f'Q{shoulder-85} {top-h*.42} {shoulder} {top} H{w-2}')
            # The rule over the root is one width, so the pen is level where they meet.
            return w, ink(stroke(path, 56, held('x', high=shoulder-70, ramp=60)))
        self.sizes('√', [825, 990, 1150, 1310, 1490, 1710, 1940, 2180, 2470,
                         2770, 3110, 3520, 3990, 4560, 5240, 6040, 7100], radical)
        self.constants.update(RadicalRuleThickness=56, RadicalDisplayStyleVerticalGap=131,
                              RadicalVerticalGap=93, RadicalKernAfterDegree=-218,
                              RadicalDegreeBottomRaisePercent=61)

    def step05(self):
        # Slightly lighter rules, and more separation of the two script levels.
        self.constants.update(FractionRuleThickness=51, FractionNumDisplayStyleGapMin=168,
                              FractionDenomDisplayStyleGapMin=162, FractionNumeratorGapMin=105,
                              FractionDenominatorGapMin=102, FractionDenominatorShiftDown=460,
                              FractionNumeratorShiftUp=558, FractionDenominatorDisplayStyleShiftDown=600,
                              SuperscriptShiftUp=426, SuperscriptShiftUpCramped=364,
                              SuperscriptBottomMin=173, SubscriptShiftDown=248,
                              SubSuperscriptGapMin=205, ScriptPercentScaleDown=72,
                              ScriptScriptPercentScaleDown=57, RadicalKernAfterDegree=-259,
                              RadicalDegreeBottomRaisePercent=54)

    def step06(self):
        # Widen the bowls as they grow instead of stretching a text parenthesis.
        for char in '()[]|‖':
            def delimiter(h):
                half = h/2-27
                top, bottom = 285+half, 285-half
                if char in '()':
                    span = min(440, 145+h*.074)
                    w = 206+span
                    d = (f'M{span+116} {top} C{114-span*.22} {285+half*.49} '
                         f'{112-span*.40} {285-half*.50} {span+84} {bottom}')
                elif char in '[]':
                    w = 408
                    d = f'M333 {top} Q209 {top-3} 124 {top-13} Q104 285 99 {bottom} L316 {bottom+10}'
                else:
                    w = 310 if char == '|' else 469
                    d = f'M166 {top} Q148 286 143 {bottom}'
                    if char == '‖':
                        d += f' M329 {top} Q311 283 306 {bottom}'
                p = stroke(d, 54)
                if char in ')]':
                    p = p.transform(-1, 0, 0, 1, w, 0)
                return w, ink(p)
            self.sizes(char, [894, 1090, 1310, 1570, 1850, 2130, 2440, 2770, 3130,
                              3500, 3900, 4350, 4900, 5550, 6340, 7300], delimiter)

    def step07(self):
        # The draft scaled the corners into heavy blobs. Keep the turns short.
        for char in '{}':
            def brace(h):
                half = h/2-29
                top, bottom = 285+half, 285-half
                bend = min(252, half*.46)
                d = (f'M467 {top} C220 {top-14} {290 if stroke.pressed else 313} {top-bend} 284 {285+bend} '
                     f'Q280 309 76 285 Q282 253 267 {285-bend} '
                     f'C259 {bottom+bend} 178 {bottom+20} 438 {bottom}')
                p = stroke(d, 58)
                if char == '}':
                    p = p.transform(-1, 0, 0, 1, 580, 0)
                return 580, ink(p)
            self.sizes(char, [912, 1120, 1380, 1650, 1920, 2180, 2480, 2810, 3150,
                              3510, 3990, 4520, 5130, 5880, 6600, 7600], brace)

    def step08(self):
        # Match display style by actual ink height rather than scaling in y.
        self.constants.update(DisplayOperatorMinHeight=1160, UpperLimitGapMin=124,
                              LowerLimitGapMin=125, LowerLimitBaselineDropMin=580)
        def sigma(h):
            t, b = 285+h/2-32, 285-h/2+32
            w = round(h*.64+204)
            d = (f'M{w-89} {t-55} L{w-78} {t} Q{w*.48} {t+1} 98 {t-23} '
                 f'Q{w*.33} {t-h*.24} {w*.58} 292 Q{w*.34} 62 74 {b+5} '
                 f'Q{w*.58} {b+24} {w-94} {b} L{w-64} {b+93}')
            return w, ink(stroke(d, 64))
        def product(h):
            t, b = 285+h/2-33, 285-h/2+33
            w = round(h*.64+230)
            d = (f'M67 {t-29} Q{w*.41} {t-1} {w-64} {t} '
                 f'M{w*.29} {t-34} Q{w*.28} 290 {w*.23} {b} '
                 f'M{w*.77} {t-17} Q{w*.74} 279 {w*.74} {b+5}')
            return w, ink(stroke(d, 66))
        self.sizes('∑', [804, 1030, 1200, 1490], sigma)
        self.sizes('∏', [784, 1020, 1188, 1460], product)

    def step09(self):
        # A single S-shaped motion. The lower limit tucks inside the top hook.
        for char, count in zip('∫∮∬∭', (1, 1, 2, 3)):
            def integral(h):
                slope = h/1450
                t, b = 285+h/2-44, 285-h/2+44
                path = stroke(f'M536 {t-88} C493 {t+93} 380 {t+32} 339 {t-152*slope} '
                              f'C275 {t-476*slope} 291 {b+384*slope} 222 {b+139*slope} '
                              f'C180 {b-26} 95 {b-85} 50 {b+64}', 60)
                paths = [path.transform(1, 0, 0, 1, i*354, 0) for i in range(count)]
                if char == '∮':
                    paths.append(stroke('M473 301 C486 527 116 479 100 270 C79 55 458 95 473 301 Z', 48))
                return 554+354*(count-1), ink(*paths)
            self.sizes(char, [960, 1120, 1480, 1750], integral)
            for name, _ in self.vert[self.name(char)]:
                self.italic[name] = 145
                self.kerns[name] = dict(TopRight=([285], [0, 36]), BottomRight=([285], [-110, 0]))

    def step10(self):
        # Mark origins are at the right edge; every width gets its own anchor.
        for mark in ('⃗', '̂', '̄', '̃'):
            records = []
            for i, w in enumerate([395, 540, 712, 925, 1170, 1460, 1810, 2250, 2840]):
                left, right = -w+24, -24
                if mark == '⃗':
                    d = f'M{left} 727 Q{-w*.51} 746 -24 739 M-153 852 L-24 739 L-162 628'
                elif mark == '̂':
                    d = f'M{left} 649 Q{-w*.72} 732 {-w*.48} 848 L-24 661'
                elif mark == '̄':
                    d = f'M{left} 708 Q{-w*.56} 734 {right} 724'
                else:
                    d = f'M{left} 683 C{-w*.70} 894 {-w*.32} 545 -24 758'
                with sizes_of(mark):
                    p = stroke(d, 48)
                if not i:
                    base = name = self.symbol(mark, 0, p)
                else:
                    name = self.put(f'{base}.mh{i}', 0, ink(p))
                self.accent[name] = -w//2
                records.append((name, w))
            self.horiz[base] = records
        for count, mark in enumerate(('̇', '̈', '⃛'), 1):
            name = self.symbol(mark, 0, *(stroke(f'M{-60-181*j} 717 l6 16', 91) for j in range(count)))
            self.accent[name] = -57-90*(count-1)
        for cp, g in self.cmap.items():
            if 0x1d400 <= cp <= 0x1d7ff or cp == 0x210e:
                glyph = self.glyf[g]
                self.accent[g] = (glyph.xMin + glyph.xMax)//2 + (40 if g.endswith('.mit') else 0)
                self.italic[g] = max(0, glyph.xMax-self.metrics[g][0]+17)

    def step11(self):
        # The draft skipped the reserved capital theta-symbol slot in all
        # three styled Greek alphabets, so Sigma through Omega were displaced.
        for start in (0x1d6a8, 0x1d6e2, 0x1d71c):
            for i in range(24, 16, -1):
                old = self.cmap[start+(i-1 if i != 17 else 7)]
                cp = start+i
                new = self.cmap.get(cp, f'u{cp:X}')
                for table in self.font['cmap'].tables:
                    if table.format == 12:
                        table.cmap[cp] = new
                self.put(new, self.metrics[old][0], deepcopy(self.glyf[old]))
                self.accent[new] = self.accent[old]
                self.italic[new] = self.italic[old]
        # The draft's alpha is a literal copy of a. Give it a looping exit.
        for chars, w, d in [
            ('α𝛼', 613, 'M534 426 C456 284 294 7 144 8 C-48 8 110 428 269 416 C411 404 319 -22 504 24'),
            ('ν𝜈', 508, 'M61 394 Q203 518 145 8 Q394 180 433 405'),
            ('ρ𝜌', 532, 'M54 -240 Q96 -35 133 196 C193 544 552 456 436 174 C376 33 224 -47 127 60'),
            ('θ𝜃', 518, 'M348 615 C185 644 -45 1 162 -1 C391 -3 547 635 348 615 Z M119 292 Q235 318 393 308'),
        ]:
            for j, char in enumerate(chars):
                path = stroke(d, 55).transform(1, 0, .08*j, 1, 8, 0)
                g = self.symbol(char, w+24*j, path)
                self.accent[g] = w//2+50*j
                self.italic[g] = 0

    def step12(self):
        # Keep the angle of the original x, but add entry and exit curves
        # so a variable cannot be mistaken for the multiplication sign.
        self.symbol('𝑥', 584, stroke('M102 353 Q213 471 277 299 C349 115 345 -50 500 54 M529 405 Q245 143 58 -18', 58))
        self.accent[self.name('𝑥')] = 325
        self.italic[self.name('𝑥')] = 0
        for char in '𝑓𝑔𝑗𝑝𝑞𝑠𝑦𝑧':
            g = self.name(char)
            glyph = self.glyf[g]
            dx = max(0, -28-glyph.xMin)
            glyph.coordinates.translate((dx, 0))
            width = glyph.xMax+dx+(1 if char == '𝑓' else 46)
            self.put(g, width, glyph)
            self.accent[g] += dx
            self.italic[g] = 28 if char == '𝑓' else 0
        # A little more room between the lower hook and its limit.
        for char in '∫∮∬∭':
            for name, _ in self.vert[self.name(char)]:
                self.italic[name] = 95
                self.kerns[name]['BottomRight'] = ([285], [-65, 0])

    def step13(self):
        # Give all five number sets the same slant and doubled left stroke.
        for char, width, path in [
            ('ℕ', 722, 'M67 10 L156 680 L572 12 L650 690 M251 665 L571 153'),
            ('ℤ', 670, 'M104 644 Q363 676 610 663 L58 12 Q313 41 564 39 M473 649 L62 149'),
            ('ℚ', 760, 'M451 677 C78 676 -80 4 283 6 C659 14 838 698 451 677 Z M363 642 Q74 339 257 19 M363 221 Q533 -18 677 -75'),
            ('ℝ', 700, 'M61 9 Q123 322 161 653 C735 803 776 325 126 294 M264 660 Q211 289 175 23 M323 317 Q490 113 602 3'),
            ('ℂ', 690, 'M611 561 C584 817 143 670 84 306 C39 21 335 -110 559 116 M304 600 Q52 280 277 38'),
        ]:
            g = self.symbol(char, width, stroke(path, 48))
            self.accent[g] = width//2+32
            self.italic[g] = 0
        self.symbol('∅', 681, stroke('M388 560 C50 559 -42 -2 292 7 C626 14 712 570 388 560 Z M80 -31 L600 619', 52))
        for char in '∈∉':
            d = 'M555 510 C-6 565 -117 28 518 66 M93 275 Q356 297 487 286'
            if char == '∉':
                d += ' M487 646 L168 -54'
            self.symbol(char, 645, stroke(d, 54))

    def step14(self):
        # Round terminals for matrix ellipses. U+22EF and the text ellipsis
        # shared an outline in the draft, so split them before drawing.
        for char, dx, dy in [('⋯', 215, 7), ('⋮', 7, 224), ('⋰', 188, 190), ('⋱', 188, -190)]:
            if char == '⋯':
                for table in self.font['cmap'].tables:
                    if table.isUnicode():
                        table.cmap[ord(char)] = 'uni22EF'
            w = 272+2*dx
            self.symbol(char, w, *(stroke(f'M{w//2+i*dx} {276+i*dy} l4 17', 89) for i in (-1, 0, 1)))
        for char in '⌈⌉⌊⌋⟨⟩':
            def corner(h):
                top, bottom = 285+(h-54)/2, 285-(h-54)/2
                d = f'M362 {top} L116 {top-12} Q111 286 93 {bottom}'
                if char in '⌊⌋':
                    d = f'M124 {top} Q96 286 97 {bottom} L345 {bottom+11}'
                if char in '⟨⟩':
                    d = f'M369 {top} Q253 {top-h*.21} 80 285 L340 {bottom}'
                p = stroke(d, 54)
                if char in '⌉⌋⟩':
                    p = p.transform(-1, 0, 0, 1, 465, 0)
                return 465, ink(p)
            self.sizes(char, [890, 1140, 1420, 1730, 2050, 2390, 2770, 3210, 3780,
                              4500, 5400, 6500, 7500], corner)
        # Tune mathematical relations for the small inline size of the notes.
        for char in '≤≥':
            p = stroke('M523 542 Q295 432 71 316 Q261 243 489 175 M72 24 Q282 37 503 41', 53)
            if char == '≥':
                p = p.transform(-1, 0, 0, 1, 596, 0)
            self.symbol(char, 596, p)

    def step15(self):
        # Match ALL advances exactly, including the middle bar of a tall ket.
        heights = (902, 1040, 1190, 1350, 1530, 1730, 1930, 2160, 2410, 2690,
                   3000, 3360, 3780, 4250, 4800, 5450, 6200, 7000, 7900)
        for char in '⟨⟩|∣‖∥':
            def fence(h):
                top, bottom = 285+(h-54)/2, 285-(h-54)/2
                if char in '⟨⟩':
                    w = min(625, 300+h//10)
                    d = f'M{w-67} {top} Q{w//2} {top-h*.23} 68 285 L{w-89} {bottom}'
                else:
                    w = 402 if char in '‖∥' else 242
                    d = f'M129 {top} Q118 284 111 {bottom}'
                    if w == 402:
                        d += f' M291 {top} Q282 294 273 {bottom}'
                p = stroke(d, 54)
                if char == '⟩':
                    p = p.transform(-1, 0, 0, 1, w, 0)
                return w, ink(p)
            self.sizes(char, heights, fence)
            base = self.name(char)
            self.vert[base] = [(g, h) for (g, _), h in zip(self.vert[base], heights)]

    def step16(self):
        # Quantum constants, adjoints, spin labels and variant Greek forms.
        paths = {
            'ℏ': (535, 'M247 720 Q178 436 55 1 C207 341 386 499 425 369 C450 284 297 -35 472 42 M64 552 Q200 571 388 570'),
            '†': (430, 'M235 687 Q218 328 190 -30 M48 452 Q186 471 386 462'),
            '‡': (430, 'M235 687 Q218 328 190 -30 M48 478 Q186 496 386 487 M45 154 Q166 172 375 169'),
            '𝕀': (492, 'M114 656 L452 670 M218 644 L137 30 M341 659 L263 30 M55 21 L386 30'),
            '𝟙': (474, 'M62 490 L263 656 L173 40 M353 657 L274 42 M63 26 L391 35'),
            'ℋ': (812, 'M50 494 C103 720 366 832 278 535 L100 5 M682 679 Q503 174 516 60 C530 -38 692 66 738 173 M151 317 Q349 362 694 347'),
            'ϕ': (566, 'M323 720 Q265 322 210 -185 M329 432 C52 454 -54 1 235 1 C527 1 609 437 329 432 Z'),
            'ϵ': (478, 'M436 408 C88 528 -96 -51 345 22 M112 218 L359 228'),
            'ϑ': (564, 'M54 383 C124 -222 496 -26 478 441 C463 832 109 631 222 412 Q298 285 523 362'),
            'ϱ': (557, 'M364 -195 C98 -257 34 63 165 316 C287 546 561 393 424 148 Q339 -15 129 50'),
        }
        for char, (w, d) in paths.items():
            g = self.symbol(char, w, stroke(d, 54))
            self.accent[g] = w//2+25
        for regular, italic in zip('ϕϵϑϱ', '𝜙𝜖𝜗𝜚'):
            w, d = paths[regular]
            g = self.symbol(italic, w+44, stroke(d, 54).transform(1, 0, .095, 1, 7, 0))
            self.accent[g] = w//2+64
        for char in '↑↓':
            p = stroke('M235 -80 Q250 284 253 664 M79 472 Q188 571 253 664 Q314 554 404 480', 55)
            if char == '↓':
                p = p.transform(-1, 0, 0, -1, 485, 570)
            self.symbol(char, 485, p)

    def step17(self):
        # Re-stroke each circle at its target size, including display operators.
        for char in '⊗⊕⊖⨂⨁':
            def circled(h):
                weight = 52 if h < 900 else 63
                r = (h-weight)/2
                ring = stroke(RING, weight/r)
                line = 'M-.69 -.69 L.69 .69 M-.69 .69 L.69 -.69' if char in '⊗⨂' else 'M-.98 0 L.98 0'
                if char in '⊕⨁':
                    line += ' M0 -.98 L0 .98'
                bars = stroke(line, weight/r, joined=True)
                return h+120, ink(*(p.transform(r, 0, 0, r, h/2+60, 285) for p in (ring, bars)))
            if char in '⨂⨁':
                self.sizes(char, [780, 1000, 1190, 1490], circled)
            else:
                self.put(self.map_char(char), *circled(646))

    def step18(self):
        # Typst uses the math asterisk, not the ASCII star, for conjugates.
        self.symbol('∗', 540, stroke('M285 510 L251 60 M90 400 L449 173 M79 171 L460 399', 52))

    def step19(self):
        # Preserve the direction of the upper shaft: ⇆ and ⇌ are not synonyms.
        def shaft(width, y, left=False, head='both', both_ends=False):
            end = width-78
            d = f'M78 {y-6} Q{width/2} {y+6} {end} {y}'
            for sign, side in ((1, 'up'), (-1, 'down')):
                if head in (side, 'both'):
                    d += f' M{end-183} {y+sign*154} Q{end-102} {y+sign*64} {end} {y}'
                if both_ends:
                    d += f' M260 {y+sign*154} Q162 {y+sign*62} 78 {y-6}'
            with sizes_of(char):
                p = stroke(d, 51)
            return p.transform(-1, 0, 0, 1, width, 0) if left else p

        for char in '⇄⇆⇋⇌⇀⇁↼↽⟶⟵⟷':
            names = []
            for i, w in enumerate((1410, 1910, 2440, 3020, 3800, 4800)):
                if char in '⇄⇆⇋⇌':
                    left = char in '⇆⇋'
                    full = char in '⇄⇆'
                    parts = (shaft(w, 410, left, 'both' if full else 'up'),
                             shaft(w, 160, not left, 'both' if full else 'down'))
                else:
                    side = 'up' if char in '⇀↼' else 'down' if char in '⇁↽' else 'both'
                    parts = (shaft(w, 285, char in '↼↽⟵', side, char == '⟷'),)
                if not i:
                    name = base = self.symbol(char, w, *parts)
                else:
                    name = self.put(f'{base}.mh{i}', w, ink(*parts))
                names.append((name, w))
            self.horiz[base] = names

        # Unicode plain-text formulae should match the scripted math figures.
        for chars, rise in [('₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎', -158), ('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾', 397)]:
            for char, source in zip(chars, '0123456789+−=()'):
                base = self.name(source)
                glyph = deepcopy(self.glyf[base])
                glyph.removeHinting()
                glyph.coordinates.scale((.67, .67))
                glyph.coordinates.translate((12, rise))
                glyph.coordinates.toInt()
                self.put(self.map_char(char), .67*self.metrics[base][0]+24, glyph)
        self.symbol('•', 349, stroke('M170 275 L178 300', 137))
        self.symbol('∙', 312, stroke('M150 277 L159 298', 97))
        self.symbol('⦵', 743, stroke('M375 575 C-14 569 -30 -5 358 -5 C750 -5 770 575 375 575 Z M41 278 L698 292', 49))
        self.symbol('∘', 420, stroke('M215 434 C17 434 14 138 204 138 C400 138 411 434 215 434 Z', 48))
        self.symbol('∆', 690, stroke('M370 660 L53 10 Q318 23 638 14 Z', 55))

        # Science notes: transpose, maps and entailment, probability, solar notation.
        for char, width, path in [
            ('⊤', 700, 'M66 584 Q314 598 636 589 M365 575 L338 15'),
            ('⊢', 712, 'M105 611 L84 -26 M100 277 Q370 292 645 287'),
            ('⊨', 712, 'M105 611 L84 -26 M103 383 L646 394 M96 166 L639 178'),
            ('↦', 970, 'M82 481 L67 82 M79 278 Q491 295 902 285 M739 446 L902 285 L724 134'),
            ('≔', 805, 'M132 406 l2 18 M129 144 l3 17 M296 388 L730 396 M290 175 L725 187'),
            ('≃', 652, 'M67 353 C222 538 400 247 578 439 M68 156 L570 169'),
            ('𝔼', 656, 'M601 666 L155 653 L69 6 L536 22 M252 651 L166 13 M119 325 L489 337'),
            ('ℙ', 654, 'M62 0 L163 652 C744 785 742 303 116 301 M266 656 L169 5'),
            ('𝒪', 773, 'M528 630 C158 803 -155 -9 268 8 C658 22 862 722 501 676 Q407 661 359 588'),
            ('ℒ', 662, 'M88 349 C373 395 579 701 414 693 C253 686 257 123 58 17 C183 138 424 -100 595 85'),
            ('ℱ', 710, 'M50 562 C128 728 448 587 666 675 M422 629 Q267 56 123 27 Q53 12 54 99 M139 308 L527 331'),
        ]:
            self.symbol(char, width, stroke(path, 55))
        self.symbol('☉', 798, stroke('M422 626 C-21 640 -69 -53 382 -52 C842 -55 840 625 422 626 Z', 52),
                    stroke('M396 275 L402 299', 103))

    def styled(self, char, source, grow=15):
        # Bold keeps the letter's own outline and only thickens the pen.
        path = heavier(self.outline(source), grow).transform(1, 0, 0, 1, grow, 0)
        g = self.symbol(char, self.metrics[source][0]+2*grow, path)
        self.accent[g] = self.accent.get(source, self.metrics[source][0]//2)+grow
        self.italic[g] = self.italic.get(source, 0)
        return g

    def step20(self):
        # Correctness. The draft's bold was a copy of the regular outlines,
        # some of them older than the letters redrawn in rounds 03 to 12.
        for start, source in [(0x1d400, 0x41), (0x1d41a, 0x61), (0x1d468, 0x1d434), (0x1d482, 0x1d44e)]:
            for i in range(26):
                # Planck's constant fills the italic h slot.
                self.styled(chr(start+i), self.cmap.get(source+i, self.cmap[0x210e]))
        for i in range(10):
            self.styled(chr(0x1d7ce+i), self.name(str(i)))
        for i, char in enumerate(GREEK):
            sources = self.cmap.get(ord('Θ' if char == 'ϴ' else char)), self.cmap.get(0x1d6e2+i)
            for start, source in zip((0x1d6a8, 0x1d71c), sources):
                if source:
                    self.styled(chr(start+i), source)

        # Accents replace the dot. Turkish ı keeps its own, taller drawing.
        dotless = self.dotless
        for char in 'ij𝑖𝑗𝐢𝐣𝒊𝒋':
            g = self.name(char)
            stem, dot = sorted(self.outline(g).contours, key=lambda c: c.bounds[1])
            path = pathops.Path()
            stem.draw(path.getPen())
            left, _, right, top = stem.bounds
            dotless[g] = self.put(f'{g}.dtls', self.metrics[g][0], ink(path))
            tip = [x for x, y in self.glyf[dotless[g]].coordinates if y > top-40]
            self.accent[dotless[g]] = round((min(tip)+max(tip))/2)
            self.italic[dotless[g]] = self.italic.get(g, 0)
        for char, source in zip('ȷ𝚤𝚥', 'j𝑖𝑗'):
            self.alias(char, dotless[self.name(source)])

        # The original prime at three scales of use. Inside a superscript it
        # hangs from the raised baseline and keeps the full pen weight.
        prime = self.outline('minute')
        for n, char in enumerate('′″‴⁗', 1):
            if n > 2:
                self.symbol(char, 270+129*(n-1), *(prime.transform(1, 0, 0, 1, 129*i-20, 7*i) for i in range(n)))
            g = self.name(char)
            row = [prime.transform(1.56, 0, 0, 1.56, 172*i-72, 9*i-710) for i in range(n)]
            self.scripts[g] = [self.put(f'{g}.st', 300+172*(n-1), ink(*row))]*2
        self.symbol('‵', 300, prime.transform(-1, 0, 0, 1, 294, 0))

        # Scaled figures lose their weight. The original ²³⁴ were drawn at
        # 62.5% with a heavier line, so restore them and match the others.
        draft = TTFont(SOURCE)
        original = {c: draft.getBestCmap()[ord(c)] for c in '²³⁴'}
        for sup, sub, source in zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁼⁽⁾', '₀₁₂₃₄₅₆₇₈₉₊₋₌₍₎', '0123456789+−=()'):
            if sup in original:
                path = pathops.Path()
                draft['glyf'][original[sup]].draw(path.getPen(), draft['glyf'])
            else:
                path = self.outline(self.name(source)).transform(.625, 0, 0, .625, 0, 368)
                path = heavier(path, (46-pen_width(path))/2)
            left, _, right, _ = path.bounds
            for char, rise in ((sup, 0), (sub, -526)):
                self.symbol(char, right-left+54, path.transform(1, 0, 0, 1, 27-left, rise))

        # Symbols that shared a drawing with an unrelated character.
        self.alias('⊙', 'uni2299')
        self.cmap[ord('⊙')] = 'uni2299'
        self.symbol('⊙', 766, stroke(RING, 52/297).transform(297, 0, 0, 297, 383, 285),
                    stroke('M379 278 L385 294', 96))
        tilde = self.outline(self.name('∼'))
        self.alias('∼', 'uni223C')
        self.cmap[ord('∼')] = 'uni223C'
        self.symbol('∼', 700, tilde)
        # The ratio sign shared the triangles of the phonetic length mark.
        colon = self.outline('colon')
        self.alias('∶', 'ratio')
        self.cmap[ord('∶')] = 'ratio'
        self.symbol('∶', self.metrics['colon'][0], colon.transform(1, 0, 0, 1, 0, 285-(colon.bounds[1]+colon.bounds[3])/2))
        self.put('.notdef', 600, ink(
            stroke('M86 -34 L100 704 Q300 718 508 698 L494 -28 Q290 -46 86 -34 Z', 50),
            stroke('M196 470 C204 612 418 606 398 464 C385 378 300 366 296 236 M292 112 l3 14', 54)))

        # Characters whose drawing already exists, and their other case.
        self.alias('µ', self.name('μ'))
        self.alias('\u00c5', self.name('\u212b'))  # NFC-equivalent, so escape both
        self.alias('Đ', self.name('Ð'))
        self.symbol('å', self.metrics['a'][0], self.outline('a'),
                    self.outline(self.name('˚')).transform(1, 0, 0, 1, 118, -62))

    def step21(self):
        # Stretching. Sizes up to about seven ems were already drawn one by one;
        # beyond them a straight piece repeats between hand-drawn ends.
        def fence(char, w, stems, bottom, top, middle=None, weight=54):
            # Paths are given upright, then laid on their side for joined().
            flip = (-1, 0, 0, 1, w, 0) if char in ')]}⌉⌋' else (1, 0, 0, 1, 0, 0)
            def draw(d, low=-99999, high=99999):
                # The sizes drawn one by one are written downwards, so the pieces are too.
                up = float(d.split()[1]) < 400 and char not in '√'
                with sizes_of(char):
                    p = stroke(d, weight, held('y', low, high), back=up)
                return p.transform(*flip).transform(0, 1, 1, 0, 0, 0)
            long, far = 200 if middle else 300, 99999
            x = 'x', draw(' '.join(f'M{x} -60 V{long+60}' for x in stems), far), long, 1, 1
            parts = [('b', draw(bottom[0], high=bottom[1]-300), bottom[1], 0, 1), x,
                     ('t', draw(top[0], far if char == '√' else 300), top[1], 1, 0)]
            if middle:
                parts[2:2] = [('m', draw(middle[0], 300, middle[1]-300), middle[1], 1, 1), x]
            self.joined(char, 'Vert', w, parts)
        for char in '()':
            fence(char, 646, [117], ('M524 27 C230 560 117 1390 117 2120 V2660', 2600),
                  ('M556 2573 C286 2040 117 1210 117 480 V-60', 2600))
        for char in '[]':
            fence(char, 408, [110], ('M110 860 V310 Q106 120 101 27 L316 37', 800),
                  ('M333 773 Q209 770 122 760 Q111 610 110 490 V-60', 800))
        for char in '⌈⌉':
            fence(char, 465, [104], ('M95 27 Q103 170 104 310 V860', 800),
                  ('M362 773 L114 761 Q105 610 104 490 V-60', 800))
        for char in '⌊⌋':
            fence(char, 465, [104], ('M104 860 V310 Q100 120 97 27 L345 38', 800),
                  ('M104 -60 V490 Q105 640 118 773', 800))
        for char in '{}':
            fence(char, 580, [278], ('M438 29 C178 49 278 281 278 560 V1160', 1100),
                  ('M467 1071 C220 1057 278 819 278 540 V-60', 1100),
                  ('M278 -60 V520 Q282 768 76 800 Q280 824 278 1080 V1660', 1600), 58)
        for char in '|∣':
            fence(char, 242, [120], ('M112 27 Q119 150 120 320 V860', 800), ('M120 -60 V480 Q121 640 128 773', 800))
        for char in '‖∥':
            fence(char, 402, [120, 282], ('M112 27 Q119 150 120 320 V860 M274 27 Q281 150 282 320 V860', 800),
                  ('M120 -60 V480 Q121 640 128 773 M282 -60 V480 Q283 640 290 773', 800))
        fence('√', 793, [675], ('M49 381 Q118 427 152 435 Q217 297 295 28 C540 1180 675 2150 675 3300 V3860', 3800),
              ('M675 -60 V772 H791', 800), weight=56)

        # Solidus and backslash keep one nib at every height. In Korean fonts
        # the ASCII backslash is a won sign, so only math gets a real one.
        self.put('backslash.math', 358, ink(self.outline('slash').transform(-1, 0, 0, 1, 358, 0)))
        self.only_math['backslash'] = 'backslash.math'
        del self.vert['backslash']
        rows = {'slash': [('slash', 838)], 'backslash': [('backslash.math', 838)]}
        for i, h in enumerate((1080, 1380, 1760, 2250, 2900, 3700, 4800), 1):
            lean = 294*(h/838)**.72
            w = round(lean+92)
            def slash(mirror=(1, 0, 0, 1, 0, 0)):
                d = f'M44 {285-h/2+27} Q{44+lean*.46} {285-h*.025} {44+lean} {285+h/2-27}'
                return ink(stroke(d, 54).transform(*mirror))
            for name, mirror in (('slash', (1, 0, 0, 1, 0, 0)), ('backslash', (-1, 0, 0, 1, w, 0))):
                rows[name].append((self.put(f'{name}.mv{i}', w, slash(mirror)), evenly(slash)))
        self.vert['slash'], self.vert['backslash.math'] = rows['slash'], rows['backslash']
        self.symbol('∖', 520, stroke('M86 602 Q246 316 430 -20', 54))

        # Double arrows turn the original ⇒ and ⇔ instead of redrawing them.
        right, both = self.outline(self.name('⇒')), self.outline(self.name('⇔'))
        self.symbol('⇐', 900, right.transform(-1, 0, 0, 1, 900, 0))
        self.symbol('⇑', 640, right.transform(0, 1, -1, 0, 646, -173))
        self.symbol('⇓', 640, right.transform(0, -1, 1, 0, -6, 743))
        self.symbol('⇕', 640, both.transform(0, 1, -1, 0, 646, -165))
        for char, source, at in [('⟹', '⇒', 330), ('⟸', '⇐', 570), ('⟺', '⇔', 450), ('⟼', '↦', 400)]:
            tail, flat, head = shaft(self.outline(self.name(source)), at)
            self.symbol(char, self.metrics[self.name(source)][0]+510, tail, flat(at-9, at+519),
                        head.transform(1, 0, 0, 1, 510, 0))
        for char, at in [('→', 335), ('←', 580), ('↔', 450), ('⇒', 330), ('⇐', 570), ('⇔', 450), ('↦', 400),
                         ('⟹', 600), ('⟸', 810), *((c, 705) for c in '⟺⟼⟶⟵⟷⇀⇁↼↽⇄⇆⇋⇌')]:
            self.lengthen(char, at)
        for char, at in [('↑', 330), ('↓', 470), ('↕', 430), ('⇑', 245), ('⇓', 562), ('⇕', 440)]:
            self.lengthen(char, at, 'Vert')

        # Braces, brackets and arcs above and below an expression.
        arm = .16 if stroke.pressed else .2  # leaves room for a straight piece in the smallest brace
        over = {
            '⏞': (lambda w: f'M38 572 Q42 664 {38+min(100, w*arm)} 666 L{w/2-min(104, w*.21)} 670 Q{w/2-10} 672 {w/2-2} 764 '
                            f'Q{w/2+6} 672 {w/2+min(104, w*.21)} 670 L{w-38-min(100, w*arm)} 668 Q{w-44} 668 {w-37} 578',
                  'M38 572 Q42 664 138 668 H420', 'M-60 668 H176 Q270 672 278 764 Q286 672 380 668 H620',
                  'M-60 668 H222 Q318 668 323 578'),
            '⎴': (lambda w: f'M44 560 L51 676 Q{w/2} 690 {w-46} 680 L{w-51} 567',
                  'M44 560 L51 680 H420', None, 'M-60 680 H314 L309 567'),
            '⏜': (lambda w: f'M38 570 C{w*.2} 664 {w*.36} 692 {w/2} 692 C{w*.66} 692 {w*.82} 662 {w-37} 576',
                  'M38 570 C190 652 330 688 560 688 H960', None, 'M-60 688 H340 C570 688 710 650 863 576'),
            '⏠': (lambda w: f'M38 566 L{38+min(100, w*.2)} 680 Q{w/2} 690 {w-38-min(100, w*.2)} 684 L{w-37} 572',
                  'M38 566 L138 682 H420', None, 'M-60 682 H222 L323 572'),
        }
        for up, down in zip('⏞⎴⏜⏠', '⏟⎵⏝⏡'):
            draw, left, middle, right = over[up]
            for char, turn in ((up, (1, 0, 0, 1, 0, 0)), (down, (1, 0, 0, -1, 0, 460))):
                def nib(d, low=-99999, high=99999):
                    with sizes_of(up):
                        return stroke(d, 52, held('x', low, high, 60)).transform(*turn)
                base, records = None, []
                for i, w in enumerate((480, 620, 780, 960)):
                    name = self.symbol(char, w, nib(draw(w))) if not i else self.put(f'{base}.mh{i}', w, ink(nib(draw(w))))
                    base = base or name
                    records.append((name, w))
                self.horiz[base] = records
                end = 900 if up == '⏜' else 360
                x = 'x', nib(f'M-60 {dict(zip("⏞⎴⏜⏠", (668, 680, 688, 682)))[up]} H260', 99999), 200, 1, 1
                parts = [('l', nib(left, high=end-160), end, 0, 1), x, ('r', nib(right, 160), end, 1, 0)]
                if middle:
                    parts[2:2] = [('m', nib(middle, 160, 400), 560, 1, 1), x]
                self.joined(char, 'Horiz', None, parts)

        # Word and browsers place the label of a long arrow with these.
        self.constants.update(StretchStackTopShiftUp=111, StretchStackGapAboveMin=110,
                              StretchStackBottomShiftDown=500, StretchStackGapBelowMin=110)

        # Accents: wider hats and tildes, and arrows or bars of any length.
        for mark in '⃗⃖⃡⃑⃐̅':
            records = []
            for i, w in enumerate([395, 540, 712, 925, 1170, 1460, 1810, 2250, 2840]):
                left = -w+24
                d = f'M{left} 727 Q{-w*.51} 746 -24 739'
                if mark in '⃗⃡⃑':
                    d += ' M-153 852 L-24 739' + (' L-162 628' if mark != '⃑' else '')
                if mark in '⃖⃡⃐':
                    d += f' M{left+129} 840 L{left} 727' + (f' L{left+138} 616' if mark != '⃐' else '')
                if mark == '̅':
                    d = f'M{left} 706 Q{-w*.5} 722 -24 716'
                with sizes_of(mark):
                    p = stroke(d, 48)
                name = self.symbol(mark, 0, p) if not i else self.put(f'{records[0][0]}.mh{i}', 0, ink(p))
                self.accent[name] = -w//2
                records.append((name, w))
            self.horiz[records[0][0]] = records
        for mark in '̂̃':
            records = self.horiz[self.name(mark)]
            for w in (3480, 4240, 5200, 6400):
                d = f'M{-w+24} 646 Q{-w*.72} 744 {-w*.48} 862 L-24 658'
                if mark == '̃':
                    d = f'M{-w+24} 676 C{-w*.70} 924 {-w*.32} 516 -24 762'
                with sizes_of(mark):
                    name = self.put(f'{records[0][0]}.mh{len(records)}', 0, ink(stroke(d, 48)))
                self.accent[name] = -w//2
                records.append((name, w))
        for mark in '⃗⃖⃡⃑⃐̅̄':
            name, w = self.horiz[self.name(mark)][3]
            self.lengthen(mark, 462, path=self.outline(name).transform(1, 0, 0, 1, w, 0), size=w)

        # A combining mark has no width, which browsers read as no width at
        # any size. Only the smallest one, used in text, stays that way.
        for mark in '\u0302\u0303\u0304\u0305\u20d7\u20d6\u20e1\u20d1\u20d0':
            for name, w in self.horiz[self.name(mark)][1:]:
                self.glyf[name].coordinates.translate((w, 0))
                self.put(name, w, self.glyf[name])
                self.accent[name] = w//2
        # KaTeX and MathJax write accents as spacing characters.
        spacing = self.only_web
        spacing['backslash'] = 'backslash.math'
        for char, source in zip('ıȷ', '𝑖𝑗'):
            spacing[self.name(char)] = self.dotless[self.name(source)]
        for char, mark in (('\u02c6', '\u0302'), ('\u00af', '\u0304'), ('\u203e', '\u0305'), (None, '\u20d7')):
            path = self.outline(self.name(mark)).transform(1, 0, 0, 1, 395, 0)
            if char:
                self.alias(char, f'uni{ord(char):04X}')
                self.cmap[ord(char)] = f'uni{ord(char):04X}'
                g = self.symbol(char, 395, path)
                self.horiz[g] = [(g, 395)] + self.horiz[self.name(mark)][1:]
            else:
                g = self.put(self.name(mark)+'.sp', 395, ink(path))
            spacing[self.name(mark)] = g
        self.alias('\u02c9', self.name('\u00af'))
        self.assembly['Horiz'][self.name('\u203e')] = self.assembly['Horiz'][self.name('\u0305')]
        self.assembly['Horiz'][self.name('\u00af')] = self.assembly['Horiz'][self.name('\u0304')]
        for char, mark, small in (('^', '\u0302', '\u02c6'), ('~', '\u0303', '\u02dc')):
            g = self.name(char)
            wide = [(n, w) for n, w in self.horiz[self.name(mark)] if w > self.metrics[g][0]]
            self.horiz[g] = [(g, self.metrics[g][0])] + wide
            spacing[g] = spacing[self.name(mark)] = self.name(small)
        for mark, small in (('\u0307', '\u02d9'), ('\u0308', '\u00a8')):
            spacing[self.name(mark)] = self.name(small)

    def resized(self, source, scale, weight=54, scale_y=None):
        # An original drawing at another size, written with the same pen.
        if stroke.pressed and source in self.lines:
            # Thinning an enlarged outline would eat the light parts of its strokes.
            size = scale, scale_y or scale
            numbers = iter(range(10**6))
            d = re.sub(r'-?[\d.]+', lambda n: f'{float(n[0])*size[next(numbers) % 2]:.1f}', self.lines[source])
            return stroke(d, weight)
        path = self.outline(self.name(source)).transform(scale, 0, 0, scale_y or scale, 0, 0)
        return heavier(path, (weight-pen_width(path))/2)

    def struck(self, char, source):
        g = self.name(source)
        glyph, turnstile = self.glyf[g], source in '⊢⊨⊩'
        x, y = (glyph.xMin+glyph.xMax)/2+20*turnstile, (glyph.yMin+glyph.yMax)/2
        reach = max(268, (glyph.yMax-glyph.yMin)/2+34)*(.8 if turnstile else 1)
        lean = reach*.46+14
        x -= 16*(stroke.pressed and source == '→')  # clear of the barb
        slash = stroke(f'M{x+lean} {y+reach} Q{x+8} {y+20} {x-lean} {y-reach}', 52)
        self.symbol(char, self.metrics[g][0], self.outline(g), slash)

    def step22(self):
        # Coverage. Negations, larger operators and accented letters reuse the
        # original strokes; only shapes the original never had are drawn.
        for char, (w, d) in {
            '≅': (640, 'M67 433 C222 618 400 327 572 519 M70 262 L570 273 M68 92 L566 105'),
            '≺': (600, 'M524 538 Q404 326 76 290 Q396 262 508 40'), '≼': (600, 'M524 598 Q404 410 76 380 Q396 354 510 166 M74 14 Q300 28 514 22'),
            '≲': (596, 'M523 590 Q295 486 71 384 Q261 318 489 254 M72 62 C196 188 346 -62 520 82'),
            '⩽': (596, 'M523 572 Q295 462 71 348 Q261 266 489 190 M71 186 Q261 104 489 14'),
            '≦': (596, 'M523 622 Q295 526 71 430 Q261 366 489 300 M72 158 Q282 170 503 166 M72 6 Q282 18 503 14'),
            '⊏': (640, 'M556 512 L106 502 L94 78 L562 92'), '⊑': (640, 'M546 580 L104 572 L96 206 L552 218 M80 22 Q300 36 552 30'),
            '⊓': (600, 'M90 44 L104 522 L506 532 L496 52'), '⊔': (600, 'M104 532 L90 56 L496 66 L508 538'),
            '≍': (606, 'M70 478 Q306 298 540 488 M66 94 Q302 278 536 106'), '≀': (330, 'M172 590 C322 430 34 238 160 14'),
            '⋈': (646, 'M88 478 L78 92 L566 482 L556 88 Z'), '⋉': (626, 'M546 90 L88 478 L78 92 L556 482'),
            '⟕': (790, 'M56 482 L238 484 L226 92 L714 482 L704 88 L238 484 M48 82 L226 92'),
            '⟗': (930, 'M56 482 L238 484 L226 92 L714 482 L704 88 L238 484 M48 82 L226 92 M714 482 L880 488 M704 88 L872 94'),
            '▱': (760, 'M196 500 L700 512 L566 72 L62 60 Z'), '▭': (760, 'M70 470 Q360 482 692 474 L698 96 Q360 82 62 90 Z'),
            '⊿': (640, 'M560 560 L74 40 L570 52 Z'), '∟': (620, 'M112 560 L98 60 L560 72'), '␣': (610, 'M70 120 L62 -20 L540 -12 L544 130'),
            '⊲': (620, 'M540 520 L76 284 L548 50 Z'), '⊴': (620, 'M540 590 L76 372 L548 160 Z M72 20 Q300 32 548 28'),
            '⊧': (640, 'M105 611 L84 -26 M103 383 L560 394 M96 166 L554 178'),
            '⊩': (772, 'M105 611 L84 -26 M250 614 L228 -24 M242 280 Q470 294 706 288'),
            '⟂': (700, None), '⋄': (420, None), '∁': (500, 'M430 566 C156 690 96 420 96 280 C92 60 232 -90 432 14'),
            '⌀': (640, 'M330 510 C28 520 24 58 312 58 C604 58 620 504 330 510 Z M66 12 L566 560'),
            '⌢': (700, 'M76 210 Q330 480 624 222'), '⌣': (700, 'M76 372 Q344 96 624 384'),
            '⌜': (330, 'M284 640 L104 630 L96 440'), '⌞': (330, 'M108 160 L98 -26 L284 -16'),
            '⊸': (760, 'M64 280 L452 288 M584 384 C440 384 430 192 576 192 C718 192 726 384 584 384 Z'),
            '✓': (640, 'M66 262 Q152 176 214 40 Q356 418 584 640'), '✗': (580, 'M104 570 Q302 330 486 34 M474 592 Q300 340 88 26'),
            '♮': (500, 'M136 664 L128 110 L380 186 M372 540 L364 -66 M132 462 L374 540'),
            '♯': (540, 'M196 622 L180 -46 M364 668 L348 8 M72 410 L478 480 M64 172 L470 242'),
            'ℵ': (610, 'M92 604 L520 14 M486 616 C516 470 440 356 320 292 M206 446 C52 352 82 180 128 18'),
            'ℶ': (590, 'M92 540 C96 612 236 566 330 566 C456 566 444 440 436 30 M66 26 L524 36'),
            'ℷ': (520, 'M116 598 C318 632 330 540 322 252 C408 170 432 90 440 14 M322 252 C284 116 190 38 84 16'),
            'ℸ': (590, 'M66 540 C72 610 200 566 526 580 M430 578 Q414 300 410 8'),
            'ℜ': (720, 'M62 78 C128 -42 204 30 206 190 C210 330 236 610 104 566 C14 520 104 420 168 462 M212 500 C300 716 560 700 540 516 C526 416 400 372 246 362 M392 372 C498 316 462 26 584 14 C630 12 650 40 668 78'),
            'ℑ': (660, 'M592 610 C520 520 380 706 236 640 C84 570 130 400 286 440 M450 604 C560 420 520 86 296 14 C160 -22 40 58 82 146 C118 210 212 168 190 92'),
            '℘': (640, 'M62 232 C78 400 218 470 250 330 C282 160 190 -176 96 -182 C22 -170 100 -4 262 14 C470 30 590 160 560 312 C520 456 350 442 296 300'),
            'ς': (478, 'M436 398 C262 486 74 380 78 220 C86 72 330 96 356 -14 C364 -86 300 -134 226 -160'),
            'ϖ': (690, 'M50 408 Q340 440 640 428 M196 412 C24 246 60 6 196 12 C292 20 334 130 340 262 C330 110 386 0 494 14 C634 40 632 270 520 424'),
            'ϰ': (560, 'M66 398 C190 470 214 318 280 212 C352 92 372 -34 500 32 M492 426 C376 420 338 300 280 212 C222 118 190 2 62 -2'),
            'Ϝ': (560, 'M540 660 Q330 650 150 640 L62 4 M112 340 Q300 356 452 352'), 'ϝ': (460, 'M430 424 Q250 420 120 412 Q104 100 44 -196 M96 172 Q250 188 352 182'),
            '☿': (560, 'M278 412 C116 412 112 170 270 170 C432 170 440 412 278 412 Z M126 590 C150 380 410 380 436 594 M270 170 L262 -78 M150 44 L384 52'),
            '♁': (560, 'M280 366 C86 366 82 -44 272 -44 C470 -44 478 366 280 366 Z M282 368 L288 664 M168 530 L402 540'),
            '♃': (600, 'M86 470 C110 650 330 660 316 470 C300 330 180 230 78 172 L530 188 M424 420 L404 -70'),
            '♄': (560, 'M96 556 L384 570 M238 664 L212 120 M222 300 C300 474 474 440 454 280 C438 180 340 120 350 40 C360 -26 430 -20 460 24'),
            '⛢': (560, 'M276 330 C96 330 92 -44 268 -44 C452 -44 462 330 276 330 Z M278 332 L286 664 M168 552 Q240 594 286 664 Q326 588 404 540'),
            '♆': (600, 'M300 640 L284 -70 M96 590 C76 160 516 150 508 602 M170 60 L410 70 M44 508 L96 594 L166 520 M440 520 L508 604 L560 516 M232 560 L300 644 L366 560'),
            '⇝': (900, 'M60 292 L134 372 L246 214 L358 372 L470 214 L556 294 L850 298 M694 446 Q774 360 850 298 Q766 224 700 150'),
            '↝': (900, 'M60 236 C158 460 268 420 352 290 C436 170 538 214 620 280 L850 298 M694 446 Q774 360 850 298 Q766 224 700 150'),
            '↻': (690, 'M596 208 C540 -72 88 -60 84 278 C88 594 420 640 574 446 M600 610 L580 440 L412 438'),
            '↯': (520, 'M330 690 L106 330 L392 372 L196 -66 M168 128 L194 -68 L364 52'), '↵': (720, 'M620 560 Q630 330 606 228 Q330 222 84 236 M236 380 Q156 300 84 236 Q172 172 244 86'),
        }.items():
            if d:
                self.symbol(char, w, stroke(d, 54))
        mirrored = dict(zip('≻≽≳⩾≧⊐⊒⋊⟖⌝⌟⊣↺⊳⊵', '≺≼≲⩽≦⊏⊑⋉⟕⌜⌞⊢↻⊲⊴'))
        for char, source in mirrored.items():
            w = self.metrics[self.name(source)][0]
            self.symbol(char, w, self.outline(self.name(source)).transform(-1, 0, 0, 1, w, 0))
        tilde = stroke('M72 62 C196 188 346 -62 520 82', 54)
        self.symbol('≳', 596, stroke('M73 590 Q301 486 525 384 Q335 318 107 254', 54), tilde)
        for char, source in zip('⟂⨝☐◯אבגד🜨', '⊥⋈□○ℵℶℷℸ⊕'):
            self.alias(char, self.name(source))
        for char, source in zip('⋘⋙', '<>'):
            self.symbol(char, 840, *(self.outline(self.name(source)).transform(1, 0, 0, 1, x, 0) for x in (0, 170, 340)))
        for char, digit in zip('∛∜', '34'):
            self.symbol(char, self.metrics['radical'][0], self.outline('radical'),
                        self.resized(digit, .48, 44).transform(1, 0, 0, 1, 40, 430))

        # Small marks above an equals sign, and originals at another size.
        equal = self.outline(self.name('='))
        above = lambda path, y: path.transform(1, 0, 0, 1, 297-sum(path.bounds[::2])/2, y-path.bounds[1])
        self.symbol('≐', 595, equal, stroke('M292 550 l5 15', 88))
        self.symbol('≗', 595, equal, stroke('M300 664 C214 664 212 508 296 508 C384 508 386 664 300 664 Z', 44))
        self.symbol('≙', 595, equal, stroke('M214 494 L302 650 L382 500', 48))
        self.symbol('≜', 595, equal, stroke('M306 672 L200 504 L402 512 Z', 46))
        self.symbol('≟', 595, equal, above(self.resized('?', .42, 42), 486))
        word = [self.resized(c, .44, 40).transform(1, 0, 0, 1, x, 500) for c, x in (('d', 78), ('e', 262), ('f', 402))]
        self.symbol('≝', 595, equal, *word)
        colon = self.outline(self.name('∶'))
        self.symbol('∷', 640, colon.transform(1, 0, 0, 1, -40, 0), colon.transform(1, 0, 0, 1, 224, 0))
        for char, source, scale, w in (('▵', '△', .6, 52), ('⋆', '★', .46, 0), ('∎', '■', .62, 0), ('⋄', '◇', .5, 52), ('◊', '◇', .62, 52)):
            path = self.resized(source, scale, w, scale*(1.45 if char == '◊' else 1)) if w else \
                self.outline(self.name(source)).transform(scale, 0, 0, scale, 0, 0)
            left, low, right, high = path.bounds
            self.symbol(char, right-left+130, path.transform(1, 0, 0, 1, 65-left, 285-(low+high)/2))
        arc = stroke('M384 382 Q474 250 424 74' if stroke.pressed else 'M392 372 Q470 260 432 116', 48)
        self.symbol('∡', self.metrics[self.name('∠')][0], self.outline(self.name('∠')), arc)

        # Circles and squares around an operator.
        ring = stroke(RING, 52/297).transform(297, 0, 0, 297, 383, 285)
        for char, d in {'⊘': 'M182 86 L584 486', '⊝': 'M246 280 L520 290', '⊜': 'M244 356 L522 362 M244 214 L522 220',
                        '⊚': 'M388 414 C214 414 210 158 380 158 C556 158 558 414 388 414 Z',
                        '⊛': 'M385 434 L379 136 M250 356 L516 214 M250 212 L514 360'}.items():
            self.symbol(char, 766, ring, stroke(d, 52, joined=char == '⊘') if stroke.pressed else stroke(d, 52))
        square = 'M96 574 Q350 588 652 578 L660 8 Q350 -8 84 2 Z'
        for char, d in {'⊞': 'M372 578 L368 0 M92 284 L654 294', '⊟': 'M92 284 L654 294', '⊠': 'M96 574 L658 8 M652 578 L86 2',
                        '⊡': ''}.items():
            dot = [stroke('M369 280 L376 296', 98)] if char == '⊡' else []
            self.symbol(char, 744, stroke(f'{square} {d}', 52), *dot)
        self.symbol('☑', self.metrics[self.name('□')][0], self.outline(self.name('□')), stroke('M190 300 Q290 210 350 90 Q520 440 790 700', 56))

        # Unions, joins and coproducts at the same heights as ⨁.
        heights, nib = (780, 1000, 1190, 1490), 60
        for char, source in zip('⋃⋂⋁⋀⨄⊎', '∪∩∨∧∪∪'):
            _, low, _, high = self.outline(self.name(source)).bounds
            def grown(h):
                scale = (h-nib)/(high-low-58)
                path = self.resized(source, scale, nib if h > 600 else 57)
                left, y0, right, y1 = path.bounds
                path = path.transform(1, 0, 0, 1, 70-left, 285-(y0+y1)/2)
                w, extra = right-left+140, []
                if char in '⨄⊎':
                    r = h*.2
                    extra = [stroke(f'M{w/2} {330-r} L{w/2+6} {330+r} M{w/2-r} 326 L{w/2+r} 334', nib if h > 600 else 52)]
                return w, ink(path, *extra)
            if char == '⊎':
                self.put(self.map_char(char), *grown(high-low))
            else:
                self.sizes(char, heights, grown)
        for char in '⨆⨅':
            def boxed(h):
                w, t, b = round(h*.72+150), 285+h/2-nib/2, 285-h/2+nib/2
                d = f'M104 {t} L88 {b} L{w-100} {b+14} L{w-84} {t+4}'
                path = stroke(d, nib)
                return w, ink(path if char == '⨆' else path.transform(-1, 0, 0, -1, w, 570))
            self.sizes(char, heights, boxed)
        def dotted(h):
            r = (h-nib)/2
            return h+120, ink(stroke(RING, nib/r).transform(r, 0, 0, r, h/2+60, 285),
                              stroke(f'M{h/2+56} 278 l8 16', 118+h*.03))
        self.sizes('⨀', heights, dotted)
        turned = []
        for i, (g, h) in enumerate(self.vert[self.name('∏')]):
            path = self.outline(g).transform(-1, 0, 0, -1, self.metrics[g][0], 570)
            name = self.symbol('∐', self.metrics[g][0], path) if not i else self.put(f'uni2210.mv{i}', self.metrics[g][0], ink(path))
            turned.append((name, h))
        self.vert[self.name('∐')] = turned
        for char, source, loop in (('∯', '∬', 'M827 301 C840 548 116 500 100 270 C79 36 812 74 827 301 Z'),
                                   ('∰', '∭', 'M1181 301 C1194 560 116 512 100 270 C79 22 1166 60 1181 301 Z')):
            rows = []
            for i, (g, h) in enumerate(self.vert[self.name(source)]):
                parts = self.outline(g), stroke(loop, 48)
                name = self.symbol(char, self.metrics[g][0], *parts) if not i else self.put(f'uni{ord(char):04X}.mv{i}', self.metrics[g][0], ink(*parts))
                self.italic[name], self.kerns[name] = self.italic[g], self.kerns[g]
                rows.append((name, h))
            self.vert[self.name(char)] = rows

        # White square brackets and double angles.
        for char in '⟦⟧⟪⟫':
            def double(h):
                top, bottom, w = 285+(h-54)/2, 285-(h-54)/2, 452 if char in '⟦⟧' else min(760, 470+h//10)
                d = f'M388 {top} L112 {top-10} Q104 285 101 {bottom} L374 {bottom+10} M236 {top-6} Q228 285 225 {bottom+4}'
                if char in '⟪⟫':
                    a = w-150
                    d = ' '.join(f'M{a-67+x} {top} Q{a//2+x} {top-h*.23} {68+x} 285 L{a-89+x} {bottom}' for x in (0, 150))
                path = stroke(d, 54)
                return w, ink(path if char in '⟦⟪' else path.transform(-1, 0, 0, 1, w, 0))
            self.sizes(char, [902, 1090, 1310, 1570, 1850, 2130, 2440, 2770, 3130, 3500, 3900, 4350, 4900, 5550, 6340, 7300], double)

        # Arrows built from the original →, so they keep its head and slope.
        arrow = self.outline(self.name('→'))
        head = cut(arrow, left=590)
        self.symbol('↠', 900, arrow, head.transform(1, 0, 0, 1, -176, 0))
        self.symbol('↣', 900, cut(arrow, left=196), stroke('M58 456 Q124 384 200 312 Q126 242 66 172', 53))
        self.symbol('↪', 960, cut(arrow, left=150).transform(1, 0, 0, 1, 60, 0), stroke('M232 476 C36 494 26 306 214 313', 53))
        if stroke.pressed:  # whole strokes again, where those were cut and butted together
            point = lambda x: f'M{x-232} 510 Q{x-98} 424 {x} 338 Q{x-96} 224 {x-214} 137'
            self.symbol('↠', 900, stroke(f'M69 314 Q360 304 838 338 {point(838)} M430 502 Q564 416 662 324 Q566 216 448 129', 53))
            self.symbol('↣', 900, stroke(f'M200 312 Q440 306 838 338 {point(838)} M58 456 Q124 384 200 312 Q126 242 66 172', 53))
            self.symbol('↪', 960, stroke(f'M232 476 C36 494 26 306 214 313 Q500 308 898 338 {point(898)}', 53))
        for char, source in zip('↞↢↩↤', '↠↣↪↦'):
            w = self.metrics[self.name(source)][0]
            self.symbol(char, w, self.outline(self.name(source)).transform(-1, 0, 0, 1, w, 0))
        for char, at in (('↠', 280), ('↣', 390), ('↪', 440), ('↞', 620), ('↢', 510), ('↩', 520), ('↤', 570)):
            self.lengthen(char, at)
        def slim(y, turn=False):
            p = stroke(f'M60 {y-5} Q450 {y+6} 838 {y} M688 {y+126} Q764 {y+54} 838 {y} Q756 {y-58} 694 {y-124}', 52)
            return p.transform(-1, 0, 0, 1, 900, 0) if turn else p
        rows = (124, 446) if stroke.pressed else (146, 424)  # the inner barbs used to touch
        for char, turns in (('⇉', (0, 0)), ('⇇', (1, 1))):
            self.symbol(char, 900, slim(rows[1], turns[0]), slim(rows[0], turns[1]))
        for char, turns in (('⇈', (0, 0)), ('⇊', (1, 1)), ('⇅', (0, 1)), ('⇵', (1, 0))):
            self.symbol(char, 700, *(slim(y, t).transform(0, 1, 1, 0, 65, -165) for y, t in zip(rows, turns)))

        # Strike a relation with the slash of ≠, around its own centre.
        for char, source in zip('≢≁≄≇≉≮≯≰≱⊄⊅⊈⊉⊀⊁⋠⋡⋢⋣∌∄⊬⊭⊮⇍⇏⇎↚↛↮',
                                '≡∼≃≅≈<>≤≥⊂⊃⊆⊇≺≻≼≽⊑⊒∋∃⊢⊨⊩⇐⇒⇔←→↔'):
            self.struck(char, source)
        for char, source in zip('⊊⊋', '⊆⊇'):
            self.symbol(char, 600, self.outline(self.name(source)), stroke('M350 148 L236 -62' if stroke.pressed else 'M362 172 L236 -62', 50))
        self.symbol('∤', 330, stroke('M170 640 Q160 285 152 -70 M62 188 L262 392', 54))
        self.symbol('∦', 440, stroke('M172 640 Q160 285 152 -70 M306 640 Q294 285 286 -70 M66 178 L390 396', 54))
        for char, source, lift, bar in (('⊻', '∨', 70, 'M78 6 Q300 20 526 14'), ('⊼', '∧', -56, 'M78 626 Q300 640 526 634'),
                                        ('⊽', '∨', -56, 'M78 626 Q300 640 526 634')):
            self.symbol(char, 600, self.outline(self.name(source)).transform(1, 0, 0, 1, 0, lift), stroke(bar, 54))

        self.step22_letters()

    def step22_letters(self):
        # Blackboard bold, in the manner of the five number sets.
        for char, (w, d) in {
            '𝔸': (640, 'M54 8 L340 684 L574 8 M172 10 L390 526 M150 234 L494 242'),
            '𝔹': (650, 'M62 2 L163 654 C640 744 650 392 220 350 C730 366 660 -62 62 2 M270 660 L172 8'),
            '𝔻': (712, 'M62 4 L163 654 C846 716 780 -36 62 4 M270 660 L172 8'),
            '𝔽': (610, 'M601 666 L155 653 L60 2 M252 651 L160 6 M112 325 L480 337'),
            '𝔾': (740, 'M611 561 C584 817 143 670 84 306 C39 21 335 -110 578 92 L606 306 L400 298 M304 600 Q52 280 277 38'),
            'ℍ': (716, 'M154 660 L62 6 M264 662 L170 8 M634 668 L540 10 M112 332 L586 344'),
            '𝕁': (620, 'M218 652 L584 666 M540 664 L452 150 C410 -70 160 -60 58 66 M424 660 L336 150 Q324 60 282 10'),
            '𝕂': (650, 'M154 660 L62 6 M264 662 L170 8 M604 668 L216 306 M336 420 L580 4'),
            '𝕃': (580, 'M154 660 L62 4 L534 22 M264 662 L172 12'),
            '𝕄': (800, 'M58 6 L160 680 L388 226 L700 690 L614 8 M170 10 L250 502'),
            '𝕆': (740, 'M451 677 C78 676 -80 4 283 6 C659 14 838 698 451 677 Z M363 642 Q74 339 257 19'),
            '𝕊': (640, 'M574 574 C500 740 150 706 158 508 C172 336 510 402 494 186 C470 -52 126 -34 56 116 M312 650 C212 470 452 432 410 222 Q394 120 330 28'),
            '𝕋': (650, 'M104 652 L622 670 M322 660 L232 4 L344 8 L434 664'),
            '𝕌': (700, 'M156 664 L92 240 C64 -66 500 -70 544 240 L606 674 M266 666 L202 240 Q184 90 286 24'),
            '𝕍': (650, 'M112 668 L298 6 L632 678 M226 672 L364 142'),
            '𝕎': (900, 'M112 668 L226 6 L486 560 L590 8 L888 678 M226 672 L300 164'),
            '𝕏': (690, 'M108 668 L502 6 L620 8 L226 672 Z M640 678 L54 0'),
            '𝕐': (650, 'M108 668 L306 320 L632 678 M226 672 L366 386 M306 320 L260 2 L366 4 L412 436'),
            '𝕜': (560, 'M170 690 L66 4 M280 692 L176 6 M500 440 L214 226 M322 306 L494 4'),
            '𝟘': (580, 'M410 668 C120 660 14 8 244 8 C492 14 620 676 410 668 Z M322 636 Q110 330 212 26'),
        }.items():
            g = self.symbol(char, w, stroke(d, 48))
            self.accent[g], self.italic[g] = w//2+32, 0

        # Round-hand capitals for operators, sets and transforms.
        for char, (w, d) in {
            '𝒜': (780, 'M52 78 C76 -30 176 -6 240 104 C340 280 470 500 590 690 C560 440 540 200 580 60 C600 -20 690 0 724 84 M252 236 Q430 290 640 262'),
            'ℬ': (690, 'M300 640 Q226 300 122 10 M96 470 C104 660 330 706 440 690 C640 660 590 390 270 366 C660 398 690 -20 330 -4 C240 0 160 30 96 84'),
            '𝒞': (640, 'M440 486 C500 440 620 560 556 650 C480 740 88 470 84 190 C90 -80 420 -30 574 208'),
            '𝒟': (760, 'M346 634 Q276 300 160 40 M58 110 C96 -30 250 -10 360 14 C620 74 730 330 676 520 C620 720 260 730 142 590 C74 500 120 400 212 424'),
            'ℰ': (610, 'M540 590 C530 730 236 730 238 530 C240 420 330 384 414 382 C250 390 84 300 90 156 C100 -50 420 -30 548 170'),
            '𝒢': (680, 'M462 480 C540 450 640 560 570 652 C480 740 92 490 90 230 C100 30 420 80 560 380 C540 120 470 -130 300 -190 C180 -216 90 -130 150 -60'),
            'ℐ': (600, 'M168 604 Q262 704 372 664 T578 696 M388 666 C360 450 322 240 268 26 M56 36 Q164 -34 272 20 T476 44'),
            '𝒥': (640, 'M604 632 C490 716 230 690 220 546 C220 470 300 450 346 480 M500 676 C460 380 400 90 300 -80 C220 -210 70 -200 80 -90 C110 20 330 60 520 200'),
            '𝒦': (760, 'M96 480 C100 610 200 690 300 690 Q276 320 132 10 M690 664 C540 660 330 430 212 316 C330 380 420 370 450 240 C480 90 540 0 620 6 C670 12 700 50 722 96'),
            'ℳ': (960, 'M50 74 C70 -20 150 0 196 100 C280 290 340 500 390 686 Q376 340 402 40 Q590 390 790 690 C760 420 750 200 782 60 C804 -20 880 0 914 84'),
            '𝒩': (820, 'M50 66 C72 -20 146 0 186 90 C264 290 310 500 352 690 Q430 330 536 8 C600 260 640 470 688 610 C716 690 780 700 800 630'),
            '𝒫': (700, 'M346 634 Q276 300 150 4 M96 440 C96 640 330 706 460 690 C720 640 640 300 280 330'),
            '𝒬': (800, 'M528 630 C158 803 -155 -9 268 8 C658 22 862 722 501 676 Q407 661 359 588 M256 142 C360 196 440 100 500 20 C560 -56 660 -50 730 40'),
            'ℛ': (760, 'M346 634 Q276 300 150 4 M96 440 C96 640 330 706 450 690 C680 650 620 380 288 356 C420 372 460 250 490 140 C520 20 570 0 630 8 C680 16 706 56 722 96'),
            '𝒮': (640, 'M584 560 C610 720 310 730 300 540 C300 410 450 330 430 190 C406 -30 100 -60 74 100 C70 200 200 220 236 130'),
            '𝒯': (720, 'M74 552 C96 690 232 704 372 664 C490 632 602 640 692 714 M438 654 C408 430 368 230 316 66 Q286 -14 206 10'),
            '𝒰': (820, 'M72 520 C90 640 180 710 246 680 C330 620 130 230 196 80 C290 -90 560 150 700 690 C660 440 630 200 652 70 C670 -20 740 -10 778 80'),
            '𝒱': (740, 'M72 520 C90 640 170 710 236 680 C300 630 250 300 262 10 C420 180 540 400 580 560 C600 680 680 710 712 640'),
            '𝒲': (970, 'M72 520 C90 640 170 710 230 680 C284 620 230 300 238 10 C370 190 470 420 520 660 Q490 330 516 10 C680 200 790 410 816 560 C830 690 910 710 942 640'),
            '𝒳': (770, 'M96 540 C120 680 240 720 306 640 C380 520 370 260 440 100 C500 -30 640 -10 690 110 M716 630 C660 720 570 680 520 580 C420 380 320 230 230 90 C170 -20 80 -10 62 70'),
            '𝒴': (720, 'M80 540 C100 660 190 710 254 670 C320 610 190 390 246 310 C340 220 540 400 640 690 C600 380 530 60 400 -100 C300 -220 130 -220 130 -110 C150 0 360 40 560 180'),
            '𝒵': (700, 'M112 520 C130 700 290 710 400 660 C500 620 580 640 650 700 Q400 330 90 34 C200 110 300 90 390 40 C490 -20 590 -20 632 90'),
        }.items():
            if stroke.pressed:  # a slanted end needs to start inside the bowl
                d = d.replace('M346 634', 'M349 652')
            g = self.symbol(char, w, stroke(d, 55))
            self.accent[g], self.italic[g] = w//2+50, 0

        # Greek letters that had no drawing, in all four styles.
        for char in 'ςϖϰ':
            i, g = GREEK.index(char), self.name(char)
            self.accent[g], self.italic[g] = self.metrics[g][0]//2+25, 0
            slanted = self.outline(g).transform(1, 0, .095, 1, 7, 0)
            it = self.symbol(chr(0x1d6fc-26+i), self.metrics[g][0]+44, slanted)
            self.accent[it], self.italic[it] = self.metrics[g][0]//2+64, 0
            self.styled(chr(0x1d6a8+i), g)
            self.styled(chr(0x1d71c+i), it)

        # Accented letters are the original letters under the original accents.
        flat = self.outline(self.name('ˇ'))
        middle = flat.bounds[1]+flat.bounds[3]
        marks = {0x300: '`', 0x301: '´', 0x303: '˜', 0x306: '˘', 0x307: '˙', 0x308: '¨', 0x30a: '˚', 0x30b: '˝', 0x30c: 'ˇ'}
        marks = {cp: self.outline(self.name(c)) for cp, c in marks.items()}
        marks[0x302] = flat.transform(1, 0, 0, -1, 0, middle)
        marks[0x304] = stroke('M90 640 Q190 652 312 648', 46)
        hooks = {0x327: self.outline(self.name('¸')), 0x328: self.outline(self.name('˛')),
                 0x326: self.outline('comma').transform(.8, 0, 0, .8, 0, -190)}
        quote = self.outline(self.name('’'))
        def band(path, low, high):
            box = cut(path, bottom=low, top=high).bounds
            return (box[0]+box[2])/2
        ranges = (0xc0, 0x180), (0x1cd, 0x1d5), (0x218, 0x21c), (0x1e80, 0x1e86), (0x1ef2, 0x1ef4)
        for cp in (cp for a, b in ranges for cp in range(a, b)):
            base, *accents = unicodedata.normalize('NFD', chr(cp))
            if cp in self.font.getBestCmap() or len(accents) != 1 or ord(base) > 0x7a:
                continue
            mark, g = ord(accents[0]), self.name(base)
            if mark in marks and base in 'ij':
                g = self.dotless[g]
            letter, w = self.outline(g), self.metrics[self.name(base)][0]
            left, low, right, high = letter.bounds
            if chr(cp) in 'ďľťĽ':
                dx = band(letter, high-160, high)+dict(d=78, L=170).get(base, 150)-quote.bounds[0]
                accent = quote.transform(1, 0, 0, 1, dx, 640-quote.bounds[3])
                w = max(w, round(accent.bounds[2]+36))
            elif mark in hooks or chr(cp) in 'ģ':
                accent = hooks.get(mark, hooks[0x326])
                a, b, c, d = accent.bounds
                x = band(letter, low, low+90)
                if mark == 0x328:
                    x = right-0.36*(c-a)
                accent = accent.transform(1, 0, 0, 1, x-(a+c)/2, min(0, low+16) if mark != 0x326 else 0)
                if chr(cp) == 'ģ':
                    accent = self.outline(self.name('‘')).transform(.8, 0, 0, .8, 0, 0)
                    a, b, c, d = accent.bounds
                    accent = accent.transform(1, 0, 0, 1, band(letter, high-120, high)-(a+c)/2, high+70-b)
            else:
                accent = marks[mark]
                a, b, c, d = accent.bounds
                scale, gap = (.9, 24) if high > 500 else (1, b-40-421)
                # Windows clips text above 850 units, which ĥ and Ĝ would reach.
                if high+gap+scale*(d-b) > 846:
                    gap = 14
                    scale = min(scale, (846-high-gap)/(d-b))
                x = band(letter, high-150, high)+.14*(gap+(d-b)/2)
                accent = accent.transform(scale, 0, 0, scale, x-scale*(a+c)/2, high+gap-scale*b)
            self.symbol(chr(cp), w, letter, accent)

        # The same accents over a formula, and their spacing forms for the web.
        for cp in (0x300, 0x301, 0x306, 0x30a, 0x30b, 0x30c):
            a, b, c, d = marks[cp].bounds
            g = self.symbol(chr(cp), 0, marks[cp].transform(1, 0, 0, 1, -24-c, 640-b))
            self.accent[g] = round((a-c)/2-24)
            self.only_web[g] = self.name({0x300: '`', 0x301: '´', 0x306: '˘', 0x30a: '˚', 0x30b: '˝', 0x30c: 'ˇ'}[cp])
        self.alias('\u02ca', self.name('´'))
        self.alias('\u02cb', self.name('`'))

        # Fixed-width spaces and hyphens, so spacing never changes the font.
        for cp, w in {0x2000: 500, 0x2001: 1000, 0x2002: 500, 0x2003: 1000, 0x2004: 333, 0x2005: 250, 0x2006: 167, 0x2007: 560,
                      0x2008: 230, 0x2009: 200, 0x200a: 100, 0x200b: 0, 0x200c: 0, 0x200d: 0, 0x202f: 200, 0x205f: 222,
                      0x2060: 0, 0xfeff: 0}.items():
            self.put(self.map_char(chr(cp)), w, TTGlyphPen(None).glyph())
        self.alias('\u2011', self.name('‐'))
        self.alias('\u2012', self.name('–'))

    def step23(self):
        # Texture. No original letter, figure or syllable is redrawn here: the
        # symbols added in earlier rounds move toward them, and small sizes
        # get the same outlines with the pen weight that scaling takes away.
        for char in '𝔸𝔹ℂ𝔻𝔼𝔽𝔾ℍ𝕀𝕁𝕂𝕃𝕄ℕ𝕆ℙℚℝ𝕊𝕋𝕌𝕍𝕎𝕏𝕐ℤ𝕜𝟘𝟙':
            g = self.name(char)
            self.put(g, self.metrics[g][0], ink(heavier(self.outline(g), 2.5)))
        path = stroke('M523 570 Q295 446 71 330 Q261 246 489 160 M72 8 Q282 21 503 25', 54)
        self.symbol('≤', 596, path)
        self.symbol('≥', 596, path.transform(-1, 0, 0, 1, 596, 0))
        self.struck('≰', '≤')
        self.struck('≱', '≥')

        # Function names share the slant of the variables. ss02 stands them up.
        latin = [chr(c) for c in (*range(0x41, 0x5b), *range(0x61, 0x7b))]
        for char in latin+['ı', 'ȷ']:
            g = self.name(char)
            left, _, right, _ = self.outline(g).bounds
            path = self.outline(g).transform(1, 0, -.19, 1, 0, 0)
            a, _, b, _ = path.bounds
            self.upright[g] = self.put(f'{g}.up', self.metrics[g][0]+b-a-right+left, ink(path.transform(1, 0, 0, 1, left-a, 0)))
            self.accent[self.upright[g]], self.italic[self.upright[g]] = round(left+(b-a)/2), 0

        # Figures of one width for tables and column arithmetic.
        for char in '0123456789':
            g = self.name(char)
            left, _, right, _ = self.outline(g).bounds
            self.tabular[g] = self.put(f'{g}.tf', 560, ink(self.outline(g).transform(1, 0, 0, 1, 280-(left+right)/2, 0)))

        # 72% and 57% scripts would leave strokes of 43 and 34 units next to 60.
        italic = [chr(c) for c in range(0x1d434, 0x1d468) if c in self.cmap]+['ℎ']
        greek = [chr(0x1d6e2+i) for i in range(58) if 0x1d6e2+i in self.font.getBestCmap()]+list('ΓΔΘΛΞΠΣΦΨΩ')
        marks = list('0123456789+−=±∓×÷⋅∗∘<>≤≥≠≈∼≡∈∉⊂⊆∪∩∧∨→←↔⇒∞∂∇∅!,.:;†‡⊗⊕⊥∥∣|()[]/ℏℓ⊙☉')
        glyphs = [self.name(c) for c in latin+italic+greek+marks]
        # Growing a stroke of changing width leaves tiny teeth where curves join.
        drawn = {self.name(c) for c in marks+list('𝑥ανρθςϵϑϕϖϱϰ𝛼𝜈𝜌𝜃𝜍𝜖𝜗𝜙𝜛𝜚𝜘𝜕𝛻')} if stroke.pressed else set()
        drawn -= {self.name(c) for c in '023456789!,.:;/ℓ'}
        for g in dict.fromkeys(glyphs+list(self.dotless.values())+list(self.upright.values())):
            path = self.outline(g)
            nib, small = min(62, max(52, pen_width(path))), []
            for level, scale, weight in (('st', .72, 47), ('sts', .57, 42)):
                grow = max(0, (weight/scale-nib)/2)
                thick = heavier(path, grow)
                if g in drawn:
                    thick = pen.smooth(thick)
                name = self.put(f'{g}.{level}', self.metrics[g][0]+2*grow, ink(thick.transform(1, 0, 0, 1, grow, 0)))
                if g in self.accent:
                    self.accent[name] = round(self.accent[g]+grow)
                if g in self.italic:
                    self.italic[name] = self.italic[g]
                # A fence in an exponent grows into the same larger sizes.
                for axis, table in (('Vert', self.vert), ('Horiz', self.horiz)):
                    if g in table:
                        table[name] = [(name, table[g][0][1])]+table[g][1:]
                    if g in self.assembly[axis]:
                        self.assembly[axis][name] = self.assembly[axis][g]
                small.append(name)
            self.scripts[g] = small

    def unhint(self):
        # A quarter of the syllables and every new glyph have no instructions.
        # At 12 to 14 px FreeType drew the hinted ones 6 to 9% darker on average,
        # so one line of text looked uneven. Outlines and widths do not change.
        glyf = self.font['glyf']
        for g in glyf.keys():
            glyf[g].removeHinting()
        for tag in ('cvt ', 'fpgm'):
            del self.font[tag]
        self.font['prep'].program.fromBytecode(bytes.fromhex('b801ff85b0048d'))
        self.font['head'].flags &= ~0b11100

    def step24(self):
        # The original is under the OFL. A derivative has to stay under it, name
        # it in the file and carry every copyright notice, and OFL fonts have no
        # embedding limits. Nothing is drawn in this round.
        names = self.font['name']
        notice = names.getDebugName(0)
        for lang, about in (
                (0x409, 'Unofficial derivative of KCC-Sonkeechung by Korea Copyright Commission. '
                        'Hangul outlines unchanged; mathematics by Jiwon Park, park@jiwon.me.'),
                (0x412, '한국저작권위원회 KCC 손기정체의 비공식 파생 서체. '
                        '한글 윤곽은 원작 그대로이며 수식은 박지원(park@jiwon.me)이 다듬었습니다.')):
            for name, text in ((0, f'{notice} {COPYRIGHT}'), (10, about), (13, LICENSE), (14, 'https://openfontlicense.org')):
                names.setName(text, name, 3, 1, lang)
        self.font['OS/2'].fsType = 0

    def step25(self):
        """Pressure. The strokes themselves come from pen.py; see stroke()."""

    def step26(self):
        # Function names and units as one drawing: the original letters, set as
        # close as a hand writes them and joined where it would not lift.
        names, letter, classes = [], lambda c: self.outline(self.name(c)), self.font['GDEF'].table.GlyphClassDef.classDefs
        pairs = [s for lookup in self.font['GPOS'].table.LookupList.Lookup for s in lookup.SubTable]
        for word in words.WORDS:
            with sizes_of(word):
                parts, width = words.compose(word, letter, lambda c: self.metrics[self.name(c)][0], stroke)
            g = self.put('_'.join(self.name(c) for c in word), width, ink(*parts))
            self.accent[g] = round(width/2)
            classes[g] = 2
            names.append(([self.name(c) for c in word], g))
            # A quote or comma stands as close as it does to the letter there.
            for table in pairs:
                for row in table.PairSet:
                    for record in [r for r in row.PairValueRecord if r.SecondGlyph == self.name(word[0])]:
                        record = copy(record)
                        record.SecondGlyph = g
                        row.PairValueRecord.append(record)
                if self.name(word[-1]) in table.Coverage.glyphs:
                    table.PairSet.append(deepcopy(table.PairSet[table.Coverage.glyphs.index(self.name(word[-1]))]))
                    table.Coverage.glyphs.append(g)
            for a, b in (('μ', 'µ'), ('Ω', '\u2126')):  # the same letters as unit signs
                if a in word:
                    names.append(([self.name(c) for c in word.replace(a, b)], g))
            # Upright under ss02 and heavier in scripts, like single letters.
            left, _, right, _ = self.outline(g).bounds
            path = self.outline(g).transform(1, 0, -.19, 1, 0, 0)
            a, _, b, _ = path.bounds
            up = self.upright[g] = self.put(f'{g}.up', width+b-a-right+left, ink(path.transform(1, 0, 0, 1, left-a, 0)))
            self.accent[up] = round(left+(b-a)/2)
            for source in (g, up):
                path, self.scripts[source] = self.outline(source), []
                for level, scale, weight in (('st', .72, 47), ('sts', .57, 42)):
                    grow = max(0, (weight/scale-57)/2)
                    self.scripts[source].append(self.put(f'{source}.{level}', self.metrics[source][0]+2*grow,
                                                         ink(heavier(path, grow).transform(1, 0, 0, 1, grow, 0))))
        # Programs that split a line by script set μ (Greek) and m (Latin) apart
        # and join only the micro sign, so μ alone needs its script sizes too.
        for g in dict.fromkeys(self.name(c) for c in 'μµ'):
            if g not in self.scripts:
                self.scripts[g] = [self.put(f'{g}.{level}', self.metrics[g][0]+2*grow,
                                            ink(heavier(self.outline(g), grow).transform(1, 0, 0, 1, grow, 0)))
                                   for level, grow in (('st', (47/.72-57)/2), ('sts', (42/.57-57)/2))]
        latin = [g for cp, g in self.cmap.items() if unicodedata.name(chr(cp), '').startswith('LATIN')
                 and unicodedata.category(chr(cp))[0] == 'L' and cp < 0x2000]
        latin += [g for cp, g in self.font.getBestCmap().items() if 0xc0 <= cp < 0x250 and unicodedata.category(chr(cp))[0] == 'L']
        self.ligatures = words.rules(names, dict.fromkeys(latin+[self.name(c) for c in 'μΩ']))

    def step27(self):
        # Fraktur, regular and bold. The letters for real and imaginary parts
        # were here before in a rounder hand and now match the others.
        for bold, start in enumerate((0x1d504, 0x1d56c)):
            for i, (letter, (width, d)) in enumerate(fraktur.LETTERS.items()):
                char = chr(start+i) if bold else fraktur.TAKEN.get(letter, chr(start+i))
                lines = {'': fraktur.slanted(d)}
                if letter in 'ij':  # the last stroke is the dot
                    lines['.dtls'] = lines[''][:lines[''].rindex('M')]
                for kind, line in lines.items():
                    # The same strokes for every size, with the pen that size needs.
                    small = {} if bold else {'.st': 47/.72, '.sts': 42/.57}
                    for size, nib in {'': 84 if bold else 55, **small}.items():
                        grow = (nib-55)/2
                        with sizes_of(lines['']):
                            path = stroke(line, nib).transform(1, 0, 0, 1, grow, 0)
                        g = self.put(self.map_char(char)+kind+size, width+2*grow, ink(path))
                        self.accent[g], self.italic[g] = round((path.bounds[0]+path.bounds[2])/2), 0
                    base = self.name(char)+kind
                    if small:
                        self.scripts[base] = [base+size for size in small]
                if letter in 'ij':
                    self.dotless[self.name(char)] = base

    def rewrite(self):
        # The official font has these symbols, but in one even width unlike its
        # letters. Same shapes and widths, written by the pen of round 25 before
        # the other rounds build on them.
        for char, (w, d) in {
            '<': (500, 'M436 539 Q290 428 88 292 Q262 172 437 54'), '≪': (750, 'M470 542 Q325 432 118 292 Q290 176 462 57 M668 541 Q522 430 318 292 Q492 174 664 55'),
            '∞': (900, 'M642 474 C560 400 380 168 214 165 C60 170 90 430 246 436 C400 436 500 168 672 163 C790 170 830 400 708 444'),
            '∝': (800, 'M694 468 C560 410 400 168 214 165 C60 170 90 430 246 436 C400 430 480 180 734 162'),
            '∂': (600, 'M206 636 C330 660 450 560 465 360 C474 170 380 -12 232 4 C120 20 120 230 218 306 Q280 356 368 374'),
            '∇': (600, 'M106 517 Q300 506 506 522 Q460 392 357 190 Q322 110 302 12 Q284 70 250 120 Q120 340 108 508'),
            '∪': (600, 'M113 540 C128 250 160 70 300 66 C430 62 452 240 486 540'), '∩': (600, 'M114 64 C138 330 186 536 306 540 C430 536 450 330 487 66'),
            '⊂': (700, 'M586 498 C330 470 100 440 102 308 C112 130 370 124 588 122'), '⊃': (700, 'M102 478 C380 476 570 430 588 292 C588 170 360 132 104 102'),
            '⊆': (600, 'M458 526 C280 530 94 500 95 360 C104 220 300 214 484 226 M94 56 Q300 62 500 60'),
            '∋': (700, 'M100 476 C360 478 580 430 597 330 C604 200 380 130 106 102 M70 290 Q320 300 584 304'),
            '∧': (600, 'M88 84 Q230 330 300 562 Q380 320 512 84'), '∨': (600, 'M90 562 Q220 330 302 84 Q400 330 512 562'),
            '→': (900, 'M69 314 Q360 304 838 338 M606 510 Q740 424 838 338 Q742 224 624 137'),
            '←': (900, 'M840 325 Q500 312 68 330 M297 508 Q166 412 68 330 Q176 218 290 130'),
            '↔': (900, 'M50 312 Q400 318 850 322 M626 506 Q744 424 852 322 Q750 220 634 130 M273 498 Q146 408 48 314 Q150 206 266 120'),
            '↕': (900, 'M452 724 Q460 360 452 -82 M256 506 Q366 610 452 728 Q546 612 632 500 M268 140 Q366 34 452 -84 Q556 32 642 150'),
            '⇒': (900, 'M92 427 L736 428 M82 223 L738 234 M576 572 Q710 470 832 344 Q734 206 608 84'),
            '⇔': (900, 'M138 425 L764 428 M136 221 L764 233 M604 570 Q742 470 860 344 Q760 206 636 84 M294 572 Q160 470 42 342 Q140 206 262 84'),
            '↗': (900, 'M158 62 Q400 330 716 596 M434 570 Q580 590 718 598 Q706 450 694 302'), '↘': (900, 'M160 602 Q400 330 716 66 M690 362 Q710 210 718 64 Q580 84 428 94'),
            '≡': (600, 'M96 406 Q300 418 506 418 M102 266 L494 271 M97 116 L506 120'), '∼': (700, 'M113 208 C160 330 210 380 268 362 C360 330 400 216 490 209 C560 214 576 290 584 370'),
            '∽': (600, 'M56 320 C120 240 190 232 256 254 C340 300 470 372 552 254'), '~': (600, 'M40 252 C100 320 160 340 246 318 C340 270 440 200 546 322'),
            '∠': (600, 'M424 470 Q290 330 128 152 Q310 160 502 153'), '⊥': (700, 'M362 602 Q348 360 346 110 M70 105 Q340 106 628 111'),
            '△': (900, 'M446 582 Q330 330 162 58 Q440 54 738 60 Q600 330 450 578'), '▽': (900, 'M162 534 Q450 528 738 534 Q600 290 450 8 Q330 270 166 528'),
            '▷': (900, 'M228 578 Q500 440 754 300 Q500 130 228 2 Q222 300 232 572'), '◇': (900, 'M450 655 L100 300 L450 -52 L802 300 Z'), '□': (900, 'M190 540 L712 544 L710 54 L192 52 Z'),
            '¬': (800, 'M112 310 Q390 314 674 330 Q676 230 670 138'),
            '○': (900, 'M450 632 C270 630 146 480 146 320 C146 120 270 -14 450 -12 C650 -6 754 130 752 320 C750 520 640 634 450 632 Z'),
        }.items():
            self.lines[char] = d
            path = stroke(d, 53 if char in '→←↔↕⇒⇔↗↘' else 54 if char in '△▽▷◇□○' else 58)
            self.symbol(char, w, path)
            if char in '∂∇':  # the slanted form that Typst and LaTeX put into formulas
                self.symbol('𝜕' if char == '∂' else '𝛻', w+60, path.transform(1, 0, .12, 1, 0, 0))
            twin = dict(zip('<≪⊆↗↘▷', '>≫⊇↖↙◁')).get(char)
            if twin:
                self.symbol(twin, w, path.transform(-1, 0, 0, 1, w, 0))
        dots = lambda d: stroke(d, 94)
        self.symbol('≒', 650, stroke('M116 370 Q330 380 540 364 M102 227 L538 232', 58), dots('M168 515 l5 14 M453 68 l5 14'))
        self.symbol('∴', 700, dots('M178 203 l5 14 M505 200 l5 14 M328 500 l5 14'))
        self.symbol('∵', 700, dots('M178 490 l5 14 M500 492 l5 14 M340 205 l5 14'))

    def finish(self):
        # Combining marks carry no width and are skipped by kerning.
        classes = self.font['GDEF'].table.GlyphClassDef.classDefs
        for cp, g in self.font.getBestCmap().items():
            if 0x300 <= cp <= 0x36f or 0x20d0 <= cp <= 0x20f0:
                classes[g] = 3
        self.font['head'].flags |= 1 << 3
        self.font['OS/2'].recalcAvgCharWidth(self.font)
        names = self.font['name']
        names.removeNames(platformID=1)

    def export(self, stage):
        f = self.font
        stroke.pressed = stage >= 25
        if stroke.pressed:
            self.rewrite()
        for n in range(1, stage+1):
            getattr(self, f'step{n:02}')()
        # Browsers shape formulas as ordinary text. There ss01 selects the
        # real backslash and accents that stand on their own.
        for tag, mapping, only in (('liga', self.ligatures, None), ('ccmp', self.only_math, 'math'), ('dtls', self.dotless, None),
                                   ('ss01', self.only_web, None), ('ss02', self.upright, None),
                                   ('tnum', self.tabular, None), ('ssty', self.scripts, None)):
            if mapping:
                self.feature(tag, mapping, only)
        if stage >= 20:
            self.finish()
        if stage >= 23:
            self.unhint()
        self.extended.update(g for group in self.vert.values() for g, _ in group)
        f.getReverseGlyphMap(rebuild=True)
        buildMathTable(f, constants=self.constants, italicsCorrections=self.italic,
                       topAccentAttachments=self.accent, extendedShapes=self.extended,
                       mathKerns=self.kerns, minConnectorOverlap=LAP, vertGlyphVariants=self.vert,
                       horizGlyphVariants=self.horiz, vertGlyphAssembly=self.assembly['Vert'],
                       horizGlyphAssembly=self.assembly['Horiz'])
        version = version_of(stage)
        postscript = TARGET.stem
        names = {1: FAMILY, 3: f'{version};{postscript}', 4: FAMILY+' Regular',
                 5: 'Version '+version, 6: postscript, 16: FAMILY}
        for record in f['name'].names:
            if record.nameID in names:
                record.string = names[record.nameID].encode(record.getEncoding())
        f['head'].fontRevision = float(version)
        if 'DSIG' in f:
            del f['DSIG']
        f['OS/2'].recalcUnicodeRanges(f)
        if self.ligatures:
            f['OS/2'].usMaxContext = maxCtxFont(f)
        f.save(TARGET)


LAST = len([k for k in vars(Design) if k[:4] == 'step' and k[4:].isdigit()])
SHEETS = {15: 'quantum-proof', 19: 'chemistry-proof', 20: 'bold-proof', 21: 'stretch-proof', 22: 'coverage-proof',
          23: 'texture-proof', 25: 'pressure-proof', 26: 'words-proof', 27: 'fraktur-proof'}
DOCS = ('example', 'proof', 'marks', 'quantum', 'quantum-proof', 'chemistry',
        'chemistry-proof', 'science', 'science-proof', 'bold-proof', 'stretch-proof', 'coverage-proof',
        'texture-proof', 'pressure-proof', 'words-proof', 'fraktur-proof')

def compile_typst(source, output, stage):
    path, face = (TARGET.parent, FAMILY) if stage else (Path('.'), 'KCC-Sonkeechung Fill2 Math')
    subprocess.run(['typst', 'compile', '--ignore-system-fonts', '--font-path', str(path),
                    '--input', 'face='+face, '--ppi', '144', source, str(output)], check=True)


def validate():
    source, result = TTFont(SOURCE), TTFont(TARGET, checkChecksums=2)
    assert result['name'].getBestFamilyName() == FAMILY
    assert result['name'].getDebugName(6) == TARGET.stem
    assert result['name'].getDebugName(5) == 'Version ' + version_of(LAST)
    names = result['name']
    for lang in (0x409, 0x412):
        text = {n: names.getName(n, 3, 1, lang).toUnicode() for n in (0, 10, 13, 14)}
        assert source['name'].getDebugName(0) in text[0] and COPYRIGHT in text[0]
        assert text[13] == LICENSE and text[14] == 'https://openfontlicense.org'
    assert not any('CC BY' in str(r) or 'CCL' in str(r) for r in names.names) and result['OS/2'].fsType == 0
    before, after = source.getBestCmap(), result.getBestCmap()
    def drawing(font, name):
        g = font['glyf'][name]
        return list(g.coordinates), list(g.flags), list(g.endPtsOfContours), font['hmtx'][name]
    assert before.keys() <= after.keys()
    for cp in range(0xac00, 0xd7a4):
        g = before[cp]
        assert g == after[cp] and drawing(source, g) == drawing(result, g), hex(cp)
    # Latin and Greek letters keep the draft's outline, except those that
    # rounds 11 and 12 redrew because they were copies of another letter.
    for char in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyzβγδεζηικλμξπστυφχψωΓΔΘΛΞΠΣΦΨΩ':
        assert drawing(source, before[ord(char)]) == drawing(result, after[ord(char)]), char
    assert all(ord(ch) in after for ch in '∗ℏ†⊗⊕⨂⨁𝕀𝟙ℋϕ𝜙')
    m = result['MATH'].table
    assert all(ord(ch) in after for ch in '₀₁₂₃₄₅₆₇₈₉₊₋⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻•∙⦵∘∆')
    assert all(ord(ch) in after for ch in '⊤⊢⊨↦≔≃𝔼ℙ𝒪ℒℱ☉')
    # Bold must be heavier than the letter it came from, not a copy of it.
    glyphs = result.getGlyphSet()
    def nib(char):
        path = pathops.Path()
        glyphs[after[ord(char)]].draw(path.getPen())
        return pen_width(path)
    for bold, regular in zip('𝐀𝐚𝐱𝟎𝟏𝑨𝒂𝒙𝛂𝛎𝛒𝛉𝜶', 'Aax01𝐴𝑎𝑥ανρθ𝛼'):
        assert 22 < nib(bold)-nib(regular) < 38, bold
    # Added strokes swell and thin about as much as the original ones do.
    for char, side in (('−', 0), ('=', 0), ('≡', 0), ('⊢', 0), ('|', 1), ('‖', 1), ('⟶', 0)):
        path = pathops.Path()
        glyphs[after[ord(char)]].draw(path.getPen())
        path = path.transform(0, 1, 1, 0, 0, 0) if side else path
        left, _, right, _ = path.bounds
        rows = [section(path, left+(right-left)*(.2+.01*k)) for k in range(41)]
        for k in range(min(map(len, rows))):
            widths = [row[k][1]-row[k][0] for row in rows]
            middle = sum(widths)/len(widths)
            assert max(widths)-min(widths) > .05*middle and .8*middle < min(widths) and max(widths) < 1.3*middle, (char, widths)
    kern = result['GPOS'].table.LookupList.Lookup[1].SubTable[0]
    spaces = [{r.SecondGlyph: r.Value1.XAdvance for r in kern.PairSet[kern.Coverage.glyphs.index(g)].PairValueRecord}
              for g in ('m', 'k_m')]
    assert spaces[0] == spaces[1]
    assert result['glyf']['.notdef'].numberOfContours and after[ord('⊙')] != after[ord('◉')]
    features = {r.FeatureTag for r in result['GSUB'].table.FeatureList.FeatureRecord}
    assert {'liga', 'dtls', 'ssty', 'sups', 'subs', 'ss01', 'ss02', 'tnum'} <= features
    # A joined word takes no more room than its letters and comes in all styles.
    for word in words.WORDS:
        g = '_'.join(after[ord(c)] for c in word)
        assert result['hmtx'][g][0] < 1.02*sum(result['hmtx'][after[ord(c)]][0] for c in word), word
        assert all(result['glyf'][g+kind].numberOfContours for kind in ('', '.up', '.st', '.sts', '.up.st', '.up.sts')), word
    # Fraktur is complete in both weights and without dots; the regular also in script sizes.
    for i, letter in enumerate(fraktur.LETTERS):
        plain, bold = fraktur.TAKEN.get(letter, chr(0x1d504+i)), chr(0x1d56c+i)
        assert 22 < nib(bold)-nib(plain) < 38, letter
        assert all(after[ord(plain)]+size in result['glyf'].glyphs for size in ('.st', '.sts')), letter
    assert all(after[ord(c)]+'.dtls' in result['glyf'].glyphs for c in '𝔦𝔧𝖎𝖏')
    assert len({result['hmtx'][f'{after[ord(c)]}.tf'][0] for c in '0123456789'}) == 1
    arrows = variants(m.MathVariants, 'Horiz')
    assert all(len(arrows[after[ord(ch)]]) == 6 for ch in '⇄⇆⇋⇌⇀⇁↼↽⟶⟵⟷')
    fences = variants(m.MathVariants, 'Vert')
    assert len({tuple(h for _, h in fences[after[ord(ch)]]) for ch in '⟨⟩|∣‖∥'}) == 1
    info = m.MathGlyphInfo
    for coverage in [info.MathItalicsCorrectionInfo.Coverage, info.MathTopAccentAttachment.TopAccentCoverage,
                     info.MathKernInfo.MathKernCoverage, info.ExtendedShapeCoverage,
                     m.MathVariants.VertGlyphCoverage, m.MathVariants.HorizGlyphCoverage]:
        gids = [result.getGlyphID(g) for g in coverage.glyphs]
        assert gids == sorted(set(gids))
    for axis in ('Vert', 'Horiz'):
        groups = variants(m.MathVariants, axis)
        for base, sizes in groups.items():
            assert not sizes or base == sizes[0][0]
            last = 0
            for glyph, advance in sizes:
                assert advance > last and result['glyf'][glyph].numberOfContours, glyph
                last = advance
        assembled = 0
        for construction in getattr(m.MathVariants, axis+'GlyphConstruction'):
            if not construction.GlyphAssembly:
                continue
            assembled += 1
            parts = construction.GlyphAssembly.PartRecords
            assert any(part.PartFlags for part in parts)
            # Repeating or dropping the extender must leave every seam equal.
            seams = [(a, b) for a in parts for b in parts
                     if a.EndConnectorLength and b.StartConnectorLength]
            assert parts[0].StartConnectorLength == parts[-1].EndConnectorLength == 0
            assert all(min(a.EndConnectorLength, b.StartConnectorLength) >= m.MathVariants.MinConnectorOverlap
                       for a, b in seams)
            assert all(part.FullAdvance > part.StartConnectorLength+part.EndConnectorLength-1
                       for part in parts)
        print(f'{axis}: {len(groups)} bases, {sum(map(len, groups.values()))} sizes, {assembled} assemblies')
    print(f'{len(after)-len(before)} new characters; 11,172 Hangul syllables unchanged')


def publish():
    # The web font keeps every character and all names, so the licence travels
    # with it. Only glyph names go.
    subset.main([str(TARGET), '--unicodes=*', '--layout-features=*', '--name-IDs=*', '--name-languages=*', '--no-hinting',
                 '--flavor=woff2', f'--output-file={WEB / "note.woff2"}'])
    for doc in DOCS:
        shutil.copy(f'dist/{doc}.pdf', WEB)
    shutil.copy('OFL.txt', WEB)
    # One flat folder that compiles as it is. The second name keeps old links alive.
    files = [TARGET, *(Path(f'dist/{doc}.pdf') for doc in DOCS), *sorted(Path('.').glob('*.typ')), Path('OFL.txt'),
             Path('NOTICE.md'), *(WEB / name for name in ('note.woff2', 'note-math.css', 'note-math.js'))]
    for name in ('1936SKCNoteMath.zip', 'SongijeongNoteMath.zip'):
        with ZipFile(Path('dist', name), 'w', ZIP_DEFLATED) as archive:
            for file in files:
                archive.write(file, file.name)


def compare():
    # Compare the same example rows rather than resizing different paragraphs.
    images = [Image.open(path).convert('RGB') for path in ('rounds/00.png', 'dist/proof.png')]
    regions = [(344, 474), (495, 634), (634, 796), (1310, 1500)]
    canvas = Image.new('RGB', (1740, sum(b-a for a, b in regions)), 'white')
    for col, im in enumerate(images):
        y = 0
        for top, bottom in regions:
            row = im.crop((0, top, im.width, bottom))
            box = ImageChops.difference(row, Image.new('RGB', row.size, 'white')).getbbox()
            row = row.crop(box)
            canvas.paste(row, (col*870+(870-row.width)//2, y+(bottom-top-row.height)//2))
            y += bottom-top
    canvas.save('dist/comparison.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('round', nargs='?', type=int, choices=range(LAST+1), default=LAST)
    parser.add_argument('--all', action='store_true')
    args = parser.parse_args()
    Path('rounds').mkdir(exist_ok=True)
    TARGET.parent.mkdir(exist_ok=True)
    for stage in range(args.round+1) if args.all else [args.round]:
        if stage:
            Design().export(stage)
        sheet = SHEETS.get(max((n for n in SHEETS if n <= stage), default=0), 'proof')
        compile_typst(f'{sheet}.typ', f'rounds/{stage:02}.png', stage)
    if args.round == LAST:
        validate()
        for doc in DOCS:
            compile_typst(f'{doc}.typ', f'dist/{doc}.pdf', LAST)
        compile_typst('example.typ', 'dist/example-{p}.png', LAST)
        if not args.all:
            compile_typst('proof.typ', 'rounds/00.png', 0)
        compile_typst('proof.typ', 'dist/proof.png', LAST)
        compare()
        publish()


if __name__ == '__main__':
    main()
