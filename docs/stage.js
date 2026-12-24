// One long sheet, written stroke by stroke as the reader scrolls, and filmed
// by a camera that flies past it. Plain canvas: every point is projected here,
// nothing is shaded or shadowed, and depth shows as focus. The strokes come from site/strokes.py,
// the running times from olympedia.org/results/58231.
const film = document.querySelector('#film');
const root = document.documentElement;
const still = matchMedia('(prefers-reduced-motion: reduce)');
const dark = matchMedia('(prefers-color-scheme: dark)');

const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const mix = (a, b, t) => a + (b - a) * t;
const ease = t => t * t * (3 - 2 * t);
const soft = t => t * t * t * (t * (6 * t - 15) + 10);
const part = (t, a, b) => clamp((t - a) / (b - a));
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const times = (a, k) => [a[0] * k, a[1] * k, a[2] * k];
const X = [1, 0, 0], Y = [0, 1, 0], Z = [0, 0, 1];

const INKS = {
  light: { ink: '#111111', red: '#ff3600', mid: '#5c5c5c', soft: '#474747', grid: '#6b6b6b' },
  dark: { ink: '#e8e8e8', red: '#ff4416', mid: '#a0a0a0', soft: '#b4b4b4', grid: '#a0a0a0' },
};
// White by day, near black by night. The red is the only colour on the page.
const FIELDS = {
  light: { cover: '#ffffff', course: '#ffffff', lead: '#ffffff', integral: '#ffffff', note: '#ffffff', bracket: '#ffffff', oak: '#ffffff', paper: '#ffffff' },
  dark: { cover: '#0e0e0e', course: '#161616', lead: '#1b1b1b', integral: '#131313', note: '#0e0e0e', bracket: '#0a0a0a', oak: '#181818', paper: '#0e0e0e' },
};

// Kilometres and seconds of the winner. Zero is the line itself.
const KM = 42.195, FINISH = 8959.2;
const SPLITS = [[8, 1656], [10, 2050], [15, 3115], [18, 3739], [21.0975, 4339], [25, 5089], [28, 5729], [31, 6380], [35, 7271], [37, 7713], [40, 8380]];
const RUN = [[0, 0], ...SPLITS, [KM, FINISH]];
const secondsAt = km => {
  const i = Math.max(1, RUN.findIndex(p => p[0] >= km));
  const [a, b] = [RUN[i - 1], RUN[i]];
  return mix(a[1], b[1], (km - a[0]) / (b[0] - a[0]));
};
const leadAt = km => km / KM * FINISH - secondsAt(km);

const LENGTH = 1300, UNIT = LENGTH / KM;
const at = km => km * UNIT;
const LEAD = 1.05, START = 82;

class Drawing {
  // A plane in space (origin, right, up) and strokes on it: x, y, pen radius.
  constructor({ o = [0, 0, 0], r = X, u = Y, tint = 'ink', gap = .9, fade = 0, grow = false, min = .36 }) {
    Object.assign(this, { o, r, u, tint, gap, fade, grow, min, strokes: [], from: 1, to: 0, light: 1, box: null });
  }
  stroke(points, start) {
    const n = points.length / 3, l = new Float32Array(n), p = Float32Array.from(points);
    for (let i = 1; i < n; i++) l[i] = l[i - 1] + Math.hypot(p[3 * i] - p[3 * i - 3], p[3 * i + 1] - p[3 * i - 2]);
    this.strokes.push({ p, l, n, len: l[n - 1], start });
    return this;
  }
  close() {
    // Spread the strokes over one span, with a short lift between them.
    let end = 0, box = [1e9, 1e9, -1e9, -1e9];
    for (const s of this.strokes) {
      if (!this.grow) { s.start = end; end += s.len + this.gap; }
      else end = Math.max(end, s.start + s.len);
      for (let i = 0; i < s.n; i++) {
        const x = s.p[3 * i], y = s.p[3 * i + 1];
        box = [Math.min(box[0], x), Math.min(box[1], y), Math.max(box[2], x), Math.max(box[3], y)];
      }
    }
    this.span = end;
    this.edges = box;
    return this.move({});
  }
  move(to) {
    // Put the plane somewhere else, and remember its corners for culling.
    Object.assign(this, to);
    this.box = [[0, 1], [2, 1], [2, 3], [0, 3]].map(([i, j]) => this.place(this.edges[i], this.edges[j]));
    return this;
  }
  place(x, y) { return add(this.o, add(times(this.r, x), times(this.u, y))); }
}

// Squared paper: a plane like a Drawing, ruled in squares, from its corner
// (x, y) to the opposite one. It thins out between two distances from the lens.
class Grid {
  constructor({ o, r = X, u = Y, cell, line, area, veil }) {
    Object.assign(this, { o, r, u, cell, line, area, veil, to: 0, light: 0 });
  }
}

