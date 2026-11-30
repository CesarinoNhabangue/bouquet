// Voxel Bouquet - geometry (a JavaScript port of the Python builder)
// Every part of the bouquet is a shape rule evaluated at the centre of every
// voxel; the resulting block grid is turned into a mesh of visible faces with
// ambient occlusion, brick seams and stud positions.

// ---------------------------------------------------------------- parameters
export const TAG_DEFAULT_TEXT = "ENTER A SENTENCE";
export const TAG_PIXEL = 0.30;
export const TAG_MAX_WIDTH = 15.0;
export const TAG_MAX_CHARS = 40;
export const TAG_LINE_CHARS = 16;
export const TAG_MAX_LINES = 3;
const FILL_FRACTION = 0.70;
const CAMERA_FOV_DEG = 30.0;
const FRAME_MIN_HEIGHT = 80.0;

// ---------------------------------------------------------------- palette
const STATIC_PALETTE = [
  ["white", [250, 248, 240], true],
  ["leaf", [96, 140, 88], true], ["leaf_d", [70, 114, 74], true],
  ["leaf_l", [138, 170, 110], true], ["stem", [84, 126, 76], true],
  ["foliage", [70, 112, 72], true], ["foliage2", [88, 132, 84], true],
  ["sepal", [88, 132, 80], true],
  ["cr_ctr", [212, 196, 120], true], ["cr_stam", [168, 150, 80], true],
  ["daisy_ctr", [246, 190, 40], true], ["daisy_ring", [206, 138, 28], true],
  ["tag_plate", [248, 242, 230], false], ["tag_border", [226, 176, 180], false],
  ["tag_text", [150, 40, 76], false], ["tag_gold", [212, 172, 96], false],
  ["tag_string", [236, 226, 204], false],
];

class Palette {
  constructor() {
    this.entries = [];
    this.index = {};
    for (const [n, c, st] of STATIC_PALETTE) this.add(n, c, st);
  }
  add(name, rgb, studs = true) {
    if (!(name in this.index)) {
      if (this.entries.length >= 255) throw new Error("too many colours");
      this.entries.push([rgb.map((v) => Math.trunc(v)), studs]);
      this.index[name] = this.entries.length;
    }
    return this.index[name];
  }
  arrays() {
    const n = this.entries.length + 1;
    const lin = new Float32Array(n * 3);
    const stud = new Uint8Array(n);
    this.entries.forEach(([c, st], i) => {
      for (let k = 0; k < 3; k++) lin[(i + 1) * 3 + k] = Math.pow(c[k] / 255, 2.2);
      stud[i + 1] = st ? 1 : 0;
    });
    return { lin, stud };
  }
}
const STATIC = new Palette();
let P = STATIC.index; // palette indices for the build in progress

// ---------------------------------------------------------------- pixel font
export const PIXEL_FONT = {
  A: [".#.", "#.#", "###", "#.#", "#.#"], B: ["##.", "#.#", "##.", "#.#", "##."],
  C: [".##", "#..", "#..", "#..", ".##"], D: ["##.", "#.#", "#.#", "#.#", "##."],
  E: ["###", "#..", "##.", "#..", "###"], F: ["###", "#..", "##.", "#..", "#.."],
  G: [".##", "#..", "#.#", "#.#", ".##"], H: ["#.#", "#.#", "###", "#.#", "#.#"],
  I: ["###", ".#.", ".#.", ".#.", "###"], J: ["..#", "..#", "..#", "#.#", ".#."],
  K: ["#.#", "#.#", "##.", "#.#", "#.#"], L: ["#..", "#..", "#..", "#..", "###"],
  M: ["#...#", "##.##", "#.#.#", "#...#", "#...#"],
  N: ["#..#", "##.#", "#.##", "#..#", "#..#"],
  O: [".#.", "#.#", "#.#", "#.#", ".#."], P: ["##.", "#.#", "##.", "#..", "#.."],
  Q: [".#.", "#.#", "#.#", "##.", ".##"], R: ["##.", "#.#", "##.", "#.#", "#.#"],
  S: [".##", "#..", ".#.", "..#", "##."], T: ["###", ".#.", ".#.", ".#.", ".#."],
  U: ["#.#", "#.#", "#.#", "#.#", "###"], V: ["#...#", "#...#", ".#.#.", ".#.#.", "..#.."],
  W: ["#...#", "#...#", "#.#.#", "##.##", "#...#"],
  X: ["#.#", "#.#", ".#.", "#.#", "#.#"], Y: ["#.#", "#.#", ".#.", ".#.", ".#."],
  Z: ["###", "..#", ".#.", "#..", "###"], " ": ["..", "..", "..", "..", ".."],
  0: ["###", "#.#", "#.#", "#.#", "###"], 1: [".#.", "##.", ".#.", ".#.", "###"],
  2: ["##.", "..#", ".#.", "#..", "###"], 3: ["##.", "..#", ".#.", "..#", "##."],
  4: ["#.#", "#.#", "###", "..#", "..#"], 5: ["###", "#..", "##.", "..#", "##."],
  6: [".##", "#..", "###", "#.#", "###"], 7: ["###", "..#", ".#.", ".#.", ".#."],
  8: ["###", "#.#", "###", "#.#", "###"], 9: ["###", "#.#", "###", "..#", "##."],
  "-": ["...", "...", "###", "...", "..."], ".": [".", ".", ".", ".", "#"],
  "!": ["#", "#", "#", ".", "#"], "'": ["#", "#", ".", ".", "."],
  ",": ["..", "..", "..", ".#", "#."], "&": [".#.", "#.#", ".#.", "#.#", ".##"],
  "+": ["...", ".#.", "###", ".#.", "..."], "?": ["##.", "..#", ".#.", "...", ".#."],
  "*": [".#.#.", "#####", "#####", ".###.", "..#.."], // heart
};

export function cleanName(text) {
  let out = "";
  for (const ch of String(text).toUpperCase()) if (ch in PIXEL_FONT) out += ch;
  out = out.split(" ").filter((w) => w.length).join(" ");
  return out.slice(0, TAG_MAX_CHARS);
}

export function wrapText(text) {
  const lines = [];
  let cur = "";
  for (let w of text.split(" ")) {
    while (w.length > TAG_LINE_CHARS) {
      if (cur) { lines.push(cur); cur = ""; }
      lines.push(w.slice(0, TAG_LINE_CHARS));
      w = w.slice(TAG_LINE_CHARS);
    }
    if (!cur) cur = w;
    else if (cur.length + 1 + w.length <= TAG_LINE_CHARS) cur += " " + w;
    else { lines.push(cur); cur = w; }
  }
  if (cur || !lines.length) lines.push(cur);
  return lines.slice(0, TAG_MAX_LINES);
}

