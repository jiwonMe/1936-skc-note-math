# /// script
# requires-python = ">=3.11"
# dependencies = ["fonttools==4.69.1", "skia-pathops==0.9.2", "pillow==13.0.0"]
# ///
"""Build cumulative design proofs from the unmodified source (1000 units/em)."""
import argparse
from copy import deepcopy
from pathlib import Path
import subprocess

from PIL import Image, ImageChops

import pathops
from fontTools.otlLib.builder import buildMathTable
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont

SOURCE = Path('draft-composite-songijeong-math.ttf')
TARGET = Path('dist/1936SKCNoteMath-Regular.ttf')
FAMILY = '1936 SKC Note Math'
VERSION = '1.020'


def stroke(d, weight=56):
    p = pathops.Path()
    parse_path(d, p.getPen())
    p.stroke(weight, pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 2)
    p.convertConicsToQuads()
    return p


def ink(*paths):
    p = pathops.Path()
    for path in paths:
        p.addPath(path)
    p.simplify(clockwise=True)
    pen = TTGlyphPen(None)
    p.draw(Cu2QuPen(pen, max_err=0.65))
    return pen.glyph()


def variants(table, axis):
    return {g: [(r.VariantGlyph, r.AdvanceMeasurement) for r in construction.MathGlyphVariantRecord]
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
            width, glyph = draw(h)
            self.put(name, width, glyph)
            records.append((name, glyph.yMax-glyph.yMin))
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
            return w, ink(stroke(path, 56))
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
                d = (f'M467 {top} C220 {top-14} 313 {top-bend} 284 {285+bend} '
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
                ring = stroke('M0 1 C-.56 1 -1 .55 -1 0 C-1 -.59 -.54 -1 0 -1 '
                              'C.58 -1 1 -.57 1 0 C1 .56 .57 1 0 1 Z', weight/r)
                line = 'M-.69 -.69 L.69 .69 M-.69 .69 L.69 -.69' if char in '⊗⨂' else 'M-.98 0 L.98 0'
                if char in '⊕⨁':
                    line += ' M0 -.98 L0 .98'
                bars = stroke(line, weight/r)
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

    def export(self, stage):
        f = self.font
        for n in range(1, stage+1):
            getattr(self, f'step{n:02}')()
        self.extended.update(g for group in self.vert.values() for g, _ in group)
        f.getReverseGlyphMap(rebuild=True)
        buildMathTable(f, constants=self.constants, italicsCorrections=self.italic,
                       topAccentAttachments=self.accent, extendedShapes=self.extended,
                       mathKerns=self.kerns, minConnectorOverlap=40, vertGlyphVariants=self.vert,
                       horizGlyphVariants=self.horiz)
        version = VERSION if stage == 19 else f'1.{stage:03}'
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
        f.save(TARGET)


def compile_typst(source, output, stage):
    path, face = (TARGET.parent, FAMILY) if stage else (Path('.'), 'KCC-Sonkeechung Fill2 Math')
    subprocess.run(['typst', 'compile', '--ignore-system-fonts', '--font-path', str(path),
                    '--input', 'face='+face, '--ppi', '144', source, str(output)], check=True)


def validate():
    source, result = TTFont(SOURCE), TTFont(TARGET, checkChecksums=2)
    assert result['name'].getBestFamilyName() == FAMILY
    assert result['name'].getDebugName(6) == TARGET.stem
    assert result['name'].getDebugName(5) == 'Version ' + VERSION
    before, after = source.getBestCmap(), result.getBestCmap()
    assert before.keys() <= after.keys()
    for cp in range(0xac00, 0xd7a4):
        g = before[cp]
        assert g == after[cp] and source['glyf'][g] == result['glyf'][g], hex(cp)
        assert source['hmtx'][g] == result['hmtx'][g], hex(cp)
    assert all(ord(ch) in after for ch in '∗ℏ†⊗⊕⨂⨁𝕀𝟙ℋϕ𝜙')
    m = result['MATH'].table
    assert all(ord(ch) in after for ch in '₀₁₂₃₄₅₆₇₈₉₊₋⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻•∙⦵∘∆')
    assert all(ord(ch) in after for ch in '⊤⊢⊨↦≔≃𝔼ℙ𝒪ℒℱ☉')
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
            assert base == sizes[0][0]
            last = 0
            for glyph, advance in sizes:
                assert advance > last and result['glyf'][glyph].numberOfContours, glyph
                last = advance
        print(f'{axis}: {len(groups)} bases, {sum(map(len, groups.values()))} sizes')
    print(f'{len(after)-len(before)} new characters; 11,172 Hangul syllables unchanged')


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
    last = len([k for k in vars(Design) if k.startswith('step')])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('round', nargs='?', type=int, choices=range(last+1), default=last)
    parser.add_argument('--all', action='store_true')
    args = parser.parse_args()
    Path('rounds').mkdir(exist_ok=True)
    TARGET.parent.mkdir(exist_ok=True)
    for stage in range(args.round+1) if args.all else [args.round]:
        if stage:
            Design().export(stage)
        doc = 'proof.typ'
        if stage >= 15:
            doc = 'chemistry-proof.typ' if stage >= 19 else 'quantum-proof.typ'
        compile_typst(doc, f'rounds/{stage:02}.png', stage)
    if args.round == last:
        validate()
        for doc in ('example', 'proof', 'marks', 'quantum', 'quantum-proof',
                    'chemistry', 'chemistry-proof', 'science', 'science-proof'):
            compile_typst(f'{doc}.typ', f'dist/{doc}.pdf', last)
        compile_typst('example.typ', 'dist/example-{p}.png', last)
        if not args.all:
            compile_typst('proof.typ', 'rounds/00.png', 0)
        compile_typst('proof.typ', 'dist/proof.png', last)
        compare()


if __name__ == '__main__':
    main()