function build(source) {
  const all = [];
  const make = options => { const d = new Drawing(options); all.push(d); return d; };
  // Font units become world units. k is the size of one em.
  const write = (name, k, dx, dy, options, into) => {
    const d = into ?? make(options);
    for (const [i, packed] of source[name].s.entries()) {
      let x = 0, y = 0, r = 0;
      const points = [];
      for (let j = 0; j < packed.length; j += 3) {
        x += packed[j]; y += packed[j + 1]; r += packed[j + 2];
        points.push(dx + x * k / 1000, dy + y * k / 1000, r * k / 1000);
      }
      d.stroke(points, source[name].t?.[i] * k / 1000);
    }
    return into ? d : d.close();
  };
  const width = (name, k) => source[name].w * k / 1000;
  // A drawn line is never quite straight.
  const line = (d, from, to, r, step = 3) => {
    const n = Math.max(1, Math.round(Math.hypot(to[0] - from[0], to[1] - from[1]) / step)), points = [];
    for (let i = 0; i <= n; i++) {
      const t = i / n, x = mix(from[0], to[0], t), y = mix(from[1], to[1], t), s = x * .31 + y * .17;
      points.push(x + Math.sin(s * 1.7) * r * .5, y + (Math.sin(s) + Math.sin(s * 2.3) * .5) * r * .55, r * (1 + Math.sin(s * 3.1) * .1));
    }
    return d.stroke(points);
  };

  const W = {};
  // The title lies on the ground before the start, for a camera above it: one
  // setting for wide screens, and one in four lines for portrait ones.
  const flat = (x, z) => ({ r: X, u: times(Z, -1), o: [x, 0, z] });
  const setting = rows => rows.flatMap(({ k, z, words }) => {
    // Every line is centred. The space after the first two words is drawn here.
    const gap = name => name === 'every' ? .3 * k : 0;
    let x = -words.reduce((sum, w, i) => sum + width(w, k) + (words[i + 1] ? gap(w) : 0), 0) / 2;
    return words.map(name => {
      const d = write(name, k, 0, 0, { ...flat(x, z), gap: k * .16, tint: name === 'circle' ? 'red' : 'ink' });
      x += width(name, k) + gap(name);
      return d;
    });
  });
  W.wide = setting([{ k: 4.7, z: 98.6, words: ['every', 'circle', 'sum'] }, { k: 2.62, z: 108.4, words: ['series'] }]);
  W.tall = setting([{ k: 4.7, z: 91.6, words: ['every'] }, { k: 4.7, z: 97.6, words: ['circle', 'sum'] }, { k: 2.3, z: 105.6, words: ['seriesA'] }, { k: 2.1, z: 111.8, words: ['seriesB'] }]);

  // The course: one stroke from under the title to the finish, in lengths of
  // fifty units so that only the near ones are projected.
  W.course = [];
  for (let from = -START; from < LENGTH; from += 50) {
    const d = make({ r: times(Z, -1), u: X, tint: 'red', gap: 0, fade: 3, min: 1.2 }), end = Math.min(LENGTH, from + 50), points = [];
    for (let x = from; x <= end + .01; x += 2.5) points.push(x, Math.sin(x * .061) * .34 + Math.sin(x * .17 + 1) * .13, .17 + Math.sin(x * .4) * .018);
    d.stroke(points).close();
    d.reach = [from, end];
    W.course.push(d);
  }
  W.start = line(make({ r: X, u: times(Z, -1), fade: 1, min: .9 }), [-7, 0], [7, 0], .2).close();
  W.finish = line(make({ r: X, u: times(Z, -1), o: [0, 0, -LENGTH], tint: 'red', fade: 1, min: .9 }), [-7, 0], [7, 0], .2).close();

  // Woods up to 13 km, then the straight motorway, and woods again from 30 km.
  W.trees = [];
  let seed = 7;
  const chance = (a, b) => { seed = (seed * 16807) % 2147483647; return mix(a, b, seed / 2147483647); };
  const kinds = Object.keys(source).filter(k => k.startsWith('tree'));
  for (const [from, to] of [[.35, 13], [30, 41.6]]) for (const hand of [-1, 1]) {
    for (let x = at(from) + chance(0, 12); x < at(to); x += chance(9, 19)) {
      if (SPLITS.some(([km], i) => (i % 2 ? -1 : 1) === hand && Math.abs(at(km) + 22 - x) < 42)) continue;
      const tall = chance(9, 15), d = make({ o: [hand * chance(7.5, 30), 0, -x], r: times(X, chance(0, 1) < .5 ? -1 : 1), tint: 'soft', fade: 1, grow: true });
      d.reach = x;
      W.trees.push(write(kinds[Math.floor(chance(0, kinds.length - .001))], tall, 0, 0, null, d).close());
    }
  }
  W.marks = SPLITS.map(([km], i) => {
    const hand = i % 2 ? -1 : 1, o = [hand * 3.2, 0, -at(km)];
    const words = [['km' + i, 4.9, 'ink'], ['at' + i, 2.8, 'mid']].map(([name, y, tint]) => {
      const w = width(name, 1.9), x = hand > 0 ? 0 : -w, d = write(name, 1.9, x, y, { o, tint, fade: 1 });
      d.middle = x + w / 2;
      return d;
    });
    const bar = line(make({ o: [0, 0, o[2]], fade: 1 }), [-1.2, 0], [1.2, 0], .12, 1).close();
    const post = line(make({ o, fade: 1 }), [0, 0], [0, 2.5], .09, .8).close();
    return { km, o, parts: [bar, post, ...words] };
  });

  // Seconds gained on an even pace, as a curve over the same course.
  const side = { r: times(Z, -1), u: Y };
  W.curve = make({ ...side, tint: 'mid', gap: 0, min: 1.1 });
  const points = [];
  for (let km = 0; km <= KM + .01; km += .35) {
    const k = Math.min(km, KM);
    points.push(at(k), leadAt(k) * LEAD, 1.5);
  }
  W.curve.stroke(points).close();
  W.drops = SPLITS.map(([km]) => {
    const d = make({ ...side, tint: 'mid' });
    line(d, [at(km), 0], [at(km), leadAt(km) * LEAD], .7, 9).close();
    d.km = km;
    return d;
  });

  W.gain = write('gain', 92, 0, 0, { ...side, gap: 30 });

  // From the side, the whole course is an integral.
  W.integral = write('integral', 74, -width('integral', 74) / 2, 122, { ...side, o: [0, 0, -LENGTH / 2], gap: 26 });
  W.total = write('total', 46, -width('total', 46) / 2, 44, { ...side, o: [0, 0, -LENGTH / 2], tint: 'red', gap: 16 });

  // A sheet of exercise paper on the far side of the finish.
  const lean = .3, side2 = [-Math.sin(lean), 0, -Math.cos(lean)], tilt = [.12 * Math.cos(lean), .993, -.12 * Math.sin(lean)];
  W.sheet = { o: [-150, 6, -1480], r: side2, u: tilt };
  const paper = { ...W.sheet };
  W.lineA = write('sheet1', 6.6, -56, 68.4, { ...paper, gap: 2.4 });
  W.lineB = write('sheet2', 6.6, -56, 57.4, { ...paper, gap: 2.4 });
  W.roots = write('roots', 7.6, -36, 28, { ...paper, gap: 2.8 });
  W.ring = make({ ...paper, tint: 'red' });
  const oval = [], k = 7.6 / 1000, box = [5230, 1180, 8560, 2400].map((v, i) => v * k + (i % 2 ? 28 : -36));
  const [cx, cy, rx, ry] = [(box[0] + box[2]) / 2, (box[1] + box[3]) / 2, (box[2] - box[0]) * .6, (box[3] - box[1]) * .78];
  for (let i = 0; i <= 46; i++) {
    const a = 2.2 - i / 46 * 6.75, wobble = 1 + i / 46 * .07;
    oval.push(cx + Math.cos(a) * rx * wobble, cy + Math.sin(a) * ry * wobble, .17);
  }
  W.ring.stroke(oval).close();
  W.word = write('note', 6.2, cx + rx * .1, cy + ry * 1.32, { ...paper, tint: 'red', gap: 2.2 });

  // All sixteen sizes of one bracket, from the same pen, as a corridor that
  // grows until it can hold the column at its far end.
  const D = W.tunnel = { at: [0, 210, -1640], step: 30, em: 20 };
  W.brackets = [];
  for (let i = 0; i < 16; i++) {
    const o = add(D.at, [0, 0, -i * D.step]), gap = 9 + i * 1.15;
    W.brackets.push([X, times(X, -1)].map(r => write('b' + i, D.em, -gap - .56 * D.em, 0, { o, r, tint: 'red', fade: 2 })));
  }
  const V = 25;
  W.vector = write('vector', V, -source.vector.w * V / 2000 + .8, -source.vector.h * V / 2000, { o: add(D.at, [0, 0, -15 * D.step]), gap: 7 });

  // The sapling that was brought home. It grows from the pot upward.
  W.oak = write('oak', 38, -source.oak.w * .019, 0, { o: [0, 10, -2400], tint: 'soft', grow: true, min: .7 });
  W.all = all;

  // The paper everything is written on. One kilometre is one square on the
  // graph behind the pace curve.
  const ground = { r: X, u: times(Z, -1) }, back = D.at[2] - 15 * D.step - 46, low = D.at[1] - 64;
  W.grids = {
    road: new Grid({ ...ground, o: [0, 0, 0], cell: 3, line: .05, veil: [210, 60] }),
    floor: new Grid({ ...ground, o: [-60, 0, 0], cell: UNIT, line: .8, area: [0, -26 * UNIT, 62 * UNIT, 68 * UNIT] }),
    wall: new Grid({ ...side, o: [-60, 0, 0], cell: UNIT, line: .8, area: [-26 * UNIT, 0, 68 * UNIT, 40 * UNIT] }),
    sheet: new Grid({ ...paper, cell: 5.5, line: .1, area: [-165, -110, 165, 143] }),
    hall: new Grid({ ...ground, o: [0, low, back], cell: 16, line: .22, area: [-480, -36 * 16, 480, 0], veil: [760, 260] }),
    far: new Grid({ r: X, u: Y, o: [0, low, back], cell: 16, line: .22, area: [-480, 0, 480, 320] }),
    soil: new Grid({ ...ground, o: [0, 10, -2400], cell: 6, line: .085, area: [-240, -180, 240, 240], veil: [330, 110] }),
  };
  // Portrait screens get their own title, and labels where they fit.
  W.lay = tall => {
    W.title = tall ? W.tall : W.wide;
    for (const { o, parts: [, , ...words] } of W.marks) {
      for (const d of words) d.move({ o: tall ? [-d.middle, 1.5, o[2]] : o });
    }
    const top = leadAt(25) * LEAD, z = -at(25);
    W.gain.move(tall ? { r: [0, -1, 0], u: times(Z, -1), o: [0, top + 246, z + 10] } : { ...side, o: [0, top + 34, z + 70] });
  };
  return W;
}