// ---------------------------------------------------------------- math
const TAU = Math.PI * 2;
const fmod = (a, n) => a - n * Math.floor(a / n);
const clamp = (x, a, b) => (x < a ? a : x > b ? b : x);
const wrapAngle = (x) => Math.atan2(Math.sin(x), Math.cos(x));
const rad = (d) => (d * Math.PI) / 180;
const add = (a, b) => [a[0] + b[0], a[1] + b[1], a[2] + b[2]];
const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const mul = (a, s) => [a[0] * s, a[1] * s, a[2] * s];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
const norm = (a) => Math.hypot(a[0], a[1], a[2]);
const unit = (a) => { const n = norm(a); return n > 1e-12 ? mul(a, 1 / n) : a; };
const I3 = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
const cols3 = (u, v, w) => [[u[0], v[0], w[0]], [u[1], v[1], w[1]], [u[2], v[2], w[2]]];
const matmul3 = (A, B) => A.map((row) => [0, 1, 2].map((j) => row[0] * B[0][j] + row[1] * B[1][j] + row[2] * B[2][j]));
export function rotY(a) {
  const c = Math.cos(a), s = Math.sin(a);
  return [[c, 0, s], [0, 1, 0], [-s, 0, c]];
}
function frameFromUp(up, hint = [0, 0, 1]) {
  const v = unit(up);
  let h = hint;
  if (Math.abs(dot(h, v)) > 0.95) h = [1, 0, 0];
  const u = unit(cross(v, h));
  const w = cross(u, v);
  return cols3(u, v, w);
}
function dirFromAngles(polarDeg, azDeg) {
  const p = rad(polarDeg), a = rad(azDeg);
  return [Math.sin(p) * Math.cos(a), Math.cos(p), Math.sin(p) * Math.sin(a)];
}
function rng(seed) { // mulberry32
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  const normal = () => {
    const u = Math.max(1e-9, next()), v = next();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(TAU * v);
  };
  return { next, normal, uniform: (lo, hi) => lo + (hi - lo) * next() };
}

// ---------------------------------------------------------------- voxel grid
class VoxelGrid {
  constructor(lo, hi, scale = 1.0, origin = [0, 0, 0]) {
    this.lo = lo.map((v) => Math.trunc(v));
    this.hi = hi.map((v) => Math.trunc(v));
    this.scale = scale;
    this.origin = origin;
    this.nx = this.hi[0] - this.lo[0];
    this.ny = this.hi[1] - this.lo[1];
    this.nz = this.hi[2] - this.lo[2];
    this.data = new Uint8Array(this.nx * this.ny * this.nz);
  }
  idx(x, y, z) { return (x * this.ny + y) * this.nz + z; }
  paint(c, M, radius, fn, onlyEmpty = false) {
    const lo = [0, 1, 2].map((i) => Math.max(Math.floor(c[i] - radius), this.lo[i]));
    const hi = [0, 1, 2].map((i) => Math.min(Math.ceil(c[i] + radius) + 1, this.hi[i]));
    if (hi[0] <= lo[0] || hi[1] <= lo[1] || hi[2] <= lo[2]) return;
    const [m00, m01, m02] = M[0], [m10, m11, m12] = M[1], [m20, m21, m22] = M[2];
    const d = this.data;
    for (let x = lo[0]; x < hi[0]; x++) {
      const px = x + 0.5 - c[0];
      for (let y = lo[1]; y < hi[1]; y++) {
        const py = y + 0.5 - c[1];
        let base = ((x - this.lo[0]) * this.ny + (y - this.lo[1])) * this.nz - this.lo[2];
        for (let z = lo[2]; z < hi[2]; z++) {
          const pz = z + 0.5 - c[2];
          const col = fn(px * m00 + py * m10 + pz * m20, px * m01 + py * m11 + pz * m21,
            px * m02 + py * m12 + pz * m22);
          if (col > 0) {
            const i = base + z;
            if (onlyEmpty && d[i]) continue;
            d[i] = col;
          }
        }
      }
    }
  }
  paintWorld(lo, hi, fn, onlyEmpty = false) {
    const c = [0, 1, 2].map((i) => (lo[i] + hi[i]) / 2);
    const r = Math.max(hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]) / 2;
    this.paint(c, I3, r, (u, v, w) => fn(u + c[0], v + c[1], w + c[2]), onlyEmpty);
  }
  setPoint(p, colorIdx) {
    const x = Math.floor(p[0]) - this.lo[0], y = Math.floor(p[1]) - this.lo[1], z = Math.floor(p[2]) - this.lo[2];
    if (x < 0 || y < 0 || z < 0 || x >= this.nx || y >= this.ny || z >= this.nz) return;
    this.data[this.idx(x, y, z)] = colorIdx;
  }
}

// ---------------------------------------------------------------- design options
export const FLOWER_COLORS = {
  Pink: [236, 128, 166], Blush: [244, 186, 186], "Dusty pink": [212, 128, 140],
  Red: [200, 28, 48], "Deep rose": [160, 36, 76], Peach: [250, 166, 124],
  Yellow: [250, 204, 70], Ivory: [246, 236, 212], White: [250, 250, 246],
  Lilac: [190, 154, 226], Purple: [124, 70, 178],
};
export const MIXED = "Mixed pinks";
export const MIXED_SET = ["Dusty pink", "Blush", "Deep rose"];
export const FLOWER_SWATCHES = [MIXED, ...Object.keys(FLOWER_COLORS)];
export const FLOWER_KINDS = {
  Roses: ["Mixed pinks", 1.0], Blossoms: ["Ivory", 0.95],
  Tulips: ["Pink", 0.92], Daisies: ["White", 0.92], Lavender: ["Lilac", 0.9],
};
export const SIZES = { Small: 13.0, Medium: 18.0, Large: 24.0, Huge: 30.0 };
export const WRAP_STYLES = ["None", "Paper", "Cone", "Ruffle"];
export const WRAP_TEXTURES = ["Plain", "Two-tone", "Stripes", "Dots", "Speckle"];
export const WRAP_COLORS = {
  Cream: [238, 226, 206], Blush: [232, 190, 190], "Dusty pink": [206, 150, 160],
  Kraft: [190, 148, 106], White: [246, 245, 241], Black: [44, 40, 46],
  Sage: [150, 176, 148], Lilac: [192, 172, 216], Navy: [42, 56, 98],
  Burgundy: [122, 30, 52],
};
export const BOW_STYLES = ["None", "Band", "Bow", "Grand"];
export const BOW_COLORS = {
  Rose: [174, 62, 92], Red: [198, 30, 50], Pink: [236, 140, 172],
  Ivory: [246, 238, 222], Gold: [212, 172, 96], Black: [38, 34, 40],
  Sage: [128, 160, 124], Lilac: [170, 140, 212], Navy: [40, 56, 102],
};

