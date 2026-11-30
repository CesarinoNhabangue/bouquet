// Pixel-art drawing for the interface (same block language as the bouquet)
import {
  PIXEL_FONT, FLOWER_COLORS, FLOWER_KINDS, MIXED, MIXED_SET, WRAP_COLORS, BOW_COLORS, colorRamp, mix,
} from "./geometry.js";

export const UI = {
  text: [246, 234, 238], dim: [176, 152, 162], accent: [240, 150, 176],
};

// letters: a-e flower ramp, G/g greens, Y/y golden centre, W white, F flower,
// P/p wrapping, R/r ribbon, k knot, s grey, # text colour
export const PIX_ICONS = {
  Roses: ["...cddddc...", "..cdccccdc..", ".cdcbbbbcdc.", ".dcbaaaabcd.", ".dcbabbabcd.", ".dcbaaaabcd.", ".cdcbbbbcdc.", "..cdccccdc..", "...cddddc...", ".gg..GG..gg.", "..gggGGggg..", ".....GG....."],
  Blossoms: ["....cddc....", "...cddddc...", ".cdc.dd.cdc.", "cdddcYYcdddc", "cddcYyyYcddc", ".ccdcYYcdcc.", "..cddccddc..", ".cddc..cddc.", ".cdc....cdc.", "..c..GG..c..", ".....GG.....", ".....GG....."],
  Tulips: ["...d.dd.d...", "..dcdccdcd..", "..dccbbccd..", "..dcbbbbcd..", "..dcbbbbcd..", "...dccccd...", "....dddd....", ".....GG.....", "..gg.GG.....", "...ggGG.gg..", ".....GGgg...", ".....GG....."],
  Daisies: [".....ee.....", "..ee.ee.ee..", "..eee..eee..", "...e.YY.e...", "eee.YyyY.eee", "eee.YyyY.eee", "...e.YY.e...", "..eee..eee..", "..ee.ee.ee..", ".....ee.....", ".....GG.....", ".....GG....."],
  Lavender: ["....e...e...", "...dd..dd...", "....c...c...", "...dd..dd.e.", "....c...c.dd", "...dd..dd..c", "....c...c.dd", "...dd..dd..c", "....G...G..G", "....G..G..G.", ".....G.G.G..", "......GGG..."],
  "Baby's breath": ["..W..W...W..", ".WWW.W..WWW.", "..W.WWW..W..", "....GW.W....", "..W..G.WWW..", ".WWW.G..G...", "..W..G.G....", "...G.GG.....", "....GG......", ".....G......", ".....G......", ".....G......"],
  None: ["..FFFFFFFF..", ".FFFFFFFFFF.", ".FFFFFFFFFF.", "..FFFFFFFF..", "...GGGGGG...", "....GGGG....", "....GGGG....", "....RRRR....", "....GGGG....", "....GGGG....", "....GGGG....", "............"],
  Paper: ["..FFFFFFFF..", ".PFFFFFFFFP.", ".PPFFFFFFPP.", ".PPPpPPpPPP.", "..PPpPPpPP..", "..PPPpPPPP..", "...PPpPPP...", "...RRRRRR...", "....PPpP....", ".....PP.....", ".....GG.....", "............"],
  Cone: ["..FFFFFFFPP.", ".FFFFFFFPPP.", "PPFFFFFFPPP.", ".PPPPPPPPPP.", ".PPPPPPPPP..", "..PPPPPPPP..", "..PPPPPPP...", "...RRRRRR...", "...PPPPPP...", "....PPPP....", ".....GG.....", "............"],
  Ruffle: ["..FFFFFFFF..", "PpFFFFFFFFpP", "pPPFFFFFFPPp", "PpPpPpPpPpPp", ".PPPPPPPPPP.", "..PPPPPPPP..", "...PPPPPP...", "...RRRRRR...", "....PPPP....", ".....PP.....", ".....GG.....", "............"],
  "bow:None": ["............", "....ssss....", "..ss....ss..", ".s......s.s.", ".s.....s..s.", "s.....s....s", "s....s.....s", ".s..s.....s.", ".s.s......s.", "..ss....ss..", "....ssss....", "............"],
  "bow:Band": ["............", "............", "............", "............", "RRRRRkkRRRRR", "rrrrrkkrrrrr", "RRRRRkkRRRRR", ".....RR.....", "....R..R....", "...R....R...", "............", "............"],
  "bow:Bow": ["............", "............", ".RRR....RRR.", "RrrrR..RrrrR", "Rr..RkkR..rR", "Rr..RkkR..rR", "RrrrR..RrrrR", ".RRRR..RRRR.", "....R..R....", "...R....R...", "..R......R..", "............"],
  "bow:Grand": ["RRRR....RRRR", "RrrrR..RrrrR", "Rr..RRRR..rR", "Rr...kk...rR", "Rr...kk...rR", "Rr..RRRR..rR", "RrrrR..RrrrR", "RRRR.RR.RRRR", "....R..R....", "...R....R...", "..R......R..", ".R........R."],
  "tab:Presets": ["..cc....dd..", ".cddc..dccd.", ".cddc..dccd.", "..cc.ee.dd..", "....eYYe....", "....eYYe....", ".....ee.....", "...g.GG.g...", "....gGGg....", ".....GG.....", "....RRRR....", ".....GG....."],
  "tab:Flowers": ["...cddddc...", "..cdbbbbdc..", ".cdbaaaabdc.", ".dbaabbaabd.", ".dbaaaaaabd.", ".cdbbaabbdc.", "..cdbbbbdc..", "...cddddc...", ".....GG.....", "..ggGGG.....", "....GGGgg...", ".....GG....."],
  close: ["#.....#", ".#...#.", "..#.#..", "...#...", "..#.#..", ".#...#.", "#.....#"],
};
PIX_ICONS["tab:Wrapping"] = PIX_ICONS.Paper;
PIX_ICONS["tab:Bow"] = PIX_ICONS["bow:Bow"];