build.one = item => {
  const d = new Drawing({ gap: .16 });
  for (const packed of item.s) {
    let x = 0, y = 0, r = 0;
    const points = [];
    for (let j = 0; j < packed.length; j += 3) { x += packed[j]; y += packed[j + 1]; r += packed[j + 2]; points.push(x / 1000, y / 1000, r / 1000); }
    d.stroke(points);
  }
  return d.close();
};

// ——— Camera: where it stands, what it looks at, how wide, and its roll.
// Each shot also has a portrait reading, because a phone sees half as much.
// It focuses on what it looks at, or on a point part of the way there.
const look = (pos, aim, fov, roll = 0, near = 1) => ({ pos, aim, fov, roll, near });
// One curve through all the shots of a scene, so the camera flows past them
// and only rests where scenes meet. It never swings beyond a shot.
function path(keys, t) {
  const at = k => [...k[1].pos, ...k[1].aim, k[1].fov, k[1].roll, k[1].near], n = keys.length;
  const i = clamp(keys.findLastIndex(k => k[0] <= t), 0, n - 2), v = keys.map(at);
  const rise = (j, c) => (v[j + 1][c] - v[j][c]) / (keys[j + 1][0] - keys[j][0]);
  const slope = (j, c) => {
    if (!j || j === n - 1) return 0;
    const a = rise(j - 1, c), b = rise(j, c);
    return a * b <= 0 ? 0 : 2 * a * b / (a + b);
  };
  const h = keys[i + 1][0] - keys[i][0], k = part(t, keys[i][0], keys[i + 1][0]), l = 1 - k;
  const p = v[i].map((_, c) => l * l * (1 + 2 * k) * v[i][c] + k * l * l * h * slope(i, c) + k * k * (3 - 2 * k) * v[i + 1][c] - k * k * l * h * slope(i + 1, c));
  return look(p.slice(0, 3), p.slice(3, 6), ...p.slice(6));
}
const between = (a, b, t) => path([[0, a], [1, b]], t);

const NEAR = .7;
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];

// Out of focus means drawn smaller and enlarged again. Every layer has half the
// size of the one before it, which doubles the blur, and a drawing between two
// layers is shared by both.
// FIRST is the blur of the second layer in pixels.
// Every layer but the first is EDGE pixels larger on each side, so that nothing
// fades towards the edge of the screen.
const LAYERS = 5, EDGE = 2, FIRST = 1.9, SHARP = .13, SPREAD = .0088, WIDEST = .0115;
const share = (k, level) => {
  if (level <= k - 1) return 0;
  if (level < k) return 1 - (k - level) ** 4;
  return k === LAYERS - 1 ? 1 : clamp(k + 1 - level);
};