const defaultColors = () => Object.fromEntries(Object.entries(FLOWER_KINDS).map(([k, v]) => [k, v[0]]));
export const DEFAULT_DESIGN = {
  kinds: ["Roses", "Blossoms"], colors: defaultColors(), babys_breath: true, intensity: 0.5,
  size: "Large", wrap_style: "Paper", wrap_texture: "Two-tone", wrap_color: "Blush",
  bow_style: "Bow", bow_color: "Rose",
};
export function copyDesign(d) {
  return { ...d, kinds: [...d.kinds], colors: { ...d.colors } };
}
function preset(kw = {}) {
  const d = copyDesign(DEFAULT_DESIGN);
  d.colors = defaultColors();
  const { colors = {}, ...rest } = kw;
  Object.assign(d, rest);
  Object.assign(d.colors, colors);
  return d;
}
export const PRESETS = {
  "Classic Romance": preset(),
  "Red Passion": preset({ kinds: ["Roses"], colors: { Roses: "Red" }, intensity: 0.6, wrap_style: "Paper", wrap_texture: "Plain", wrap_color: "Black", bow_style: "Grand", bow_color: "Red" }),
  Sunshine: preset({ kinds: ["Daisies", "Tulips"], colors: { Tulips: "Yellow" }, babys_breath: false, intensity: 0.55, size: "Medium", wrap_style: "Cone", wrap_texture: "Speckle", wrap_color: "Kraft", bow_color: "Gold" }),
  "Lavender Dream": preset({ kinds: ["Roses", "Lavender", "Blossoms"], colors: { Roses: "Lilac", Lavender: "Purple", Blossoms: "White" }, wrap_style: "Ruffle", wrap_texture: "Plain", wrap_color: "Lilac", bow_color: "Ivory" }),
  "Spring Garden": preset({ kinds: ["Tulips", "Daisies", "Blossoms"], colors: { Tulips: "Pink", Blossoms: "Yellow" }, babys_breath: false, intensity: 0.6, size: "Medium", wrap_style: "None", bow_style: "Band", bow_color: "Pink" }),
  "Peach Blush": preset({ kinds: ["Roses", "Blossoms"], colors: { Roses: "Peach", Blossoms: "Blush" }, intensity: 0.45, wrap_texture: "Stripes", wrap_color: "Cream", bow_color: "Gold" }),
  Midnight: preset({ kinds: ["Roses", "Lavender"], colors: { Roses: "Deep rose", Lavender: "Purple" }, intensity: 0.7, wrap_style: "Cone", wrap_texture: "Plain", wrap_color: "Navy", bow_style: "Grand", bow_color: "Ivory" }),
  "Bridal White": preset({ kinds: ["Roses", "Blossoms"], colors: { Roses: "White", Blossoms: "Ivory" }, intensity: 0.4, size: "Huge", wrap_style: "Ruffle", wrap_texture: "Plain", wrap_color: "White", bow_color: "Ivory" }),
};
export function sameDesign(a, b) {
  return JSON.stringify(normalised(a)) === JSON.stringify(normalised(b));
}
function normalised(d) {
  const c = {};
  for (const k of Object.keys(FLOWER_KINDS)) c[k] = d.colors[k];
  return [d.kinds, c, d.babys_breath, +d.intensity.toFixed(2), d.size, d.wrap_style, d.wrap_texture, d.wrap_color, d.bow_style, d.bow_color];
}
export function randomDesign() {
  const r = Math.random;
  const pick = (arr) => arr[Math.floor(r() * arr.length)];
  const kinds = [...Object.keys(FLOWER_KINDS)].sort(() => r() - 0.5).slice(0, pick([1, 2, 2, 3, 3]));
  if (r() < 0.6 && !kinds.includes("Roses")) kinds[0] = "Roses";
  const colors = Object.fromEntries(Object.keys(FLOWER_KINDS).map((k) => [k, pick(FLOWER_SWATCHES)]));
  return {
    kinds, colors, babys_breath: r() < 0.7, intensity: Math.round((0.3 + 0.5 * r()) * 100) / 100,
    size: pick(Object.keys(SIZES)), wrap_style: pick([...WRAP_STYLES.slice(1), "Paper"]),
    wrap_texture: pick(WRAP_TEXTURES), wrap_color: pick(Object.keys(WRAP_COLORS)),
    bow_style: pick(BOW_STYLES.slice(1)), bow_color: pick(Object.keys(BOW_COLORS)),
  };
}

// ---------------------------------------------------------------- colour ramps
export const mix = (a, b, t) => a.map((x, i) => Math.round(x + (b[i] - x) * t));
function rgbToHsv(r, g, b) {
  const mx = Math.max(r, g, b), mn = Math.min(r, g, b);
  const v = mx;
  if (mn === mx) return [0, 0, v];
  const s = (mx - mn) / mx;
  const rc = (mx - r) / (mx - mn), gc = (mx - g) / (mx - mn), bc = (mx - b) / (mx - mn);
  let h;
  if (r === mx) h = bc - gc;
  else if (g === mx) h = 2 + rc - bc;
  else h = 4 + gc - rc;
  h = fmod(h / 6, 1);
  return [h, s, v];
}
function hsvToRgb(h, s, v) {
  if (s === 0) return [v, v, v];
  const i = Math.floor(h * 6), f = h * 6 - i;
  const p = v * (1 - s), q = v * (1 - s * f), t = v * (1 - s * (1 - f));
  switch (((i % 6) + 6) % 6) {
    case 0: return [v, t, p];
    case 1: return [q, v, p];
    case 2: return [p, v, t];
    case 3: return [p, q, v];
    case 4: return [t, p, v];
    default: return [v, p, q];
  }
}
export function colorRamp(base, intensity) {
  let [h, s, v] = rgbToHsv(base[0] / 255, base[1] / 255, base[2] / 255);
  s = Math.min(1, s * (0.35 + 1.3 * intensity));
  const pale = s < 0.15 && v > 0.85;
  const vMid = pale ? v : Math.min(1, v * (1.06 - 0.12 * intensity));
  const mid = hsvToRgb(h, s, vMid).map((c) => Math.trunc(c * 255));
  const depth = pale ? 0.86 : 0.6 - 0.12 * (intensity - 0.5);
  let core = hsvToRgb(h, Math.min(1, s * 1.15), vMid * depth).map((c) => Math.trunc(c * 255));
  let inner = mix(core, mid, 0.55);
  const outer = mix(mid, [255, 255, 255], 0.13);
  const tip = mix(mid, [255, 255, 255], pale ? 0.5 : 0.3);
  if (pale) {
    core = mix(mid, [214, 198, 150], 0.45);
    inner = mix(mid, [226, 214, 178], 0.35);
  }
  return [core, inner, mid, outer, tip];
}

// ---------------------------------------------------------------- flowers
function roseFn(s, colors, twist) {
  const [core, cIn, cMid, cOut, cTip] = colors.map((n) => P[n]);
  const sepal = P.sepal;
  const layers = [
    [2.1, 0.18, 0.0, 0.0, 4.6, 3, cIn, cMid],
    [3.1, 0.3, 0.02, -0.4, 4.1, 4, cMid, cOut],
    [4.1, 0.44, 0.05, -1.0, 3.3, 5, cOut, cTip],
    [5.1, 0.62, 0.09, -1.8, 2.1, 5, cOut, cTip],
  ];
  const fn = (u, v, w) => {
    const r = Math.hypot(u, w), th = Math.atan2(w, u), vs = v / s;
    let out = 0;
    const star = 2.0 + 4.6 * Math.pow(clamp(Math.cos(5 * (th + twist)), 0, 1), 3);
    if ((vs > -2.7 && vs < -1.7 && r < star * s) || (vs > -3.6 && vs <= -1.7 && r < 2.2 * s)) out = sepal;
    const spiralR = (1.0 + (0.55 * fmod(th + twist, TAU)) / TAU) * s;
    if ((r < s && vs > -1.7 && vs < 4.4) || (Math.abs(r - spiralR) < 0.6 && vs > -1.7 && vs < 5.0)) out = core;
    for (let li = 0; li < 4; li++) {
      const [a, b, curl, v0, top, n, col, tipc] = layers[li];
      const h = Math.max(vs - v0, 0);
      const R = (a + b * h + curl * h * h) * s;
      if (Math.abs(r - R) >= 0.62) continue;
      const seg = TAU / n;
      const ph = fmod(th + twist * (li + 1) * 1.7, seg) / seg;
      const ptop = top - 1.6 * (2 * ph - 1) ** 2;
      const gapw = 0.55 / Math.max(R, 0.5) / seg;
      const inGap = Math.min(ph, 1 - ph) < gapw && vs > v0 + 1.2;
      if (vs >= v0 - 0.2 && vs <= ptop && !inGap) {
        if (out === 0) out = col;
        if (vs > ptop - 0.9 && out === col) out = tipc;
      }
    }
    return out;
  };
  return [fn, 9.0 * s];
}