export const BAR_ICONS = {
  pause: [".........", ".##...##.", ".##...##.", ".##...##.", ".##...##.", ".##...##.", ".##...##.", ".##...##.", "........."],
  play: ["..#......", "..##.....", "..###....", "..####...", "..#####..", "..####...", "..###....", "..##.....", "..#......"],
  minus: [".........", ".........", ".........", ".........", ".#######.", ".........", ".........", ".........", "........."],
  plus: [".........", "....#....", "....#....", "....#....", ".#######.", "....#....", "....#....", "....#....", "........."],
  reverse: ["..####.#.", ".#....##.", "#....###.", "#........", "#........", "#........", ".#....#..", "..####...", "........."],
  palette: ["...###...", "..#####..", ".##.#.##.", ".#######.", "..#####..", "...###...", "....#....", "..#.#.#..", "...###..."],
  pencil: ["......##.", ".....###.", "....###..", "...###...", "..###....", ".###.....", ".##......", "#........", "........."],
  zoom: [".####....", "#....#...", "#....#...", "#....#...", "#....#...", ".####....", ".....##..", "......##.", ".......##"],
  full: ["###...###", "#.......#", "#.......#", ".........", ".........", ".........", "#.......#", "#.......#", "###...###"],
  help: PIXEL_FONT["?"].map((r) => r),
};

const rgb = (c, a = 1) => `rgba(${c[0] | 0},${c[1] | 0},${c[2] | 0},${a})`;

/** Draw a bitmap as bevelled bricks into a new <canvas> (crisp on any screen). */
export function pixCanvas(rows, colors, cell, alpha = 1) {
  const dpr = Math.min(window.devicePixelRatio || 1, 3);
  const h = rows.length, w = Math.max(...rows.map((r) => r.length));
  const cv = document.createElement("canvas");
  const c = Math.max(1, Math.round(cell * dpr));
  cv.width = w * c;
  cv.height = h * c;
  cv.style.width = `${(w * c) / dpr}px`;
  cv.style.height = `${(h * c) / dpr}px`;
  const g = cv.getContext("2d");
  const edge = Math.max(1, Math.round(dpr));
  rows.forEach((row, y) => {
    [...row].forEach((ch, x) => {
      const col = colors[ch];
      if (!col) return;
      const X = x * c, Y = y * c;
      g.fillStyle = rgb(col, alpha);
      g.fillRect(X, Y, c, c);
      if (cell >= 3) {
        g.fillStyle = rgb(col.map((v) => v + (255 - v) * 0.35), alpha);
        g.fillRect(X, Y, c, edge);
        g.fillRect(X, Y, edge, c);
        g.fillStyle = rgb(col.map((v) => v * 0.68), alpha);
        g.fillRect(X, Y + c - edge, c, edge);
        g.fillRect(X + c - edge, Y, edge, c);
      }
    });
  });
  return cv;
}