class Lens {
  constructor(canvas, layers = 1) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.haze = 1;
    this.layers = [this.ctx];
    // Chrome draws coarse edges on the GPU, which would show as beads once
    // enlarged, so its two smallest layers stay off it. More than that and
    // copying between the two kinds of canvas costs frames; WebKit, whose edges
    // are smooth, needs none.
    const plain = 'GestureEvent' in window, make = k => document.createElement('canvas').getContext('2d', { willReadFrequently: k > 3 && !plain });
    while (this.layers.length < layers) this.layers.push(make(this.layers.length));
    this.spares = this.layers.map((_, k) => k && make(k));
    this.used = 0;
    this.jobs = [];
  }
  measure() {
    const { width, height } = this.canvas.getBoundingClientRect(), scale = Math.min(devicePixelRatio || 1, 2);
    const w = Math.round(width * scale), h = Math.round(height * scale);
    for (const [k, { canvas }] of this.layers.entries()) {
      const a = Math.ceil(w / 2 ** k) + (k && 2 * EDGE), b = Math.ceil(h / 2 ** k) + (k && 2 * EDGE);
      if (canvas.width !== a || canvas.height !== b) { canvas.width = a; canvas.height = b; }
    }
    this.w = w; this.h = h; this.scale = scale;
  }
  aim({ pos, aim: to, fov, roll, near }) {
    let z = [to[0] - pos[0], to[1] - pos[1], to[2] - pos[2]];
    const far = Math.hypot(...z);
    z = times(z, 1 / far);
    let x = [-z[2], 0, z[0]];
    const n = Math.hypot(...x);
    x = n > 1e-4 ? times(x, 1 / n) : X;
    const y = [x[1] * z[2] - x[2] * z[1], x[2] * z[0] - x[0] * z[2], x[0] * z[1] - x[1] * z[0]];
    const c = Math.cos(roll), s = Math.sin(roll);
    this.x = add(times(x, c), times(y, s));
    this.y = add(times(y, c), times(x, -s));
    this.z = z;
    this.pos = pos;
    this.f = this.h / 2 / Math.tan(fov * Math.PI / 360);
    this.focus = far * near;
    // Distances, as 1/z, at which the blur passes a step between two layers.
    this.steps = [];
    if (this.layers.length > 1) for (let level = 0; level < LAYERS; level += level < 1 ? .25 : .5) {
      const off = SHARP + (level < 1 ? level : 2 ** (level - 1)) * FIRST / (SPREAD * this.size);
      this.steps.push((1 - off) / this.focus, (1 + off) / this.focus);
    }
  }
  get size() { return Math.min(this.h, this.w * 1.2); }
  // How blurred something is at a distance, given as 1/z: by its distance from
  // the focus, relative to the distance of the focus itself.
  level(near) {
    if (this.layers.length < 2) return 0;
    const blur = Math.min(WIDEST, SPREAD * Math.max(0, Math.abs(near * this.focus - 1) - SHARP)) * this.size / FIRST;
    return Math.min(LAYERS - 1, blur < 1 ? blur : 1 + Math.log2(blur));
  }
  // Fill what lies on one plane, into every layer it needs. Over a plane 1/z changes evenly across
  // the screen, so a straight gradient gives every point its own focus.
  lay(fill, O, R, U, [low, high], ink, light, veil, width) {
    const N = [R[1] * U[2] - R[2] * U[1], R[2] * U[0] - R[0] * U[2], R[0] * U[1] - R[1] * U[0]], D = dot(N, O);
    const a = N[0] / D / this.f, b = -N[1] / D / this.f, slope = a * a + b * b, middle = N[2] / D;
    const reach = Math.abs(a) * this.w / 2 + Math.abs(b) * this.h / 2;
    const from = Math.max(low, middle - reach), to = Math.min(high, middle + reach);
    const seen = near => light * (veil ? clamp((near - 1 / veil[0]) / (1 / veil[1] - 1 / veil[0])) : 1);
    let stops = null;
    if (Math.abs(D) > 1e-6 && slope > 0 && to > from && (veil || Math.abs(this.level(from) - this.level(to)) > .12 || (from * this.focus < 1) !== (to * this.focus < 1) && this.level(from) + this.level(to) > .12)) {
      stops = [from, to, ...this.steps];
      if (veil) for (const k of [0, .5, 1]) stops.push(mix(1 / veil[0], 1 / veil[1], k));
      if (width) for (let k = 0; k < LAYERS; k++) stops.push(2 ** k / width);
      stops = stops.filter(v => v >= from && v <= to).sort((p, q) => p - q);
    }
    const flat = stops ? 0 : to > from ? (from + to) / 2 : (low + high) / 2, tones = (stops ?? [flat]).map(v => [this.level(v), seen(v)]);
    for (let k = 0; k < this.layers.length; k++) {
      const alphas = tones.map(([level, l], i) => share(k, level) * l * (width ? Math.min(1, width * (stops?.[i] ?? flat) / 2 ** k) : 1));
      if (Math.max(...alphas) < .008) continue;
      // The distances this layer shows at all.
      const lit = alphas.map((a, i) => a > .004 ? i : -1).filter(i => i >= 0);
      const near = stops ? [stops[Math.max(0, lit[0] - 1)], stops[Math.min(stops.length - 1, lit.at(-1) + 1)]] : [0, 1e9];
      let style = `rgb(${ink} / ${alphas[0].toFixed(3)})`;
      if (stops) {
        const at = v => [this.w / 2 + a / slope * (v - middle), this.h / 2 + b / slope * (v - middle)];
        style = this.ctx.createLinearGradient(...at(from), ...at(to));
        for (const [i, v] of stops.entries()) style.addColorStop(clamp((v - from) / (to - from)), `rgb(${ink} / ${alphas[i].toFixed(3)})`);
      }
      if (!k) { this.jobs.push([fill, style, near]); continue; }
      const ctx = this.layers[k];
      for (; this.used < k; this.used++) {
        const { canvas } = this.layers[this.used + 1];
        this.layers[this.used + 1].setTransform(1, 0, 0, 1, 0, 0);
        this.layers[this.used + 1].clearRect(0, 0, canvas.width, canvas.height);
      }
      ctx.setTransform(2 ** -k, 0, 0, 2 ** -k, EDGE, EDGE);
      ctx.fillStyle = style;
      fill(ctx, k, 1, near);
    }
  }
  // Average a layer over its neighbouring pixels, so enlarging it stays round.
  even(k) {
    const spare = this.spares[k], { canvas } = this.layers[k], { width, height } = canvas;
    if (spare.canvas.width !== width || spare.canvas.height !== height) { spare.canvas.width = width; spare.canvas.height = height; }
    spare.globalCompositeOperation = 'source-over';
    spare.globalAlpha = 1;
    spare.clearRect(0, 0, width, height);
    spare.globalCompositeOperation = 'lighter';
    spare.globalAlpha = .25;
    for (const x of [-.5, .5]) for (const y of [-.5, .5]) spare.drawImage(canvas, x, y);
    return spare.canvas;
  }
  // Put the layers together, the most blurred one at the bottom. Faint things
  // are drawn at full strength and thinned here, or eight bits would not do.
  finish(light = 1) {
    this.ctx.globalAlpha = 1;
    for (let k = this.used; k > 0; k--) {
      const under = this.even(k), ctx = this.layers[k - 1], { width, height } = ctx.canvas, skip = k > 1 ? EDGE / 2 : EDGE;
      ctx.setTransform(1, 0, 0, 1, 0, 0);
      ctx.globalCompositeOperation = k > 1 ? 'destination-over' : 'source-over';
      if (k === 1) ctx.globalAlpha = light;
      ctx.drawImage(under, skip, skip, width / 2, height / 2, 0, 0, width, height);
      ctx.globalCompositeOperation = 'source-over';
    }
    for (const [fill, style, near] of this.jobs) { this.ctx.fillStyle = style; this.ctx.globalAlpha = light; fill(this.ctx, 0, light, near); }
    this.ctx.globalAlpha = 1;
    this.jobs = [];
    this.used = 0;
  }
  plane({ o, r, u }) { return [this.see(o), ...[r, u].map(v => [dot(v, this.x), dot(v, this.y), dot(v, this.z)])]; }
  // The drawing thins out into the paper where words stand over it. A zone
  // near an edge of the screen runs out to that edge.
  quiet([x, y, w, h], field, light, soft = 72) {
    const { ctx, scale: k } = this, m = Math.round(soft * k), edge = 140 * k;
    const tone = a => field.replace(')', ` / ${a * light})`);
    const pad = 14 * k, x0 = x * k - pad, y0 = y * k - pad, x1 = (x + w) * k + pad, y1 = (y + h) * k + pad;
    const open = [x0 > edge, y0 > edge, this.w - x1 > edge, this.h - y1 > edge];
    const l = open[0] ? Math.round(x0) : 0, t = open[1] ? Math.round(y0) : 0, r = open[2] ? Math.round(x1) : this.w, b = open[3] ? Math.round(y1) : this.h;
    const fill = (g, ...box) => {
      for (let i = 0; i <= 8; i++) g.addColorStop(i / 8, tone(1 - ease(i / 8)));
      ctx.fillStyle = g;
      ctx.fillRect(...box);
    };
    ctx.globalAlpha = 1;
    ctx.fillStyle = tone(1);
    ctx.fillRect(l, t, r - l, b - t);
    if (open[0]) fill(ctx.createLinearGradient(l, 0, l - m, 0), l - m, t, m, b - t);
    if (open[2]) fill(ctx.createLinearGradient(r, 0, r + m, 0), r, t, m, b - t);
    if (open[1]) fill(ctx.createLinearGradient(0, t, 0, t - m), l, t - m, r - l, m);
    if (open[3]) fill(ctx.createLinearGradient(0, b, 0, b + m), l, b, r - l, m);
    for (const i of [0, 2]) for (const j of [1, 3]) if (open[i] && open[j]) {
      const cx = i ? r : l, cy = j > 1 ? b : t;
      fill(ctx.createRadialGradient(cx, cy, 0, cx, cy, m), i ? cx : cx - m, j > 1 ? cy : cy - m, m, m);
    }
  }
  see(p) {
    const q = [p[0] - this.pos[0], p[1] - this.pos[1], p[2] - this.pos[2]];
    return [dot(q, this.x), dot(q, this.y), dot(q, this.z)];
  }
  clear(field) {
    this.ctx.globalAlpha = 1;
    if (field) { this.ctx.fillStyle = field; this.ctx.fillRect(0, 0, this.w, this.h); } else this.ctx.clearRect(0, 0, this.w, this.h);
  }
  // The lines of squared paper. One thinner than a pixel would break up, so it
  // gets a whole pixel of its layer and is as much paler.
  rule(g, inks) {
    if (g.light <= .01 || g.to <= 0) return;
    const [O, R, U] = this.plane(g), width = g.line * this.f, lines = [];
    const at = (x, y) => [O[0] + R[0] * x + U[0] * y, O[1] + R[1] * x + U[1] * y, O[2] + R[2] * x + U[2] * y];
    const [x0, y0, right, y1] = g.area, x1 = mix(x0, right, g.to);
    let low = 1e9, high = 0;
    const line = (a, b, across) => {
      if (a[2] < NEAR && b[2] < NEAR) return;
      const cross = (v, w) => { const m = (NEAR - v[2]) / (w[2] - v[2]); return [mix(v[0], w[0], m), mix(v[1], w[1], m), NEAR]; };
      if (a[2] < NEAR) a = cross(a, b); else if (b[2] < NEAR) b = cross(b, a);
      const [x, y, u, v] = [a, b].flatMap(q => [this.w / 2 + q[0] / q[2] * this.f, this.h / 2 - q[1] / q[2] * this.f]);
      const size = Math.hypot(u - x, v - y);
      if (size < .5 || Math.max(x, u) < 0 || Math.min(x, u) > this.w || Math.max(y, v) < 0 || Math.min(y, v) > this.h) return;
      low = Math.min(low, 1 / a[2], 1 / b[2]); high = Math.max(high, 1 / a[2], 1 / b[2]);
      // Seen at a slant, a line is thinner by the same share all along.
      const n = [(v - y) / size, (x - u) / size];
      const share = Math.abs((across[0] - a[0] / a[2] * across[2]) * n[0] - (across[1] - a[1] / a[2] * across[2]) * n[1]);
      lines.push([x, y, 1 / a[2], u, v, 1 / b[2], ...n, Math.min(1, share)]);
    };
    for (let x = Math.ceil(x0 / g.cell - 1e-6) * g.cell; x <= x1 + 1e-6; x += g.cell) line(at(x, y0), at(x, y1), R);
    for (let y = Math.ceil(y0 / g.cell - 1e-6) * g.cell; y <= y1 + 1e-6; y += g.cell) line(at(x0, y), at(x1, y), U);
    if (!lines.length) return;
    this.lay((ctx, k, light, near) => {
      for (const [x, y, p, u, v, q, nx, ny, share] of lines) {
        if (Math.max(p, q) < near[0] || Math.min(p, q) > near[1] || share * Math.min(1, width * Math.max(p, q) / 2 ** k) < .012) continue;
        const a = Math.max(width * p, 2 ** k) / 2, b = Math.max(width * q, 2 ** k) / 2;
        ctx.globalAlpha = share * light;
        ctx.beginPath();
        ctx.moveTo(x + nx * a, y + ny * a); ctx.lineTo(u + nx * b, v + ny * b);
        ctx.lineTo(u - nx * b, v - ny * b); ctx.lineTo(x - nx * a, y - ny * a);
        ctx.fill();
      }
      ctx.globalAlpha = 1;
    }, O, R, U, [low, high], inks.grid, g.light, g.veil, width);
  }
  draw(d, inks) {
    if (d.to <= 0 || d.from >= 1 || d.light <= .01) return;
    // Skip what is entirely behind the camera or outside the frame.
    let front = 0, l = 1e9, r = -1e9, t = 1e9, b = -1e9, mean = 0, low = 1e9, high = 0;
    for (const p of d.box) {
      const [x, y, z] = this.see(p);
      mean += z / 4;
      if (z < NEAR) high = 1 / NEAR; else { low = Math.min(low, 1 / z); high = Math.max(high, 1 / z); }
      if (z < NEAR) continue;
      front++;
      l = Math.min(l, x / z); r = Math.max(r, x / z); t = Math.min(t, y / z); b = Math.max(b, y / z);
    }
    const a = this.w / 2 / this.f + .1, v = this.h / 2 / this.f + .1;
    if (!front || front === 4 && (r < -a || l > a || b < -v || t > v)) return;
    // Far lines thin out into the paper instead of piling up at the horizon.
    let light = d.light;
    if (d.fade === 1) light *= mix(1, clamp(1.2 - mean / 300) * clamp((mean + 34) / 30), this.haze);
    if (d.fade === 3) light *= mix(1, clamp(1.2 - mean / 300), this.haze); // the course runs on under the camera
    if (d.fade === 2) light *= clamp(1.3 - mean / 560) * clamp((mean - 4) / 34);
    if (light <= .02) return;
    const [O, R, U] = this.plane(d), from = d.from * d.span, to = d.to * d.span, thin = d.min * this.scale;
    const path = this.path = new Path2D();
    for (const s of d.strokes) {
      const a = from - s.start, e = to - s.start;
      if (e <= 0 || a >= s.len) continue;
      let run = [], p = null;
      const project = q => run.push(this.w / 2 + q[0] / q[2] * this.f, this.h / 2 - q[1] / q[2] * this.f, Math.max(thin, q[3] * this.f / q[2]));
      const cross = (q, k) => { const m = (NEAR - q[2]) / (k[2] - q[2]); return [mix(q[0], k[0], m), mix(q[1], k[1], m), NEAR, mix(q[3], k[3], m)]; };
      for (let i = 0; i < s.n; i++) {
        let x = s.p[3 * i], y = s.p[3 * i + 1], w = s.p[3 * i + 2], stop = false;
        if (s.l[i] < a) {
          if (!(s.l[i + 1] > a)) continue;
          const k = (a - s.l[i]) / (s.l[i + 1] - s.l[i]);
          x = mix(x, s.p[3 * i + 3], k); y = mix(y, s.p[3 * i + 4], k);
        } else if (s.l[i] > e) {
          const k = (e - s.l[i - 1]) / (s.l[i] - s.l[i - 1]);
          x = mix(s.p[3 * i - 3], x, k); y = mix(s.p[3 * i - 2], y, k); w = mix(s.p[3 * i - 1], w, k); stop = true;
        }
        const q = [O[0] + R[0] * x + U[0] * y, O[1] + R[1] * x + U[1] * y, O[2] + R[2] * x + U[2] * y, w];
        if (q[2] >= NEAR) {
          if (p && p[2] < NEAR) project(cross(p, q));
          project(q);
        } else if (p && p[2] >= NEAR) {
          project(cross(p, q));
          this.ribbon(run);
          run = [];
        }
        p = q;
        if (stop) break;
      }
      this.ribbon(run);
    }
    this.lay(ctx => ctx.fill(path), O, R, U, [low, high], inks[d.tint], Math.min(1, light));
  }
  // One closed outline per stroke, wide where the pen was wide or near. All
  // outlines turn the same way, so crossings stay solid and never darken.
  ribbon(run) {
    const pts = [];
    for (let i = 0; i < run.length; i += 3) {
      const last = pts.at(-1);
      if (last && Math.hypot(run[i] - last[0], run[i + 1] - last[1]) < .45 && i < run.length - 3) continue;
      pts.push([run[i], run[i + 1], run[i + 2]]);
    }
    if (!pts.length) return;
    const ctx = this.path, disc = ([x, y, h]) => { ctx.moveTo(x + h, y); ctx.arc(x, y, h, 0, 2 * Math.PI); };
    disc(pts[0]);
    if (pts.length < 2) return;
    disc(pts.at(-1));
    // Gentle bends become curves; real corners keep their point and get a disc.
    const left = [], right = [], side = (x, y, dx, dy, sharp) => {
      left.push([x + dx, y + dy, sharp]);
      right.push([x - dx, y - dy, sharp]);
    };
    let nx = 0, ny = 0;
    for (let i = 0; i < pts.length; i++) {
      const [x, y, h] = pts[i];
      let mx = nx, my = ny;
      if (i < pts.length - 1) {
        const dx = pts[i + 1][0] - x, dy = pts[i + 1][1] - y, n = Math.hypot(dx, dy) || 1;
        [mx, my] = [dy / n, -dx / n];
      }
      const bend = i ? mx * nx + my * ny : 1;
      if (bend < .985) disc(pts[i]);
      if (!i || i === pts.length - 1) side(x, y, mx * h, my * h, true);
      else if (bend < .9) {
        side(x, y, nx * h, ny * h, true);
        side(x, y, mx * h, my * h, true);
      } else side(x, y, (mx + nx) * h / (1 + bend), (my + ny) * h / (1 + bend), false);
      nx = mx; ny = my;
    }
    const edge = points => {
      for (let i = 0; i < points.length; i++) {
        const [x, y, sharp] = points[i], next = points[i + 1];
        if (sharp || !next) ctx.lineTo(x, y);
        else ctx.quadraticCurveTo(x, y, (x + next[0]) / 2, (y + next[1]) / 2);
      }
    };
    ctx.moveTo(left[0][0], left[0][1]);
    edge(left);
    edge(right.reverse());
    ctx.closePath();
  }
}