function blossomFn(s, colors, twist) {
  const petal = P[colors[2]], petal2 = P[colors[4]];
  const rings = [[6, 6.4, 3.5, 2.5, 0.075, 0.0, petal, 0.0], [5, 4.2, 2.4, 1.8, 0.16, 0.8, petal2, 0.6]];
  const fn = (u, v, w) => {
    const r = Math.hypot(u, w), th = Math.atan2(w, u);
    let out = 0;
    for (const [n, rmax, rmid, half, cup, lift, col, off] of rings) {
      const seg = TAU / n;
      const d = fmod(th + twist + off, seg) - seg / 2;
      const perp = r * Math.abs(Math.sin(d)), along = r * Math.cos(d);
      const ell = 1 - ((along - rmid * s) / (((rmax - 0.5) * s) / 2 + 0.6)) ** 2;
      const hw = half * s * Math.sqrt(clamp(ell, 0, 1));
      const surf = lift * s + (cup * r * r) / s;
      if (perp < hw && Math.abs(v - surf) < 0.62 && along > 0) out = col;
    }
    if (r >= 1.7 * s && r < 2.4 * s && v > 0.4 && v < 1.6 * s) out = P.cr_stam;
    if (r < 1.7 * s && v > -0.3 && v < 1.9 * s) out = P.cr_ctr;
    if (out === 0 && v < 0 && v > -1.8 && r < 1.7 * s) out = P.sepal;
    return out;
  };
  return [fn, 8.0 * s];
}

function tulipFn(s, colors, twist) {
  const [core, cIn, cMid, cOut] = colors.map((n) => P[n]);
  const H = 7.6 * s;
  const fn = (u, v, w) => {
    const r = Math.hypot(u, w), th = Math.atan2(w, u);
    let out = 0;
    const t = clamp(v / H, 0, 1);
    const prof = (1.5 + 2.3 * Math.sin(Math.min(t * 1.25, 1.0) * Math.PI * 0.62)) * s;
    const L = [[0.0, 0.0, 0.0, cMid], [-1.0, -0.9, Math.PI / 3, cIn]];
    for (let li = 0; li < 2; li++) {
      const [radOff, topOff, ang, col] = L[li];
      const R = prof + radOff;
      const seg = TAU / 3;
      const ph = fmod(th + twist + ang, seg) / seg;
      const top = H + topOff * s - 2.6 * s * (2 * ph - 1) ** 2;
      if (Math.abs(r - R) < 0.62 && v >= 0 && v <= top) {
        if (out === 0) out = col;
        if (v > top - 1.1 && out === col) out = li === 0 ? cOut : cMid;
      }
    }
    if (out === 0 && v >= -0.6 && v < 1.0 && r < prof) out = core;
    if (v > 0.3 && v < 2.4 * s && r < 0.9 * s) out = P.cr_stam;
    if (v < -0.4 && v > -2.6 && r < 1.1) out = P.stem;
    return out;
  };
  return [fn, 8.5 * s];
}

function daisyFn(s, colors, twist) {
  const petal = P[colors[3]], tip = P[colors[4]];
  const fn = (u, v, w) => {
    const r = Math.hypot(u, w), th = Math.atan2(w, u);
    let out = 0;
    const seg = TAU / 14;
    const d = fmod(th + twist, seg) - seg / 2;
    const perp = r * Math.abs(Math.sin(d));
    const surf = (0.035 * r * r) / s;
    if (perp < 0.85 * s && r > 1.6 * s && r < 6.3 * s && Math.abs(v - surf) < 0.6) out = r > 5.0 * s ? tip : petal;
    if (r < 1.9 * s && v > -0.3 && v < (1.5 - (0.25 * (r / s) ** 2) / 3.6) * s + 0.4) out = r > 1.2 * s ? P.daisy_ring : P.daisy_ctr;
    if (out === 0 && v < -0.3 && v > -1.6 && r < 1.5 * s) out = P.sepal;
    return out;
  };
  return [fn, 7.5 * s];
}

function lavenderFn(s, colors, twist) {
  const cIn = P[colors[1]], cMid = P[colors[2]], cTip = P[colors[4]];
  const spikes = [[0.0, 0.0, 11.0], [2.3, 0.0, 9.0], [-1.2, 2.0, 9.8]];
  const ca = Math.cos(twist), sa = Math.sin(twist);
  const sp = spikes.map(([ox, oz, hgt]) => [(ox * ca - oz * sa) * s, (ox * sa + oz * ca) * s, hgt * s]);
  const fn = (u, v, w) => {
    let out = 0;
    for (const [px, pz, H] of sp) {
      const lean = (Math.max(v, 0) / H) * 0.9;
      const du = u - px * (1 + lean), dw = w - pz * (1 + lean);
      const r = Math.hypot(du, dw), th = Math.atan2(dw, du);
      const t = clamp(v / H, 0, 1);
      const rr = (1.35 - 0.7 * t) * s;
      const whorl = fmod(Math.floor(v), 2) === 0;
      const bump = 0.4 * clamp(Math.cos(4 * th + v * 1.3), 0, 1);
      if (v >= 2.0 && v <= H && r < rr + (whorl ? bump : 0)) out = v > H - 1.6 ? cTip : whorl ? cMid : cIn;
      if (out === 0 && v < 2.0 && v > -3.0 && r < 0.75) out = P.stem;
    }
    return out;
  };
  return [fn, 13.0 * s];
}
const FLOWER_FNS = { Roses: roseFn, Blossoms: blossomFn, Tulips: tulipFn, Daisies: daisyFn, Lavender: lavenderFn };

function budFn(s, colors) {
  const c1 = P[colors[1]], c2 = P[colors[2]], c3 = P[colors[3]];
  const fn = (u, v, w) => {
    const r = Math.hypot(u, w), th = Math.atan2(w, u);
    let out = 0;
    const body = (r / (2.3 * s)) ** 2 + ((v - 2.8 * s) / (3.6 * s)) ** 2 < 1;
    if (body) {
      out = v > 4.6 * s ? c3 : c2;
      if (Math.abs(fmod(th * 2 + v * 0.7, 3.0) - 1.5) < 0.25) out = c1;
    }
    const sr = (1.6 + 1.6 * clamp(Math.cos(3 * th), 0, 1) ** 2) * s;
    if (v > -0.6 && v < 1.6 * s && r < sr && r > sr - 1.25) out = P.sepal;
    if (v > -2.5 && v <= 0 && r < 1.1) out = P.stem;
    return out;
  };
  return [fn, 7.0 * s];
}

function leafFn(length, width, curl) {
  const fn = (u, v, w) => {
    if (u <= 0 || u >= length) return 0;
    const t = clamp(u / length, 0, 1);
    const hw = width * Math.pow(Math.sin(Math.PI * t), 0.75);
    const vc = curl * t * t * length;
    const aw = Math.abs(w);
    if (aw >= hw || Math.abs(v - vc) >= 0.62) return 0;
    if (aw < 0.65) return P.leaf_d;
    if (aw > hw - 1.0 && aw > 1.0) return P.leaf_l;
    return P.leaf;
  };
  return [fn, length + 2];
}