/** Blocky text in the 5-row pixel font, with a drop shadow. */
export function pixelText(text, cell, color, shadow = true) {
  const glyphs = [...text.toUpperCase()].map((ch) => PIXEL_FONT[ch] || PIXEL_FONT[" "]);
  const rows = ["", "", "", "", ""];
  glyphs.forEach((g, i) => { for (let r = 0; r < 5; r++) rows[r] += g[r] + (i < glyphs.length - 1 ? "." : ""); });
  if (!shadow) return pixCanvas(rows, { "#": color }, cell);
  const off = ["", ...rows].map((r) => "." + r);
  // shadow layer: shift by one cell down-right
  const w = rows[0].length + 1;
  const merged = [];
  for (let y = 0; y < 6; y++) {
    let line = "";
    for (let x = 0; x < w; x++) {
      const top = y < 5 && x < rows[0].length && rows[y][x] === "#";
      const sh = off[y] && off[y][x] === "#";
      line += top ? "#" : sh ? "s" : ".";
    }
    merged.push(line);
  }
  return pixCanvas(merged, { "#": color, s: color.map((v) => v * 0.35) }, cell);
}

/** Colour map for a pixel icon, using the user's current choices. */
export function iconColors(cname, inten, wrap, bow, flower) {
  const base = FLOWER_COLORS[cname === MIXED ? "Dusty pink" : cname] || [220, 130, 150];
  let [core, cIn, mid, out, tip] = colorRamp(base, inten);
  if (cname === MIXED) {
    out = colorRamp(FLOWER_COLORS.Blush, inten)[2];
    core = colorRamp(FLOWER_COLORS["Deep rose"], inten)[1];
  }
  const wc = wrap || WRAP_COLORS.Blush, bc = bow || BOW_COLORS.Rose;
  return {
    a: core, b: cIn, c: mid, d: out, e: tip, G: [84, 138, 78], g: [128, 172, 104],
    Y: [246, 196, 48], y: [204, 140, 30], W: [250, 248, 240], F: flower || [232, 120, 150],
    P: wc, p: wc.map((v) => v * 0.78), R: bc, r: bc.map((v) => v * 0.8), k: bc.map((v) => v * 0.6),
    s: [130, 112, 120], "#": UI.text,
  };
}