let W, lens, tall = false, scenes = [], shown = -1, target = 0, ticking = false, before = 0, figures = [];

// ——— The film. Each scene owns a stretch of the page; q runs from 0 to 1.
const show = (d, to, light = 1, from = 0) => { d.to = clamp(to); d.light = clamp(light); d.from = clamp(from); };
const paper = (name, light, to = 1) => { const g = W.grids[name]; g.light = light; g.to = to; };
// A camera in front of a sheet: how far right and up on it, and from how far.
function facing({ o, r, u }, x, y, far, dx = 0, dy = 0, fov = 40, roll = 0) {
  const n = [r[1] * u[2] - r[2] * u[1], r[2] * u[0] - r[0] * u[2], r[0] * u[1] - r[1] * u[0]];
  const to = add(o, add(times(r, x), times(u, y)));
  return look(add(to, add(times(n, far), add(times(r, dx), times(u, dy)))), to, fov, roll);
}
const VIEWS = () => {
  // A long line needs a wide window. In a squarer one, stand further back.
  const away = ({ pos, aim, fov, roll }, back) => look(pos.map((v, i) => mix(aim[i], v, Math.max(1, back))), aim, fov, roll);
  const off = (view, wide) => away(view, wide * innerHeight / innerWidth);
  const p = tall, mid = -LENGTH / 2, S = W.sheet, end = -15 * W.tunnel.step + W.tunnel.at[2];
  return {
    title: p ? away(look([1.6, 78, 137], [.25, 0, 104.6], 34, -.02), 640 / innerHeight) : off(look([3, 35.5, 128], [0, 0, 104], 40, -.035), 1.45),
    high: p ? look([0, 74, 118], [0, 0, 98], 36) : off(look([0, 40, 114], [0, 0, 97], 42, .01), 1.45),
    low: look([-1.25, 3.1, 58], [-.4, 1.75, 10], p ? 62 : 50),
    side: p ? look([2750, 150, mid + 90], [0, 170, mid + 60], 36, -Math.PI / 2) : off(look([1330, 120, mid + 40], [0, 62, mid], 36), 1.55),
    curve: p ? look([2600, 220, mid + 10], [0, 200, mid + 42], 36, -Math.PI / 2 + .02) : off(look([1240, 240, mid + 150], [0, 78, mid], 36, .012), 1.55),
    integral: p ? look([3040, 90, mid], [0, 110, mid], 36) : off(look([1010, 60, mid + 60], [0, 118, mid], 36, -.008), 1.55),
    integralB: p ? look([2960, 130, mid - 110], [0, 110, mid], 36) : off(look([960, 130, mid - 130], [0, 122, mid], 36, .008), 1.55),
    leaving: look([360, 90, -1250], [-60, 44, -1440], 42, .03),
    page: p ? facing(S, -12, 32, 345, 70, 26) : off(facing(S, -8, 40, 150, 78, 34, 40, .03), 1.4),
    pageB: p ? facing(S, -11.5, 32, 300, -8, 4) : off(facing(S, -3, 39, 128, -6, 4, 40, -.004), 1.4),
    lift: look([-90, 178, -1500], [-20, 206, -1700], 46, -.05),
    mouth: look([0, 210, W.tunnel.at[2] + 44], [0, 210, end], p ? 60 : 46, .02, .24),
    core: p ? look([0, 210, end + 330], [0, 204, end], 52) : look([-5, 212, end + 236], [-34, 205, end], 40, -.012),
    leave: look([8, 214, end + 40], [0, 90, -2440], 48, .04),
    pot: look([p ? 14 : 20, 18, W.oak.o[2] + (p ? 74 : 60)], [p ? 0 : -8, 30, W.oak.o[2]], p ? 48 : 46, .02),
    crown: look([p ? -10 : -34, p ? 78 : 74, W.oak.o[2] + (p ? 200 : 142)], [p ? 0 : -27, p ? 38 : 57, W.oak.o[2]], 44),
  };
};