function capsuleFn(d, radius, color) {
  const L2 = Math.max(dot(d, d), 1e-9), r2 = radius * radius, ci = P[color];
  const fn = (x, y, z) => {
    const t = clamp((x * d[0] + y * d[1] + z * d[2]) / L2, 0, 1);
    const px = x - t * d[0], py = y - t * d[1], pz = z - t * d[2];
    return px * px + py * py + pz * pz < r2 ? ci : 0;
  };
  return [fn, Math.sqrt(L2) + radius + 1];
}

// ---------------------------------------------------------------- layout
class Layout {
  constructor(R, wrapStyle) {
    this.R = R;
    this.y0 = 6.0;
    this.y1 = this.y0 + 13.0 + 0.75 * R;
    const H = this.y1 - this.y0;
    this.a = 0.34 * Math.min(1.0, 31.0 / H) * Math.sqrt(H / 31.0);
    this.b = Math.max(0.0, (0.83 * R - 3.0 - this.a * H) / (H * H));
    this.C = [0.0, this.y1 + 0.5 * R, 0.0];
    this.ribY = this.y0 + 0.23 * H;
    this.wrapStyle = wrapStyle;
    this.bandExtra = { None: null, Paper: 3.1, Cone: 1.7, Ruffle: 2.2 }[wrapStyle];
  }
  wrapR(y) { const t = Math.max(y - this.y0, 0); return 3.0 + t * this.a + this.b * t * t; }
  bandR(y) { return this.bandExtra === null ? 2.6 : this.wrapR(y) + this.bandExtra; }
  knot() { const ky = this.ribY + 1.5; return [0.0, ky, this.bandR(ky) + 1.0]; }
}

function wrapPattern(texture, th, y, rho, layer, x, z) {
  switch (texture) {
    case "Stripes": return fmod(Math.floor(((th + Math.PI) / TAU) * 26), 2) === 0;
    case "Dots": {
      const vv = fmod(y, 4.0) - 2.0;
      if (fmod(Math.floor(y / 4.0), 2) === 0) { const uu = fmod(th * rho, 4.0) - 2.0; return uu * uu + vv * vv < 1.6; }
      const uu2 = fmod(th * rho + 2.0, 4.0) - 2.0;
      return uu2 * uu2 + vv * vv < 1.6;
    }
    case "Speckle": {
      const h = Math.floor(x) * 73856093 + Math.floor(y) * 19349663 + Math.floor(z) * 83492791;
      return Math.abs(h) % 100 < 13;
    }
    case "Two-tone": return layer % 2 === 1;
    default: return false;
  }
}

function wrapperFn(L, texture) {
  const style = L.wrapStyle;
  const main = P.wr_main, alt = P.wr_alt, lining = P.wr_lining;
  const n = L.R < 27 ? 6 : 7;
  const hw = rad((54 * 6) / n);
  const centres = Array.from({ length: n }, (_, i) => rad(15 + (i * 360) / n));
  const colour = (th, y, rho, layer, x, z) => (wrapPattern(texture, th, y, rho, layer, x, z) ? alt : main);
  return (x, y, z) => {
    if (style === "None" || y <= L.y0) return 0;
    const rho = Math.hypot(x, z);
    const rb = L.wrapR(y);
    if (rho > rb + 14) return 0;
    const th = Math.atan2(z, x);
    let out = 0;
    if (style === "Paper") {
      if (Math.abs(rho - rb) < 0.7 && y < L.y1 + 2) out = lining;
      for (let i = 0; i < n; i++) {
        const d = wrapAngle(th - centres[i]);
        const k = clamp(1 - Math.abs(d) / hw, 0, 1);
        if (k <= 0) continue;
        const R = rb + (i % 2 ? 0.9 : 1.7) + 0.45 * k + 0.25 * Math.abs(Math.sin(d * 3.0));
        const top = L.y1 - 1 + (5 + 0.13 * L.R) * Math.pow(k, 1.3) + (i % 2 ? 1.5 : 0);
        if (Math.abs(rho - R) < 0.72 && y < top) out = colour(th, y, rho, i, x, z);
      }
    } else if (style === "Cone") {
      const top = L.y1 + 2.5 - 5.0 * Math.sin(th);
      if (y >= top) return 0;
      if (Math.abs(rho - rb) < 0.7) out = lining;
      if (Math.abs(rho - (rb + 1.1)) < 0.72) {
        out = colour(th, y, rho, 0, x, z);
        const cuff = y > top - 3.2;
        if (cuff) out = texture !== "Two-tone" ? alt : main;
        else if (texture === "Two-tone") out = alt;
        if (Math.abs(wrapAngle(th + Math.PI / 2)) < 0.06) out = lining;
      }
    } else if (style === "Ruffle") {
      if (Math.abs(rho - rb) < 0.7 && y < L.y1) out = lining;
      const flare = Math.max(y - (L.y1 - 6), 0) * 0.55;
      const layers = [[2.0, 0.0, 3.0], [0.9, 1.6, 6.0]];
      for (let li = 0; li < 2; li++) {
        const [off, ph, topAdd] = layers[li];
        const R = rb + off + 0.8 * Math.sin(12 * th + ph) + flare;
        const top = L.y1 + topAdd + 1.3 * Math.sin(12 * th + ph + 0.7);
        if (Math.abs(rho - R) < 0.75 && y < top) out = colour(th, y, rho, li, x, z);
      }
    }
    return out;
  };
}

function ribbonFn(L, style) {
  const knot = L.knot();
  if (style === "None") return [() => 0, knot];
  const main = P.ribbon, dark = P.ribbon_d;
  const [kx, ky, kz] = knot;
  const bh = style !== "Grand" ? 4.0 : 5.0;
  const ks = style !== "Grand" ? 2.2 : 2.8;
  const big = { Band: 0.0, Bow: 1.0, Grand: 1.45 }[style];
  const tailLen = { Band: 0.45, Bow: 1.0, Grand: 1.25 }[style];
  const tails = [-1, 1].map((sd) => {
    const a = [kx + sd * 1.2, ky - 1.5, kz];
    const endY = ky - 1.5 - (ky - 1.5 - (L.y0 - 1.5)) * tailLen;
    const b = [kx + sd * (1.2 + 3.8 * tailLen), endY, L.bandR(Math.max(endY, L.y0)) + 1.4];
    const d = sub(b, a), Ln = norm(d);
    return { a, dn: mul(d, 1 / Ln), Ln };
  });
  const fn = (x, y, z) => {
    let out = 0;
    const rho = Math.hypot(x, z);
    if (y > L.ribY && y < L.ribY + bh && Math.abs(rho - L.bandR(y)) < 0.75) out = main;
    if (Math.abs(x) < ks && Math.abs(y - ky) < ks && Math.abs(z - kz) < 1.3) out = dark;
    if (big > 0) {
      for (const sd of [-1, 1]) {
        const cx = kx + sd * 6.4 * big, cy = ky + 2.0 * big;
        const e = ((x - cx) / (6.0 * big)) ** 2 + ((y - cy) / (3.8 * big)) ** 2;
        const zc = kz - 0.3 - 0.28 * Math.abs(x - kx);
        if ((big < 1.2 ? e > 0.42 : e > 0.55) && e < 1.0 && Math.abs(z - zc) < 1.4 && sd * (x - kx) > 1.2) out = main;
      }
    }
    for (const { a, dn, Ln } of tails) {
      const px = x - a[0], py = y - a[1], pz = z - a[2];
      const t = (px * dn[0] + py * dn[1] + pz * dn[2]) / Ln;
      if (t <= 0 || t >= 1) continue;
      const perp = Math.abs(px * dn[1] - py * dn[0]);
      const qz = pz - t * Ln * dn[2];
      const notch = t > 0.86 && perp < ((t - 0.86) / 0.14) * 1.6;
      if (perp < 1.6 && Math.abs(qz) < 0.7 && !notch) out = main;
    }
    return out;
  };
  return [fn, knot];
}