/** A little pixel-art bouquet drawn from a design's own flowers and colours. */
export function presetIcon(D) {
  const Wd = 16, Ht = 19;
  const grid = Array.from({ length: Ht }, () => new Array(Wd).fill(null));
  const inten = D.intensity;
  const green = [78, 134, 74], green2 = [122, 168, 98];
  const put = (x, y, c) => { if (x >= 0 && x < Wd && y >= 0 && y < Ht && c) grid[y][x] = c; };
  for (let y = 0; y < 10; y++)
    for (let x = 0; x < Wd; x++)
      if ((x - 7.5) ** 2 / 7.6 ** 2 + (y - 5.2) ** 2 / 5.2 ** 2 < 1) put(x, y, (x + y) % 3 ? green : green2);
  const blobs = [[7, 1], [3, 3], [11, 3], [7, 4], [1, 6], [5, 6], [10, 6], [14, 6], [3, 8], [8, 8], [12, 8]];
  const kinds = D.kinds.length ? D.kinds : ["Roses"];
  blobs.forEach(([bx, by], i) => {
    const kind = kinds[i % kinds.length];
    let cname = D.colors[kind] || FLOWER_KINDS[kind][0];
    if (cname === MIXED) cname = MIXED_SET[i % 3];
    const [core, cIn, mid, out, tip] = colorRamp(FLOWER_COLORS[cname], inten);
    if (kind === "Lavender") {
      for (const dy of [-1, 0, 1]) put(bx, by + dy, dy ? mid : cIn);
      put(bx, by - 2, tip);
      return;
    }
    for (const [dx, dy] of [[0, -1], [-1, 0], [1, 0], [0, 1], [-1, -1], [1, -1], [-1, 1], [1, 1]]) {
      const corner = dx !== 0 && dy !== 0;
      if (corner && (kind === "Daisies" || kind === "Tulips")) {
        if (kind === "Tulips" && dy < 0) put(bx + dx, by + dy, out);
        continue;
      }
      put(bx + dx, by + dy, dx === -1 && dy === -1 ? tip : corner ? out : mid);
    }
    put(bx, by, { Daisies: [246, 196, 48], Blossoms: [212, 196, 120] }[kind] || core);
  });
  const style = D.wrap_style;
  const wc = WRAP_COLORS[D.wrap_color] || WRAP_COLORS.Cream;
  const alt = wc[0] + wc[1] + wc[2] < 400 ? mix(wc, [255, 255, 255], 0.55) : mix(wc, [70, 40, 50], 0.35);
  if (style === "None") {
    for (let y = 9; y < 18; y++) {
      const hw = Math.max(1, Math.round(5.5 - (y - 9) * 0.55));
      for (let x = 8 - hw; x < 8 + hw; x++) put(x, y, (x + y) % 2 ? green : green2);
    }
  } else {
    for (let y = 8; y < 17; y++) {
      const hw = 7.6 - (y - 8) * 0.72;
      for (let x = 0; x < Wd; x++) {
        if (Math.abs(x - 7.5) > hw) continue;
        const tx = D.wrap_texture;
        const pat = (tx === "Stripes" && x % 2 === 0) || (tx === "Dots" && (x + 2 * y) % 4 === 0) ||
          (tx === "Speckle" && (x * 7 + y * 13) % 9 === 0) || (tx === "Two-tone" && y < 10);
        put(x, y, pat ? alt : wc);
      }
    }
    if (style === "Paper") for (const x of [1, 5, 10, 14]) { put(x, 7, wc); put(x, 6, wc); }
    else if (style === "Ruffle") for (let x = 0; x < Wd; x += 2) put(x, 7, wc);
    else if (style === "Cone") for (let x = 11; x < Wd; x++) { put(x, 6, wc); put(x, 7, wc); }
    put(7, 17, green); put(8, 17, green);
  }
  put(7, 18, green); put(8, 18, green2);
  if (D.bow_style !== "None") {
    const bc = BOW_COLORS[D.bow_color] || BOW_COLORS.Rose, dk = bc.map((v) => v * 0.75);
    const ry = 13;
    for (let x = 0; x < Wd; x++) if (grid[ry][x]) put(x, ry, bc);
    if (D.bow_style === "Bow" || D.bow_style === "Grand") {
      const loop = D.bow_style === "Bow" ? 3 : 4;
      for (let dx = 1; dx <= loop; dx++) { put(7 - dx, ry - 1, bc); put(8 + dx, ry - 1, bc); put(7 - dx, ry + 1, dk); put(8 + dx, ry + 1, dk); }
      put(7 - loop - 1, ry, bc); put(8 + loop + 1, ry, bc);
    }
    put(6, ry + 2, bc); put(9, ry + 2, bc); put(5, ry + 3, bc); put(10, ry + 3, bc);
  }
  const keys = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz";
  const cmap = new Map(), colors = {};
  const rows = grid.map((row) => row.map((c) => {
    if (!c) return ".";
    const k = c.map((v) => v | 0).join(",");
    if (!cmap.has(k)) { const ch = keys[cmap.size % keys.length]; cmap.set(k, ch); colors[ch] = c; }
    return cmap.get(k);
  }).join(""));
  return [rows, colors];
}

/** A favicon made of the rose pixel icon. */
export function faviconURL() {
  const cv = pixCanvas(PIX_ICONS.Roses, iconColors(MIXED, 0.5), 4);
  return cv.toDataURL("image/png");
}