const ahead = (q, from, to) => {
  const size = name => scenes.find(s => s.name === name).size;
  return (q - 1) * size(from) / size(to);
};

const cues = {
  cover(q, V) {
    for (const d of W.title) show(d, 1);
    // The pen leaves the title and sets off toward the start.
    this.head(mix(-START, 42, ease(part(q, .3, 1))));
    show(W.start, part(q, .8, .96));
    paper('road', 1);
    this.woods(58, part(q, .74, 1));
    return path([[0, V.title], [.36, V.high], [1, V.low]], q);
  },
  course(q, V) {
    // The runner's line keeps ahead of the camera all the way to the finish.
    const run = mix(q, ease(q), .7), z = 58 - run * (LENGTH + 34), sway = Math.sin(run * 21) * .8, km = clamp((40 - z) / UNIT, 0, KM);
    this.head(100 - z + run * 60);
    paper('road', 1);
    this.woods(z, 1);
    for (const mark of W.marks) for (const [i, d] of mark.parts.entries()) show(d, part(at(mark.km) + z, 190 - i * 18, 112 - i * 14), tall && i === 1 ? 0 : 1);
    show(W.start, 1);
    show(W.finish, part(-z, LENGTH - 130, LENGTH - 60));
    clock(km, secondsAt(km), part(q, .015, .05) * (1 - part(q, .955, .99)));
    const own = look([-1.25 + sway, 3.1 + Math.sin(run * 13) * .3, z], [-.4 + sway * .4, 1.75, z - 48], tall ? 62 : 50, Math.sin(run * 21) * -.02);
    return between(own, look([26, 17, z + 14], [0, 3, z - 44], tall ? 56 : 48, .02), part(q, .9, 1));
  },
  lead(q, V) {
    this.head(LENGTH);
    show(W.start, 1); show(W.finish, 1);
    lens.haze = 1 - part(q, .04, .24);
    this.woods(58 - LENGTH - 34, 1 - part(q, .02, .16));
    paper('road', 1 - part(q, .06, .24));
    paper('floor', part(q, .06, .3));
    paper('wall', part(q, .16, .4), ease(part(q, .1, .46)));
    const drawn = ease(part(q, .22, .66)), out = 1 - part(q, .9, 1);
    show(W.curve, drawn, out);
    for (const d of W.drops) show(d, part(drawn * KM, d.km, d.km + 2.4), out * .7);
    show(W.gain, part(q, .5, .68), out);
    const from = look([26, 17, 58 - LENGTH - 20], [0, 3, 58 - LENGTH - 78], tall ? 56 : 48, .02);
    // Swing out along an arc rather than cutting straight through the course.
    const c = path([[0, from], [.34, V.side], [1, V.curve]], q), wide = Math.sin(Math.PI * soft(part(q, 0, .34)));
    return { ...c, pos: add(c.pos, [wide * 60, wide * 190, -wide * 260]) };
  },
  integral(q, V) {
    const out = 1 - part(q, .88, .98);
    lens.haze = 0;
    this.head(LENGTH);
    show(W.start, 1, out); show(W.finish, 1, out);
    show(W.integral, ease(part(q, .1, .54)), out);
    show(W.total, ease(part(q, .5, .74)), out);
    for (const d of W.course) d.light = out;
    paper('floor', out); paper('wall', out);
    this.sheet(ahead(q, 'integral', 'note'), 1);
    return path([[0, V.curve], [.3, V.integral], [.82, V.integralB], [1, V.leaving]], q);
  },
  note(q, V) {
    const out = 1 - part(q, .9, .99);
    this.sheet(q, out);
    this.fences(ahead(q, 'note', 'bracket'), 1);
    show(W.lineB, part(q, .34, .5), out);
    show(W.roots, part(q, .48, .72), out);
    show(W.ring, ease(part(q, .73, .81)), out);
    show(W.word, part(q, .79, .88), out);
    return path([[0, V.leaving], [.26, V.page], [.88, V.pageB], [1, V.lift]], q);
  },
  bracket(q, V) {
    const out = 1 - part(q, .93, 1);
    this.fences(q, out);
    show(W.vector, part(q, .5, .84), out);
    show(W.oak, part(q, .88, 1) * .05);
    paper('soil', part(q, .9, 1));
    return path([[0, V.lift], [.17, V.mouth], [.84, V.core], [1, V.leave]], q);
  },
  oak(q, V) {
    show(W.oak, .05 + .95 * ease(part(q, 0, .84)));
    paper('soil', 1);
    return path([[0, V.leave], [.26, V.pot], [.9, V.crown], [1, V.crown]], q);
  },
  sheet(q, light) {
    paper('sheet', part(q, -.14, 0) * light, ease(part(q, -.14, .2)));
    show(W.lineA, part(q, .06, .34), light);
  },
  fences(q, light) {
    paper('hall', part(q, -.1, .08) * light); paper('far', part(q, -.1, .08) * light);
    for (const [i, pair] of W.brackets.entries()) for (const d of pair) show(d, ease(part(q, -.12 + i * .032, .02 + i * .039)), light);
  },
  head(to) {
    for (const d of W.course) show(d, part(to, ...d.reach));
  },
  woods(z, light) {
    for (const d of W.trees) show(d, part(d.reach + z, 205, 96), light);
  },
};