function domeSlots(R, spacing = 12.5) {
  const slots = [[0.0, 0.0, 0]];
  const step = (spacing / R) * (180 / Math.PI);
  const nRings = Math.max(2, Math.ceil(96.0 / step - 0.3));
  for (let ri = 1; ri <= nRings; ri++) {
    const p = (96.0 * ri) / nRings;
    const cnt = Math.max(3, Math.round((TAU * R * Math.sin(rad(p))) / spacing));
    const off = 0.5 * (ri % 2);
    for (let j = 0; j < cnt; j++) slots.push([p, ((j + off) * 360.0) / cnt + ri * 17.0, ri]);
  }
  return [slots, nRings];
}

// ---------------------------------------------------------------- the bouquet
function buildBouquet(design) {
  const D = copyDesign(design || DEFAULT_DESIGN);
  const pal = new Palette();
  P = pal.index;
  const R = SIZES[D.size] || 24.0;
  const L = new Layout(R, D.wrap_style);
  const inten = +D.intensity;

  const rampNames = (kind, cname) =>
    colorRamp(FLOWER_COLORS[cname], inten).map((rgb, i) => {
      const t = ["core", "in", "mid", "out", "tip"][i];
      const name = `${kind}:${cname}:${t}`;
      pal.add(name, rgb, t !== "tip" && (kind === "Roses" || kind === "Tulips"));
      return name;
    });
  const ramps = {};
  for (const kind of D.kinds) {
    const cname = D.colors[kind] || FLOWER_KINDS[kind][0];
    ramps[kind] = (cname === MIXED ? MIXED_SET : [cname]).map((c) => rampNames(kind, c));
  }
  const wc = WRAP_COLORS[D.wrap_color] || WRAP_COLORS.Cream;
  const lum = (0.3 * wc[0] + 0.59 * wc[1] + 0.11 * wc[2]) / 255;
  let alt;
  if (D.wrap_texture === "Two-tone") alt = lum < 0.8 ? mix(wc, [255, 255, 255], 0.45) : mix(wc, [120, 80, 90], 0.18);
  else alt = lum < 0.55 ? mix(wc, [255, 255, 255], 0.66) : mix(wc, [70, 40, 50], 0.42);
  pal.add("wr_main", wc);
  pal.add("wr_alt", alt);
  pal.add("wr_lining", mix(wc, [60, 40, 50], 0.22));
  const bc = BOW_COLORS[D.bow_color] || BOW_COLORS.Rose;
  pal.add("ribbon", bc, false);
  pal.add("ribbon_d", mix(bc, [20, 10, 15], 0.22), false);

  const ext = Math.trunc(R + 20);
  const g = new VoxelGrid([-ext, -4, -ext], [ext, Math.trunc(L.C[1] + R + 16), ext]);
  const r = rng(7);
  const C = L.C;

  g.paintWorld([-ext, -4, -ext], [ext, L.y1 + 16, ext], wrapperFn(L, D.wrap_texture));

  const heads = [];
  const kinds = D.kinds.length ? D.kinds : ["Roses"];
  const [slots, nRings] = domeSlots(R);
  const baseScale = { 13: 0.86, 18: 0.95 }[R] || 1.0;
  slots.forEach(([polar, az, ring], si) => {
    const kind = si === 0 ? kinds[0] : kinds[(si + ring) % kinds.length];
    const variants = ramps[kind];
    const colors = variants[(si + 2 * ring) % variants.length];
    let size = FLOWER_KINDS[kind][1] * baseScale;
    if (si === 0) size *= kind === "Roses" ? 1.15 : 1.05;
    else if (ring === nRings) size *= 0.84;
    const axis = dirFromAngles(polar, az);
    const depth = { Roses: 0.0, Blossoms: 0.5, Tulips: -1.5, Daisies: 0.8, Lavender: -1.0 }[kind];
    const pos = add(C, mul(axis, R + depth - (ring === nRings ? 1.5 : 0.0)));
    const M = matmul3(frameFromUp(axis), rotY(si * 1.3));
    const [fn, rr] = FLOWER_FNS[kind](size, colors, si * 0.9);
    g.paint(pos, M, rr, fn);
    heads.push([sub(pos, mul(axis, 3.0 * size)), axis]);
  });

  if (kinds.includes("Roses")) {
    for (let i = 0; i < 4; i++) {
      const axis = dirFromAngles(18 + 0.2 * R, 36 + i * 90);
      const pos = add(C, mul(axis, R + 5.5));
      const [fn, rr] = budFn(0.85, ramps.Roses[i % ramps.Roses.length]);
      g.paint(pos, frameFromUp(axis), rr, fn);
      heads.push([pos, axis]);
    }
  }

  if (D.babys_breath) {
    for (let ri = 1; ri <= nRings; ri++) {
      const p = (96.0 * (ri - 0.5)) / nRings;
      const cnt = Math.max(3, Math.round((TAU * R * Math.sin(rad(p))) / 16));
      for (let j = 0; j < cnt; j++) {
        const axis = dirFromAngles(p, ((j + 0.25) * 360) / cnt + ri * 31);
        const base = add(C, mul(axis, R + 1.2));
        for (let k = 0; k < 12; k++) {
          const dir = unit(add([r.normal(), r.normal(), r.normal()], mul(axis, 1.6)));
          g.setPoint(add(base, mul(dir, r.uniform(0.5, 3.0))), P.white);
        }
      }
    }
  }

  // stems: each flower has its own stem, gathered at the ribbon tie
  const tieY = L.ribY + 2.0, bottomY = L.y0 - 5.0;
  heads.forEach(([pos], i) => {
    const ang = Math.atan2(pos[2], pos[0]) + 0.13 * (i % 3);
    const ring = 0.7 + 1.5 * fmod(i * 0.618, 1.0);
    const tie = [ring * Math.cos(ang), tieY, ring * Math.sin(ang)];
    const mid = add(add(tie, [0, (pos[1] - tieY) * 0.35, 0]), mul([pos[0], 0, pos[2]], 0.18));
    const foot = [tie[0] * 1.35, bottomY, tie[2] * 1.35];
    for (const [a, b] of [[pos, mid], [mid, tie], [tie, foot]]) {
      const [fn, rr] = capsuleFn(sub(b, a), 0.62, "stem");
      g.paint(a, I3, rr, fn, true);
    }
  });

  // leaves tucked between the flowers
  const leafAt = (centre, axisOut, azDeg, lift, len, wid, curl) => {
    const az = rad(azDeg);
    const side = [-Math.sin(az), 0, Math.cos(az)];
    const u = unit(add(axisOut, [0, lift, 0]));
    let nrm = unit(cross(side, u));
    if (nrm[1] < 0) nrm = mul(nrm, -1);
    const [fn, rr] = leafFn(len, wid, curl);
    g.paint(centre, cols3(u, nrm, side), rr, fn, true);
  };
  for (let ri = 1; ri <= nRings; ri++) {
    const p = (96.0 * (ri - 0.5)) / nRings;
    const cnt = Math.max(3, Math.round((TAU * R * Math.sin(rad(p))) / 13));
    for (let j = 0; j < cnt; j++) {
      const azD = ((j + 0.5) * 360) / cnt + ri * 23;
      const axis = dirFromAngles(p, azD);
      leafAt(add(C, mul(axis, R - 4.5)), mul(axis, 0.8), azD, 0.45, 8.5, 2.6, -0.2);
    }
  }
  const nCollar = Math.max(8, Math.round((12 * R) / 24));
  for (let k = 0; k < nCollar; k++) {
    const azD = (k * 360) / nCollar + 8, az = rad(azD);
    const out = [Math.cos(az), 0, Math.sin(az)];
    leafAt(add([0, L.y1 + 5, 0], mul(out, 0.62 * R)), mul(out, 0.92), azD, 0.3,
      (k % 2 ? 13 : 11) * Math.min(1.0, R / 20), 3.7, -0.22);
  }
  const nExtra = Math.max(4, Math.trunc(R / 3));
  for (let k = 0; k < nExtra; k++) {
    const azD = (k * 360) / nExtra + 23;
    const axis = dirFromAngles(40 + (k % 2) * 25, azD);
    leafAt(add(C, mul(axis, R - 3)), axis, azD, 0.3, 9, 2.8, -0.18);
  }

  const [rfn, knot] = ribbonFn(L, D.bow_style);
  g.paintWorld([-ext, -4, -ext], [ext, L.y1 + 10, ext], rfn);
  return { g, knot, pal };
}