const dial = document.querySelector('#clock'), dials = dial && { km: dial.querySelector('b'), time: dial.querySelector('time') };
function clock(km, seconds, light) {
  dial.style.opacity = light;
  if (!light) return;
  dials.km.textContent = km.toFixed(1);
  const s = Math.floor(seconds), two = v => String(v).padStart(2, '0');
  dials.time.textContent = `${Math.floor(s / 3600)}:${two(Math.floor(s / 60) % 60)}:${two(s % 60)}`;
}

// Under reduced motion each scene holds one finished frame instead of moving.
const POSE = { cover: 0, course: .44, lead: .8, integral: .8, note: .88, bracket: .84, oak: 1 };

const bar = document.querySelector('header'), last = document.querySelector('.last');

function measure() {
  tall = innerWidth / innerHeight < .92;
  lens.measure();
  W.lay(tall);
  // Where the words stand on the screen while their scene is held in place.
  const small = last.querySelector('.hold').offsetHeight, low = parseFloat(getComputedStyle(last.querySelector('.beat')).bottom);
  const room = el => (el.classList.contains('text') ? [el] : [...el.children]).map(part => {
    const [x, y] = part === el ? [0, 0] : [part.offsetLeft, part.offsetTop];
    return [el.offsetLeft + x, small - low - el.offsetHeight + y, part.offsetWidth, part.offsetHeight];
  });
  scenes = [...document.querySelectorAll('[data-scene]')].map(el => ({
    name: el.dataset.scene, top: el.offsetTop, size: el.offsetHeight,
    beats: [...el.querySelectorAll('.beat')].map(b => [b, ...b.dataset.at.split(' ').map(Number), room(b)]),
  }));
  scenes.at(-1).size -= film.clientHeight;
  for (const f of figures) { f.lens.measure(); f.drawn = -1; }
}

function frame(y) {
  for (const f of figures) sketch(f);
  const end = scenes.at(-1).top + scenes.at(-1).size + film.clientHeight;
  root.classList.toggle('below', y > end - bar.offsetHeight * 2.4);
  if (y > end) return;
  const i = Math.max(0, scenes.findLastIndex(s => y >= s.top));
  const s = scenes[i], q = clamp((y - s.top) / s.size), at = still.matches ? POSE[s.name] : q;
  for (const d of W.all) d.to = 0;
  for (const g of Object.values(W.grids)) g.light = 0;
  dial.style.opacity = 0;
  lens.haze = 1;
  lens.aim(cues[s.name](at, VIEWS()));
  // The road is as long as the course, so only the squares around the camera.
  const { road } = W.grids, here = -lens.pos[2] / road.cell | 0;
  road.area = [-56 * road.cell, (here - 14) * road.cell, 56 * road.cell, (here + 72) * road.cell];
  // The paper changes tone between scenes, never its character.
  const fields = FIELDS[theme()], inks = PENS[theme()];
  const field = blend(fields[s.name], fields[scenes[i + 1]?.name ?? 'paper'], part(q, .84, 1));
  lens.clear(field);
  for (const g of Object.values(W.grids)) lens.rule(g, inks);
  lens.finish(.36);
  for (const d of W.all) lens.draw(d, inks);
  lens.finish();
  lens.quiet([0, 0, innerWidth, bar.offsetHeight * .55], field, 1, 56);
  for (const [k, other] of scenes.entries()) for (const [el, from, to, boxes] of other.beats) {
    const hold = Math.min(.06, (to - from) / 4), rise = from <= 0 ? 1 : part(q, from, from + hold);
    const light = k !== i ? 0 : ease(rise) * (to >= 1 ? 1 : 1 - part(q, to - hold, to));
    if (light) for (const box of boxes) lens.quiet(box, field, light);
    if (el.light === light) continue;
    el.light = light;
    el.style.opacity = light;
    el.style.transform = still.matches ? '' : `translateY(${(1 - ease(rise)) * 16}px)`;
    if (el.querySelector('a')) el.style.visibility = light ? '' : 'hidden';
  }
}

// The formulas further down write themselves too, as they come into view.
function sketch(f) {
  const { top, height } = f.lens.canvas.getBoundingClientRect();
  if (top > innerHeight + 80 || top + height < -80) return;
  const t = still.matches ? 1 : part((innerHeight - top - height * .5) / innerHeight, .06, .62);
  if (t === f.drawn) return;
  f.drawn = t;
  const { w, h } = f.lens, wide = f.item.w / 1000, high = f.item.h / 1000, fov = 30;
  const far = Math.max(high * 1.12, wide * 1.06 * h / w) / 2 / Math.tan(fov * Math.PI / 360), turn = 1 - soft(clamp(t * 1.15));
  f.lens.aim(look([wide * .5 + far * .62 * turn, high / 2 + far * .34 * turn, far * (1 - turn * .16)], [wide / 2, high / 2, 0], fov, -.05 * turn));
  f.lens.clear();
  show(f.drawing, ease(t));
  f.lens.draw(f.drawing, PENS[theme()]);
  f.lens.finish();
}
const PENS = Object.fromEntries(Object.entries(INKS).map(([name, inks]) => [name, Object.fromEntries(Object.entries(inks).map(([ink, hex]) => [ink, [1, 3, 5].map(i => parseInt(hex.slice(i, i + 2), 16)).join(' ')]))]));
const theme = () => root.dataset.theme ?? (dark.matches ? 'dark' : 'light');
function blend(a, b, t) {
  const [p, r] = [a, b].map(h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16)));
  return `rgb(${p.map((v, i) => Math.round(mix(v, r[i], t))).join(' ')})`;
}

// Follow the scroll with a little weight, so a mouse wheel does not judder.
// A reader who asked for less motion gets the same drawings without the glide.
function tick(now) {
  const dt = Math.min(50, now - before);
  before = now;
  const gap = target - shown;
  shown = shown < 0 || still.matches || Math.abs(gap) < .4 || Math.abs(gap) > innerHeight * 3 ? target : shown + gap * (1 - Math.exp(-dt / 85));
  frame(shown);
  ticking = shown !== target;
  if (ticking) requestAnimationFrame(tick);
}
function wake() {
  target = scrollY;
  if (ticking || !W) return;
  ticking = true;
  before = performance.now();
  requestAnimationFrame(tick);
}

async function start() {
  const response = await fetch(new URL('assets/strokes.json', import.meta.url));
  if (!response.ok) throw new Error(response.status);
  const source = await response.json();
  W = build(source);
  lens = new Lens(film, LAYERS);
  figures = [...document.querySelectorAll('canvas[data-draw]')].map(canvas => {
    const item = source[canvas.dataset.draw];
    return { lens: new Lens(canvas), item, drawing: build.one(item), drawn: -1 };
  });
  measure();
  addEventListener('scroll', wake, { passive: true });
  const again = () => { measure(); wake(); };
  addEventListener('resize', again);
  dark.addEventListener('change', again);
  still.addEventListener('change', again);
  new MutationObserver(again).observe(root, { attributes: true, attributeFilter: ['data-theme'] });
  new ResizeObserver(again).observe(document.body);
  root.classList.add('ready');
  wake();
  // The title writes itself once, on arrival, and never waits for the reader.
  if (still.matches || scrollY > innerHeight * .3) return;
  const begin = performance.now(), base = cues.cover, whole = W.title.reduce((sum, d) => sum + d.span, 0);
  const intro = now => {
    const t = (now - begin) / 1000;
    cues.cover = function (q, V) {
      const c = base.call(this, q, V), away = 1 - soft(part(t, 0, 3));
      let done = 0;
      for (const d of W.title) {
        d.to = ease(part(t, .1 + done / whole * 3, .3 + (done + d.span) / whole * 3));
        done += d.span;
      }
      return { ...c, pos: add(c.pos, times(tall ? [10, -30, 24] : [7, -20, 14], away)), roll: c.roll - away * .06 };
    };
    if (t < 3.4) {
      if (!ticking) frame(Math.max(0, shown));
      requestAnimationFrame(intro);
    } else {
      cues.cover = base;
      if (!ticking) frame(Math.max(0, shown));
    }
  };
  requestAnimationFrame(intro);
}
if (film) start().catch(() => root.classList.remove('filmed'));