// ---------------------------------------------------------------- the tag
function buildTag(knot, text) {
  P = STATIC.index;
  const clean = cleanName(text) || " ";
  const lines = wrapText(clean);
  const lineGlyphs = lines.map((ln) => (ln.length ? [...ln].map((ch) => PIXEL_FONT[ch]) : [PIXEL_FONT[" "]]));
  const lineW = lineGlyphs.map((gl) => gl.reduce((s, g) => s + g[0].length, 0) + gl.length - 1);
  const textW = Math.max(...lineW);
  const nLines = lines.length;
  const textH = 5 * nLines + 2 * (nLines - 1);
  const pad = 2;
  const W = Math.max(textW + 2 * pad + 2, 11);
  const H = textH + 2 * pad + 2;
  const px = Math.min(TAG_PIXEL, TAG_MAX_WIDTH / W);
  const topY = knot[1] - 6.8, zc = knot[2] + 1.6;
  const ox = (-W * px) / 2, oy = topY - H * px, oz = zc;
  const loY = Math.floor((oy - 0.5) / px);
  const gx0 = Math.floor(ox / px) - 2, gy0 = loY - 2, gz0 = Math.floor(oz / px) - 3;
  const spanY = Math.ceil((knot[1] - oy) / px) + 8;
  const t = new VoxelGrid([gx0, gy0, gz0], [gx0 + W + 6, gy0 + spanY, gz0 + 10], px);
  const put = (ix, iy, iz, color) => t.setPoint([ix + 0.5, iy + 0.5, iz + 0.5], P[color]);
  const bx = Math.floor(ox / px), by = Math.floor(oy / px), bz = Math.floor(oz / px);
  for (let i = 0; i < W; i++) {
    for (let j = 0; j < H; j++) {
      if ((i === 0 || i === W - 1) && (j === 0 || j === H - 1)) continue;
      let frame = i <= 1 || i >= W - 2 || j <= 1 || j >= H - 2;
      frame = frame && !((i === 1 || i === W - 2) && (j === 1 || j === H - 2));
      for (const k of [0, 1]) put(bx + i, by + j, bz + k, frame ? "tag_border" : "tag_plate");
      if (frame) put(bx + i, by + j, bz + 2, "tag_border");
    }
  }
  lineGlyphs.forEach((gl, li) => {
    let cx = bx + Math.floor((W - lineW[li]) / 2);
    const baseY = by + pad + 1 + (nLines - 1 - li) * 7;
    for (const g of gl) {
      g.forEach((row, rr) => {
        for (let c = 0; c < row.length; c++) if (row[c] === "#") put(cx + c, baseY + (4 - rr), bz + 2, "tag_text");
      });
      cx += g[0].length + 1;
    }
  });
  const ex = bx + Math.floor(W / 2);
  for (const [dx, dy] of [[-1, 0], [1, 0], [-1, 1], [1, 1], [0, 2], [-1, 2], [1, 2], [0, 0]]) put(ex + dx, by + H + dy, bz + 1, "tag_gold");
  const a = [ex + 0.5, by + H + 2.5, bz + 1.5];
  const b = [knot[0] / px, (knot[1] - 1.6) / px, (knot[2] + 1.0) / px];
  const n = Math.trunc(norm(sub(b, a)) * 2) + 2;
  for (let i = 0; i < n; i++) t.setPoint(add(a, mul(sub(b, a), i / (n - 1))), P.tag_string);
  const center = [0.0, oy + (H * px) / 2, zc + px];
  return { grid: t, center, px, text: clean, pivot: mul(b, px), size: [W * px, H * px] };
}

// ---------------------------------------------------------------- meshing
function hash01(i) {
  let h = Math.imul(i ^ 0x9e3779b9, 0x85ebca6b);
  h ^= h >>> 13;
  h = Math.imul(h, 0xc2b2ae35);
  h ^= h >>> 16;
  return (h >>> 0) / 4294967296;
}

function meshGrid(grid, allowStuds, pal) {
  const { lin, stud } = (pal || STATIC).arrays();
  const { nx, ny, nz, data, scale: s, lo, origin } = grid;
  const at = (x, y, z) => (x < 0 || y < 0 || z < 0 || x >= nx || y >= ny || z >= nz ? 0 : data[(x * ny + y) * nz + z]);
  // brick ids: pair same-colour neighbours into 1x2 bricks (running bond)
  const ids = new Int32Array(nx * ny * nz);
  for (let i = 0; i < ids.length; i++) ids[i] = data[i] ? i : -1;
  for (let x = 0; x < nx - 1; x += 2)
    for (let y = 0; y < ny; y += 2)
      for (let z = 0; z < nz; z++) {
        const i = (x * ny + y) * nz + z, j = ((x + 1) * ny + y) * nz + z;
        if (data[i] && data[i] === data[j]) ids[j] = ids[i];
      }
  for (let x = 0; x < nx; x++)
    for (let y = 1; y < ny; y += 2)
      for (let z = 0; z < nz - 1; z += 2) {
        const i = (x * ny + y) * nz + z;
        if (data[i] && data[i] === data[i + 1]) ids[i + 1] = ids[i];
      }
  const idAt = (x, y, z) => (x < 0 || y < 0 || z < 0 || x >= nx || y >= ny || z >= nz ? -1 : ids[(x * ny + y) * nz + z]);

  // count faces
  let nFaces = 0, nStuds = 0;
  for (let x = 0; x < nx; x++)
    for (let y = 0; y < ny; y++)
      for (let z = 0; z < nz; z++) {
        const c = data[(x * ny + y) * nz + z];
        if (!c) continue;
        if (!at(x - 1, y, z)) nFaces++;
        if (!at(x + 1, y, z)) nFaces++;
        if (!at(x, y - 1, z)) nFaces++;
        if (!at(x, y + 1, z)) { nFaces++; if (allowStuds && stud[c]) nStuds++; }
        if (!at(x, y, z - 1)) nFaces++;
        if (!at(x, y, z + 1)) nFaces++;
      }
  const V = new Float32Array(nFaces * 4 * 16);
  const Ix = new Uint32Array(nFaces * 6);
  const S = new Float32Array(nStuds * 6);
  let f = 0, si = 0;
  const E = [[1, 0, 0], [0, 1, 0], [0, 0, 1]];
  const corners = [[0, 0], [1, 0], [1, 1], [0, 1]];
  const p = [0, 0, 0], q = [0, 0, 0];
  for (let x = 0; x < nx; x++)
    for (let y = 0; y < ny; y++)
      for (let z = 0; z < nz; z++) {
        const ci = (x * ny + y) * nz + z;
        const c = data[ci];
        if (!c) continue;
        const cell = [x, y, z];
        const cid = ids[ci];
        const jit = 0.93 + 0.12 * hash01(cid);
        const cr = lin[c * 3] * jit, cg = lin[c * 3 + 1] * jit, cb_ = lin[c * 3 + 2] * jit;
        for (let a = 0; a < 3; a++) {
          const b = (a + 1) % 3, cc = (a + 2) % 3;
          for (const sg of [-1, 1]) {
            const Lx = x + (a === 0 ? sg : 0), Ly = y + (a === 1 ? sg : 0), Lz = z + (a === 2 ? sg : 0);
            if (at(Lx, Ly, Lz)) continue;
            const eb = E[b], ec = E[cc];
            const ao = [0, 0, 0, 0];
            const vb = f * 64;
            for (let k = 0; k < 4; k++) {
              const [cbk, cck] = corners[k];
              const ob = 2 * cbk - 1, oc = 2 * cck - 1;
              const s1 = at(Lx + ob * eb[0], Ly + ob * eb[1], Lz + ob * eb[2]) ? 1 : 0;
              const s2 = at(Lx + oc * ec[0], Ly + oc * ec[1], Lz + oc * ec[2]) ? 1 : 0;
              const s3 = at(Lx + ob * eb[0] + oc * ec[0], Ly + ob * eb[1] + oc * ec[1], Lz + ob * eb[2] + oc * ec[2]) ? 1 : 0;
              ao[k] = (s1 + s2 === 2 ? 0 : 3 - (s1 + s2 + s3)) / 3;
              for (let i = 0; i < 3; i++) {
                p[i] = cell[i] + (sg > 0 && i === a ? 1 : 0) + cbk * eb[i] + cck * ec[i];
                q[i] = (p[i] + lo[i]) * s + origin[i];
              }
              const o = vb + k * 16;
              V[o] = q[0]; V[o + 1] = q[1]; V[o + 2] = q[2];
              V[o + 3] = a === 0 ? sg : 0; V[o + 4] = a === 1 ? sg : 0; V[o + 5] = a === 2 ? sg : 0;
              V[o + 6] = cr; V[o + 7] = cg; V[o + 8] = cb_;
              V[o + 9] = ao[k];
              V[o + 10] = cbk; V[o + 11] = cck;
            }
            const seams = [
              idAt(x - eb[0], y - eb[1], z - eb[2]) !== cid, idAt(x + eb[0], y + eb[1], z + eb[2]) !== cid,
              idAt(x - ec[0], y - ec[1], z - ec[2]) !== cid, idAt(x + ec[0], y + ec[1], z + ec[2]) !== cid,
            ];
            for (let k = 0; k < 4; k++) for (let m = 0; m < 4; m++) V[vb + k * 16 + 12 + m] = seams[m] ? 1 : 0;
            const q0 = f * 4, io = f * 6;
            if (ao[0] + ao[2] < ao[1] + ao[3]) {
              Ix[io] = q0 + 1; Ix[io + 1] = q0 + 2; Ix[io + 2] = q0 + 3;
              Ix[io + 3] = q0 + 1; Ix[io + 4] = q0 + 3; Ix[io + 5] = q0;
            } else {
              Ix[io] = q0; Ix[io + 1] = q0 + 1; Ix[io + 2] = q0 + 2;
              Ix[io + 3] = q0; Ix[io + 4] = q0 + 2; Ix[io + 5] = q0 + 3;
            }
            f++;
            if (allowStuds && a === 1 && sg === 1 && stud[c]) {
              const o = si * 6;
              S[o] = (x + 0.5 + lo[0]) * s + origin[0];
              S[o + 1] = (y + 1.0 + lo[1]) * s + origin[1];
              S[o + 2] = (z + 0.5 + lo[2]) * s + origin[2];
              S[o + 3] = cr; S[o + 4] = cg; S[o + 5] = cb_;
              si++;
            }
          }
        }
      }
  return { V, I: Ix, S, nStuds, scale: s };
}

export function studMesh(radius = 0.3, height = 0.2, sides = 8) {
  const v = [];
  for (let i = 0; i < sides; i++) {
    const a0 = (TAU * (i + 0.5)) / sides, a1 = (TAU * (i + 1.5)) / sides, am = (a0 + a1) / 2;
    const n = [Math.cos(am), 0, Math.sin(am)];
    const p00 = [radius * Math.cos(a0), 0, radius * Math.sin(a0)];
    const p01 = [radius * Math.cos(a1), 0, radius * Math.sin(a1)];
    const p10 = [p00[0], height, p00[2]], p11 = [p01[0], height, p01[2]];
    for (const p of [p00, p01, p11, p00, p11, p10]) v.push(...p, ...n);
    v.push(0, height, 0, 0, 1, 0, ...p10, 0, 1, 0, ...p11, 0, 1, 0);
  }
  return new Float32Array(v);
}

// ---------------------------------------------------------------- scenes
export function buildScene(design) {
  const t0 = performance.now();
  const { g, knot, pal } = buildBouquet(design);
  const mesh = meshGrid(g, true, pal);
  const { nx, ny, nz, data, lo } = g;
  let mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9];
  for (let x = 0; x < nx; x++)
    for (let y = 0; y < ny; y++)
      for (let z = 0; z < nz; z++)
        if (data[(x * ny + y) * nz + z]) {
          const c = [x + lo[0], y + lo[1], z + lo[2]];
          for (let i = 0; i < 3; i++) { if (c[i] < mn[i]) mn[i] = c[i]; if (c[i] + 1 > mx[i]) mx[i] = c[i] + 1; }
        }
  const center = [0, 1, 2].map((i) => (mn[i] + mx[i]) / 2);
  let width = 0;
  for (let x = 0; x < nx; x++)
    for (let y = 0; y < ny; y++)
      for (let z = 0; z < nz; z++)
        if (data[(x * ny + y) * nz + z]) {
          const d = Math.hypot(x + lo[0] + 0.5 - center[0], z + lo[2] + 0.5 - center[2]);
          if (d > width) width = d;
        }
  const height = mx[1] - mn[1];
  const radius = norm(sub(mx, mn)) / 2;
  const frameH = Math.max(height, FRAME_MIN_HEIGHT);
  const camDist = frameH / FILL_FRACTION / 2 / Math.tan(rad(CAMERA_FOV_DEG) / 2);
  return {
    mesh, knot, center, radius, camDist, height: frameH, width: 2 * width,
    ms: performance.now() - t0,
  };
}

export function makeTag(scene, text) {
  const tg = buildTag(scene.knot, text);
  const mesh = meshGrid(tg.grid, false, STATIC);
  return {
    mesh, center: sub(tg.center, scene.center), text: tg.text, pivot: tg.pivot, size: tg.size,
  };
}
