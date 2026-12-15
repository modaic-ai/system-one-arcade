function asset(file, ext = "png") {
  const img = new Image();
  img.src = file + "." + ext;
  return img;
}
const group = (key, count) =>
  Array.from({ length: count }, (_, i) => asset(key + i));
const faces = group("portraits", 14),
  fort = group("fort", 4),
  hud = group("hud", 4);
const parts = group("parts", 4),
  ammo = group("ammo", 9);
const [wood, stream, meadow] = ["wood", "stream", "meadow"].map((file) =>
  asset(file, "jpg"),
);
const portraits = {
  Knight: [0, 3],
  Giant: [1, 5],
  Archer: [2, 3],
  Zap: [3, 2],
  Musketeer: [4, 4],
  MiniPekka: [5, 4],
  Fireball: [6, 4],
  Arrows: [7, 3],
  HogRider: [8, 4],
  Cannon: [9, 3],
  IceGolemite: [10, 2],
  Skeletons: [11, 1],
  IceSpirits: [12, 1],
  Log: [13, 2],
};
const atlases = {
  Giant: ["giant", 116, 1100],
  HogRider: ["hog", 100, 455],
  Knight: ["knight", 81, 680],
  MiniPekka: ["mini", 82, 620],
  Archer: ["archer", 65, 560],
  Musketeer: ["gun", 86, 640],
  IceGolemite: ["golem", 94, 850],
  Skeleton: ["bones", 48, 490],
  IceSpirits: ["spirit", 54, 420],
  Cannon: ["turret", 92, 900],
};
const punch = asset("punch-anim"),
  gallop = asset("gallop-anim");
for (const spec of Object.values(atlases))
  spec[0] = asset(spec[0] + "Gen-anim");
const bursts = asset("bursts"),
  drop = asset("elixir-source");
const lettering = new FontFace("Battle", "url(lilita.ttf)");
document.fonts.add(lettering);
const loaded = Promise.all([
  lettering.load(),
  ...[
    bursts,
    drop,
    ...faces,
    ...fort,
    ...hud,
    ...parts,
    ...ammo,
    wood,
    stream,
    meadow,
    punch,
    gallop,
    ...Object.values(atlases).map((spec) => spec[0]),
  ].map((img) => img.decode()),
]);
const blue = "#55bfff",
  red = "#ff7860";
function box(x, y, w, h, r, fill, line, lw = 3) {
  ctx.beginPath();
  ctx.roundRect(x, y, w, h, r);
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill();
  }
  if (line) {
    ctx.lineWidth = lw;
    ctx.strokeStyle = line;
    ctx.stroke();
  }
}
function fade(y, h, ...colors) {
  const g = ctx.createLinearGradient(0, y, 0, y + h);
  colors.forEach((c, i) => g.addColorStop(i / (colors.length - 1), c));
  return g;
}
function oval(x, y, w, h, fill, stroke, lw = 4) {
  ctx.beginPath();
  ctx.ellipse(x, y, w, h, 0, 0, Math.PI * 2);
  if (fill) {
    ctx.fillStyle = fill;
    ctx.fill();
  }
  if (stroke) {
    ctx.lineWidth = lw;
    ctx.strokeStyle = stroke;
    ctx.stroke();
  }
}
function label(text, x, y, size, align = "center", color = "white") {
  ctx.textAlign = align;
  ctx.textBaseline = "middle";
  ctx.font = "bold " + size + "px system-ui";
  ctx.fillStyle = color;
  ctx.lineWidth = 4;
  ctx.lineJoin = "round";
  ctx.strokeStyle = "#160e0a88";
  ctx.strokeText(text, x, y);
  ctx.fillText(text, x, y);
}
function draw(img, x, y, w, h) {
  ctx.drawImage(img, x - w / 2, y - h / 2, w, h);
}
function battleText(text, x, y, size, color = "#fff", align = "center") {
  ctx.save();
  ctx.font = size + "px Battle";
  ctx.textBaseline = "middle";
  ctx.textAlign = align;
  ctx.lineJoin = "round";
  ctx.lineWidth = Math.max(3, size * 0.15);
  ctx.strokeStyle = "#150e1d";
  ctx.strokeText(text, x, y + size * 0.07);
  ctx.strokeText(text, x, y);
  ctx.fillStyle = color;
  ctx.fillText(text, x, y);
  ctx.restore();
}
// Texture from the unnumbered meter drop in the supplied gameplay screenshot.
function elixir(x, y, size, value, meter = false) {
  ctx.save();
  ctx.translate(x, y);
  if (!meter) ctx.rotate(-0.38);
  ctx.scale(size / 68, size / 68);
  ctx.clip(
    new Path2D(
      "M 17 -33 Q 31 0 25 15 C 17 39 -24 38 -27 10 Q -28 -18 17 -33 Z",
    ),
  );
  ctx.drawImage(drop, -83, -47);
  ctx.restore();
  if (!meter) battleText(value, x, y + size * 0.115, size * 0.53);
}
function cardFace(card, x, y, w, dim = false) {
  const spec = portraits[card];
  if (!spec) return;
  const [index, cost] = spec,
    h = w * 1.21;
  ctx.save();
  draw(hud[0], x, y, w, h);
  box(x - w * 0.439, y - h * 0.446, w * 0.878, h * 0.892, w * 0.06, "#211c22");
  ctx.clip();
  const image = faces[index],
    cw = w * 0.88,
    ch = h * 0.9;
  const sw =
    image.width * Math.min(1, ((cw / ch) * image.height) / image.width);
  ctx.drawImage(
    image,
    (image.width - sw) / 2,
    0,
    sw,
    image.height,
    x - cw / 2,
    y - ch / 2,
    cw,
    ch,
  );
  if (dim) box(x - w / 2, y - h / 2, w, h, 0, "#100b18a8");
  ctx.restore();
  elixir(x, y + h * 0.425, w * 0.39, cost);
}
function handPanel(side, y, player, next) {
  const [crowns, energy, hand] = player;
  ctx.save();
  ctx.translate(0, y);
  const row = side ? 37 : 287,
    trayLeft = 132,
    trayWidth = 708;
  battleText(
    name(data.players[side]),
    trayLeft,
    row,
    39,
    side ? "#ff5799" : "#69ceff",
    "left",
  );
  draw(hud[1], 770, row, 130, 54);
  draw(parts[2], 746, row, 43, 34);
  label(crowns, 795, row, 29);
  ctx.translate(0, side ? 74 : 4);
  draw(wood, trayLeft + trayWidth / 2, 124, trayWidth, 248);
  hand.forEach((card, i) =>
    cardFace(card, 236 + i * 166, 102, 132, portraits[card]?.[1] > energy),
  );
  if (next && portraits[next]) {
    const nextY = side ? 192 : 92;
    battleText("Next:", 69, nextY - 75, 30, "#fff8d7");
    cardFace(next, 69, nextY, 82);
  }
  const energyWidth = Math.max(0, Math.min(1, energy / 10)) * 624;
  draw(hud[3], 489, 220, 658, 37);
  ctx.save();
  box(177, 209, 624, 22, 6, "#25163955");
  ctx.clip();
  ctx.fillStyle = "#281538e8";
  ctx.fillRect(177 + energyWidth, 209, 624 - energyWidth, 22);
  for (let k = 1; k < 10; k++) box(177 + k * 62.4, 209, 2, 22, 0, "#210a3399");
  ctx.restore();
  elixir(181, 213, 61, null, true);
  battleText(Math.floor(energy), 247, 203, 35);
  battleText("Max: 10", 244, 228, 20, "#ff9ffa");
  ctx.restore();
}
function health(x, y, w, h, hp, max, side) {
  box(x - w / 2, y, w, h, h / 3, "#191820e8", "#171417", 3);
  const len = (w - 4) * Math.max(0, Math.min(1, hp / max));
  if (len)
    box(
      x - w / 2 + 2,
      y + 2,
      len,
      h - 4,
      h / 3,
      fade(y, h, "#fff9", side ? red : blue, side ? "#ac3327" : "#1c79c6"),
    );
}
function field() {
  box(0, 0, 858, 1702, 0, "#211a13");
  box(21, 334, 816, 1038, 16, "#85603a", "#120d09", 5);
  ctx.save();
  box(24, 337, 810, 1032, 13, "#719535");
  ctx.clip();
  ctx.drawImage(meadow, 24, 337, 810, 1032);
  ctx.fillStyle = "#29782142";
  ctx.fillRect(24, 337, 810, 1032);
  ctx.beginPath();
  for (const x of [181, 676]) {
    ctx.moveTo(x, 546);
    ctx.lineTo(x, 1160);
  }
  for (const y of [546, 1160]) {
    ctx.moveTo(181, y);
    ctx.lineTo(676, y);
    ctx.moveTo(429, y);
    ctx.lineTo(429, y < 853 ? 435 : 1272);
  }
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.strokeStyle = "#fff0ab44";
  ctx.lineWidth = 60;
  ctx.stroke();
  ctx.drawImage(stream, 24, 789, 810, 114);
  // Flow only the water. The banks and bridge footings stay fixed.
  ctx.save();
  ctx.beginPath();
  ctx.rect(24, 831, 810, 45);
  ctx.clip();
  const offset = (t * 0.018) % 810;
  for (const shift of [offset, offset - 810])
    ctx.drawImage(stream, 24 + shift, 789, 810, 114);
  ctx.restore();
  ctx.shadowColor = "#25201277";
  ctx.shadowBlur = 6;
  ctx.shadowOffsetY = 7;
  for (const x of [181, 676]) draw(parts[0], x, 853, 132, 110);
  ctx.restore();
}
function tower(x, y, king, side, hp) {
  const w = king ? 146 : 114,
    h = king ? 149 : 133;
  const center = king ? (side ? y + 11 : y - 12) : y - 14;
  ctx.save();
  ctx.shadowOffsetY = 8;
  ctx.shadowOffsetX = -5;
  ctx.shadowBlur = 6;
  ctx.shadowColor = "#2a251e80";
  if (!hp) draw(parts[1], x, y, w * 0.92, h * 0.54);
  else draw(fort[(side ? 0 : 2) + (king ? 0 : 1)], x, center, w, h);
  ctx.restore();
}
// Fixed two-tone fill with a square damage edge. The number straddles the
// outside edge of the track, above for red and below for blue.
function towerHealth(x, y, king, side, hp, max) {
  const w = king ? 144 : 105,
    h = king ? 19 : 16;
  const cy = king ? (side ? 365 : 1341) : y + (side ? -87 : 13);
  const left = x - w / 2,
    top = cy - h / 2;
  ctx.save();
  if (king) box(left - 4, top - 4, w + 8, h + 8, 7, "#ffcc4c", "#492905", 2);
  box(left, top, w, h, 3, side ? "#572039" : "#203864", "#201727", 3);
  ctx.clip();
  ctx.fillStyle = side ? "#ff6893" : "#83c9fa";
  const fill = w * Math.min(1, hp / max);
  ctx.fillRect(left, top, fill, h);
  ctx.fillStyle = side ? "#d02a55" : "#2384d8";
  ctx.fillRect(left, top + h * 0.57, fill, h * 0.43);
  ctx.restore();
  battleText(
    hp,
    left + 5,
    cy + (side ? -13 : 9),
    27,
    side ? "#ffd9e1" : "#c6e9ff",
    "left",
  );
}
// The simulator switches entity IDs as the airborne Log touches down.
// Project the bark and staggered rows of steel studs around a common axle.
function logSpike(x, angle) {
  const z = Math.cos(angle),
    s = Math.sin(angle);
  if (z < -0.23) return;
  const base = 20 * s,
    tip = 34 * s - 3 * z,
    r = 10 * Math.max(0.08, z);
  const corners = [
    [-10, base - r],
    [10, base - r],
    [10, base + r],
    [-10, base + r],
  ];
  const shades = ["#c4d3e4", "#889dc7", "#485178", "#acbce5"];
  ctx.save();
  ctx.translate(x, 0);
  if (z > 0.3) oval(2, base + 3, 11, r + 1, "#48241157");
  for (const j of [1, 3, 0, 2]) {
    if ((j === 0 && tip < base - r) || (j === 2 && tip > base + r)) continue;
    ctx.beginPath();
    ctx.moveTo(...corners[j]);
    ctx.lineTo(...corners[(j + 1) % 4]);
    ctx.lineTo(-2, tip);
    ctx.closePath();
    ctx.fillStyle =
      s > 0.5 ? ["#94a2be", "#586283", "#333e5a", "#7282a6"][j] : shades[j];
    ctx.fill();
  }
  ctx.restore();
}
function rollingLog(u, x, y, tick) {
  const side = u[1],
    dir = side ? 1 : -1;
  const flight = u[2] === "LogProjectile";
  const scale = 0.72;
  const phase = (y - 853) / (25 * scale);
  let lift = 0;
  if (flight) {
    const k = Math.floor(tick);
    let start = k,
      stop = k + 1;
    while (start > 0 && data.scene.frames[start - 1].some((a) => a[0] === u[0]))
      start--;
    while (data.scene.frames[stop]?.some((a) => a[0] === u[0])) stop++;
    lift = 38 * Math.sin((Math.PI * (tick - start)) / (stop - start));
  }
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(scale, scale);
  ctx.rotate(-0.055 + 0.034 * Math.sin(phase * 2));
  ctx.shadowColor = "#2d181788";
  ctx.shadowBlur = 12;
  oval(-3, 16, 94, 21, "#2e1c174d");
  ctx.shadowBlur = 0;
  if (!flight) {
    for (let j = 0; j < 13; j++) {
      const p = (tick / 9 + j * 0.618) % 1;
      ctx.globalAlpha = (1 - p) * 0.8;
      const dx = 82 * Math.sin(j * 24.7),
        dy = -dir * (19 + p * 57) + 7 - 54 * p * (1 - p);
      oval(dx, dy, 2 + p * 3, 2 + p * 2, j % 3 ? "#774123" : "#dba258");
    }
    ctx.globalAlpha = 1;
    for (let j = 0; j < 4; j++) {
      const p = (tick / 8 + j * 0.27) % 1;
      const dx = 94 * Math.sin(7 * j + Math.floor(tick / 8 + j * 0.27) * 19);
      ctx.globalAlpha = Math.sin(p * Math.PI) * 0.86;
      sparkGlow(dx, -dir * (20 + p * 40), 16, "#ffc539");
      oval(dx, -dir * (20 + p * 40), 3, 3, "#fff5b4");
    }
    ctx.globalAlpha = 1;
  }
  ctx.translate(0, -12 - lift - 2 * Math.sin(phase * 4));
  box(
    -88,
    -22,
    176,
    44,
    5,
    fade(
      -22,
      44,
      "#d38d50",
      "#d38d50",
      "#b1734a",
      "#906c4a",
      "#6e4f2c",
      "#6e4f2c",
    ),
    "#6e4f2c",
    1.5,
  );
  for (let i = 0; i < 36; i++) {
    const a = i * 2.4 - phase;
    if (Math.cos(a) < 0) continue;
    const xx = 62 * Math.sin(i * 117),
      yy = 21 * Math.sin(a);
    ctx.beginPath();
    ctx.moveTo(xx - 19, yy);
    ctx.lineTo(xx + 3, yy + 1);
    ctx.lineTo(xx + 21, yy - 1);
    ctx.lineWidth = i % 3 ? 1 : 2;
    ctx.strokeStyle = i % 2 ? "#6e4f2c40" : "#d38d5038";
    ctx.stroke();
  }
  for (let i = 0; i < 4; i++) {
    const angle = (i * Math.PI) / 2 - phase;
    for (const offset of i % 2 ? [-30, 30] : [-60, 0, 60])
      logSpike(offset, angle);
  }
  ctx.restore();
}
function splinters(x, y, age, dir) {
  const p = age / 12;
  ctx.save();
  ctx.globalAlpha = Math.min(1, 2 * (1 - p));
  for (let i = 0; i < 25; i++) {
    const dx = Math.sin(i * 37.21) * 52 + p * 55 * Math.cos(i * 8);
    const dy =
      dir * p * (57 + 86 * Math.cos(i * 12.3)) -
      p * (1 - p) * (85 + 131 * Math.sin(i * 9));
    ctx.save();
    ctx.translate(x + dx, y + dy);
    ctx.rotate(i + p * 9);
    const length = 6 + (i % 7) * 3;
    ctx.fillStyle = i % 2 ? "#48291f" : "#794323";
    ctx.beginPath();
    ctx.moveTo(-4, -length / 2);
    ctx.lineTo(3, -length * 0.7);
    ctx.lineTo(1, length * 0.7);
    ctx.lineTo(-4, 2);
    ctx.fill();
    ctx.fillStyle = "#c48852";
    ctx.fillRect(1, -length / 2, 2, length * 0.7);
    ctx.restore();
  }
  ctx.restore();
}
function projectile(u, x, y, dx, dy) {
  const kind = u[2],
    angle = Math.atan2(-dy * 0.03225, dx * 0.045);
  ctx.save();
  ctx.translate(x, y);
  ctx.rotate(angle);
  if (kind.includes("Arrow") || kind === "TowerPrincessProjectile") {
    draw(ammo[3], 0, 0, 46, 11);
  } else if (kind === "MusketeerProjectile") {
    draw(ammo[5], 0, 0, 46, 18);
  } else draw(ammo[4], 0, 0, 24, 24);
  ctx.restore();
}
function burst(frame, x, y, w, h) {
  const sw = bursts.width / 4,
    sh = bursts.height / 4;
  ctx.drawImage(
    bursts,
    (frame % 4) * sw,
    Math.floor(frame / 4) * sh,
    sw,
    sh,
    x - w / 2,
    y - h / 2,
    w,
    h,
  );
}
function sparkGlow(x, y, r, color) {
  const glow = ctx.createRadialGradient(x, y, 0, x, y, r);
  glow.addColorStop(0, color);
  glow.addColorStop(1, "transparent");
  ctx.save();
  ctx.globalCompositeOperation = "lighter";
  ctx.fillStyle = glow;
  ctx.fillRect(x - r, y - r, r * 2, r * 2);
  ctx.restore();
}
function zap(x, y, ms) {
  // A brief overhead stroke, then fine arcs that fade across the ground.
  const flash = Math.max(0, 1 - ms / 180),
    residual = (1 - ms / 500) ** 1.5;
  const phase = Math.max(0, Math.floor(ms / 65));
  let seed = Math.floor(x * 319 + y * 887 + phase * 10133);
  const rand = () =>
    (seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296;
  ctx.beginPath();
  ctx.rect(24, 337, 810, 1032);
  ctx.clip();
  ctx.translate(x, y);
  ctx.lineJoin = "round";
  ctx.lineCap = "round";
  ctx.globalAlpha = ms < 0 ? 0 : residual;
  oval(0, 0, 105, 77, "#ff949535", "#ff756866", 11);
  if (ms < 255) {
    ctx.save();
    const sky = y - 337;
    const entry = Math.min(1, 1 + ms / 90);
    ctx.beginPath();
    ctx.rect(24 - x, -sky, 810, sky * entry + 1);
    ctx.clip();
    ctx.globalAlpha = ms < 0 ? 0.88 : Math.sqrt(1 - ms / 255);
    ctx.beginPath();
    ctx.moveTo(0, 0);
    let offset = 0;
    for (let height = 0; height < y - 330; ) {
      height += 12 + rand() * 29;
      offset = offset * 0.76 + (rand() - 0.5) * 26;
      const drift = ((Math.max(56, Math.min(x, 654)) - x) * height) / sky;
      ctx.lineTo(offset + drift, -height);
      if (rand() < 0.17) {
        ctx.lineTo(offset + drift + 7, -height - 12);
        ctx.lineTo(offset + drift + 4, -height - 22);
        ctx.moveTo(offset + drift, -height);
      }
    }
    ctx.shadowBlur = 15;
    ctx.shadowColor = "#69aeff";
    for (const [width, color] of [
      [12, "#519aff32"],
      [5, "#90cfff65"],
      [1.6, "#ddf8ff"],
    ]) {
      ctx.strokeStyle = color;
      ctx.lineWidth = width;
      ctx.stroke();
    }
    ctx.restore();
  }
  if (ms < 0) return;
  ctx.scale(1, 0.8);
  ctx.globalAlpha = residual;
  sparkGlow(0, 0, 124, "#99acff");
  ctx.beginPath();
  for (let i = 0; i < 28; i++) {
    const angle = ((i + rand()) * Math.PI) / 14,
      cos = Math.cos(angle),
      sin = Math.sin(angle);
    const reach = 65 + rand() * 33;
    ctx.moveTo(0, 0);
    for (let j = 1; j <= 8; j++) {
      const r = (reach * j) / 8,
        offset = (rand() - 0.5) * 21;
      const ax = r * cos - offset * sin,
        ay = r * sin + offset * cos;
      ctx.lineTo(ax, ay);
      if (j === 6) {
        ctx.lineTo(ax + 13 * cos + 9 * sin, ay + 13 * sin - 9 * cos);
        ctx.lineTo(ax + 22 * cos, ay + 22 * sin);
        ctx.moveTo(ax, ay);
      }
    }
  }
  ctx.shadowColor = "#649fff";
  ctx.shadowBlur = 9;
  ctx.lineWidth = 6;
  ctx.strokeStyle = "#a3bcff91";
  ctx.stroke();
  ctx.lineWidth = 1.8 + flash * 2;
  ctx.strokeStyle = "#fff";
  ctx.stroke();
  if (flash) {
    ctx.globalAlpha = Math.min(1, flash * 2.5);
    sparkGlow(0, 0, 85, "#ffffff");
    oval(0, 0, 51 * Math.sqrt(flash), 53 * Math.sqrt(flash), "#fff");
  }
}
// Each trail particle stays where it was emitted, even after a seek.
function puff(x, y, r, color, opacity) {
  const g = ctx.createRadialGradient(x, y, 0, x, y, r);
  g.addColorStop(0, color);
  g.addColorStop(0.63, color + "db");
  g.addColorStop(1, color + "00");
  ctx.globalAlpha = opacity;
  ctx.fillStyle = g;
  ctx.fillRect(x - r, y - r, r * 2, r * 2);
}
// Index recorded positions once. A replay can end with a shot still airborne.
const fireTracks = new WeakMap();
function fireIndex(scene) {
  if (fireTracks.has(scene)) return fireTracks.get(scene);
  const shots = new Map(),
    impacts = new Set();
  scene.frames.forEach((frame, k) => {
    for (const [id, side, kind, x, y] of frame) {
      if (kind !== "FireballSpell") continue;
      if (!shots.has(id))
        shots.set(id, { first: k - 1, points: [[9000, side ? 29000 : 3000]] });
      shots.get(id).points.push([x, y]);
    }
  });
  for (const hit of scene.hits) {
    if (hit.radius !== 2500) continue;
    const shot = scene.frames[hit.tick]?.find(
      (u) =>
        u[2] === "FireballSpell" &&
        u[1] === hit.side &&
        Math.hypot(u[3] - hit.x, u[4] - hit.y) < 1000,
    );
    if (!shot) continue;
    impacts.add(hit);
    const path = shots.get(shot[0]);
    path.points[path.points.length - 1] = [hit.x, hit.y];
  }
  const index = { shots: [...shots.values()], impacts };
  fireTracks.set(scene, index);
  return index;
}
function fireball({ first, points }, tick, px, py) {
  const duration = points.length - 1,
    age = tick - first;
  if (age < 0 || age > duration + 10) return;
  const arc = Math.min(115, duration * 5);
  const at = (p) => {
    const k = Math.min(duration - 1, Math.floor(p * duration)),
      f = p * duration - k;
    const [x, y] = points[k],
      [x2, y2] = points[k + 1];
    return [
      px(x + (x2 - x) * f),
      py(y + (y2 - y) * f) - (1 - p) * (24 + 4 * arc * p),
    ];
  };
  ctx.save();
  if (age < duration) {
    const p = age / duration,
      [x, y] = at(p);
    oval(x, y + (1 - p) * (24 + 4 * arc * p), 13, 7, "#36211155");
  }
  for (
    let i = Math.max(0, Math.ceil((age - 10) * 4));
    i <= Math.min(age, duration) * 4;
    i++
  ) {
    const a = (age - i / 4) / 10;
    const [x, y] = at(i / 4 / duration);
    const alpha = Math.min(1, 3 * (1 - a));
    const color =
      a < 0.15
        ? "#ecbc36"
        : a < 0.27
          ? "#d69f2b"
          : a < 0.4
            ? "#b55f23"
            : a < 0.58
              ? "#67310f"
              : "#4f2d08";
    const r =
      (14 + 5 * Math.sin(i * 23) + 9 * a) * (a > 0.72 ? 1 - (a - 0.72) * 2 : 1);
    puff(
      x + Math.cos(i * 4.7) * a * 16,
      y + Math.sin(i * 2.8) * a * 14 - a * a * 18,
      r,
      color,
      alpha * 0.86,
    );
    if (i % 3 === 0) {
      ctx.globalAlpha = alpha;
      oval(
        x + Math.cos(i) * 22,
        y + Math.sin(i * 17) * 19,
        2,
        2,
        a < 0.5 ? "#f5e84c" : "#67310f",
      );
    }
  }
  if (age < duration) {
    const [x, y] = at(age / duration);
    puff(x, y, 31, "#ecbc36", 0.45);
    ctx.globalAlpha = 0.96;
    oval(x, y, 18, 18, "#f2e12f");
    puff(x - 3, y - 4, 15, "#f5e84c", 0.85);
  }
  ctx.restore();
}
function explode(x, y, ms) {
  const p = ms / 1250;
  if (p >= 1) return;
  const size = Math.min(1, ms / 180);
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(1, 0.72);
  puff(0, 0, 91 * size, "#49200e", 0.83 * Math.min(1, (1 - p) * 4));
  for (let i = 0; i < 10; i++) {
    const a = i * 2.4,
      r = (35 + 14 * Math.cos(i * 4.8)) * size;
    puff(
      Math.cos(a) * r,
      Math.sin(a) * r,
      42,
      "#46210f",
      0.43 * Math.min(1, (1 - p) * 3),
    );
  }
  if (ms < 320) {
    ctx.globalAlpha = 0.7 * (1 - ms / 320);
    oval(0, 0, 100 * size, 100 * size, null, "#fa8332", 9);
  }
  ctx.restore();
  for (let i = 0; i < 20; i++) {
    const q = ms / (620 + 230 * Math.sin(i * 17));
    if (q >= 1) continue;
    const dx = Math.cos(i * 2.4) * size * (26 + 29 * Math.sin(i * 5));
    const dy = Math.sin(i * 2.4) * size * 34 - q * (90 + 44 * Math.cos(i * 37));
    puff(
      x + dx,
      y + dy,
      37 * (1 - q) + 8,
      q < 0.32 ? "#f5e35f" : "#f47b24",
      1 - q,
    );
  }
  if (ms < 800) {
    for (let i = 0; i < 13; i++) {
      const f = ms / 800;
      ctx.globalAlpha = (1 - f) * 0.88;
      oval(
        x + Math.cos(i * 18) * 50 * size,
        y + Math.sin(i * 4) * 33 * size - 90 * f,
        3,
        4,
        "#ffd03d",
      );
    }
  }
  if (ms < 300) {
    ctx.globalAlpha = 1 - ms / 300;
    sparkGlow(x, y - 12, 133, "#ff9f16");
    puff(x, y - 11, 65, "#fffde4", Math.min(1, 2 - ms / 150));
  }
  ctx.globalAlpha = 1;
}
function impacts(tick, px, py) {
  const index = fireIndex(data.scene);
  for (const shot of index.shots) fireball(shot, tick, px, py);
  const seen = new Set();
  for (const hit of data.scene.hits) {
    const age = tick - hit.tick;
    if (hit.radius === 1500 || hit.radius === 2000 || age < -1.8 || age >= 25)
      continue;
    const fire = index.impacts.has(hit);
    if (age < 0 && (fire || hit.radius !== 2500)) continue;
    if (!fire && age >= 17) continue;
    const key = [hit.tick, hit.x, hit.y].join("/");
    if (seen.has(key)) continue;
    seen.add(key);
    const x = px(hit.x),
      y = py(hit.y),
      ms = age * 50;
    ctx.save();
    if (hit.radius === 2500) {
      if (fire) explode(x, y, ms);
      else if (ms < 500) zap(x, y, ms);
    } else if (hit.radius === 1400) {
      // Each wave has ten independently recorded impact positions.
      ctx.globalAlpha = Math.min(1, (17 - age) / 6);
      ctx.translate(x, y);
      if (ms < 230) burst(12 + Math.floor(ms / 60), 0, -6, 52, 42);
      ctx.rotate(
        Math.PI / 2 +
          0.38 * Math.sin(hit.tick + x) +
          0.16 * Math.sin(age * 2) * Math.exp(-age * 0.5),
      );
      draw(ammo[3], -16, 0, 37, 9);
    }
    ctx.restore();
  }
}
// Index jumps and affected units by replay tick so scrubbing never leaves
// residual frost. Buff durations are in 50 ms ticks from the battle tables.
const iceScenes = new WeakMap();
function iceIndex(scene) {
  if (iceScenes.has(scene)) return iceScenes.get(scene);
  const jumps = new Map(),
    departures = new Set(),
    events = [],
    seen = new Set();
  scene.frames.forEach((frame, k) => {
    for (const u of frame) {
      if (u[2] !== "IceSpiritsProjectile") continue;
      if (!jumps.has(u[0])) {
        jumps.set(u[0], { first: k, points: [] });
        const source = scene.frames[k - 1]?.find(
          (v) =>
            v[2] === "IceSpirits" &&
            v[1] === u[1] &&
            Math.hypot(v[3] - u[3], v[4] - u[4]) < 250,
        );
        if (source) departures.add(source[0]);
      }
      jumps.get(u[0]).points.push(u);
    }
  });
  for (const hit of scene.hits) {
    if (hit.radius !== 1500 && hit.radius !== 2000) continue;
    const key = [hit.tick, hit.side, hit.x, hit.y].join("/");
    if (seen.has(key)) continue;
    seen.add(key);
    const golem = hit.radius === 2000,
      targets = new Map();
    for (let i = 0; i <= (golem ? 20 : 0); i++) {
      for (const v of scene.frames[hit.tick + i] || []) {
        if (
          !v[5] ||
          v[1] === hit.side ||
          Math.hypot(v[3] - hit.x, v[4] - hit.y) > hit.radius + v[12]
        )
          continue;
        if (!targets.has(v[0])) targets.set(v[0], i);
      }
    }
    events.push({ hit, golem, targets });
  }
  const index = { jumps, departures, events };
  iceScenes.set(scene, index);
  return index;
}
function snowflake(x, y, r, alpha) {
  ctx.save();
  ctx.translate(x, y);
  ctx.globalAlpha = alpha;
  ctx.strokeStyle = "#f1ffff";
  ctx.lineWidth = 1.6;
  ctx.beginPath();
  for (let i = 0; i < 6; i++) {
    ctx.rotate(Math.PI / 3);
    ctx.moveTo(0, 0);
    ctx.lineTo(r, 0);
    ctx.moveTo(0.76 * r, -0.27 * r);
    ctx.lineTo(0.5 * r, 0);
    ctx.lineTo(0.76 * r, 0.27 * r);
  }
  ctx.stroke();
  ctx.restore();
}
function spiritJump({ first, points }, tick, px, py) {
  const duration = Math.max(1, points.length - 1),
    age = tick - first;
  if (age < 0 || age >= duration) return;
  const p = age / duration;
  const point = (q) => {
    const k = Math.floor(q),
      a = points[k],
      b = points[k + 1] || a;
    return [
      px(a[3] + (b[3] - a[3]) * (q - k)),
      py(a[4] + (b[4] - a[4]) * (q - k)) -
        23 -
        55 * Math.sin((Math.PI * q) / duration),
    ];
  };
  const [x, y] = point(age);
  ctx.save();
  oval(x, y + 23 + 55 * Math.sin(p * Math.PI), 14, 6, "#13274755");
  for (let i = 0; i < age * 3; i++) {
    const a = (age - i / 3) / 6;
    if (a > 1) continue;
    const [sx, sy] = point(i / 3);
    puff(sx, sy, 12, "#66f6ff", 0.6 * (1 - a));
    snowflake(
      sx + Math.sin(i * 21) * 9,
      sy + Math.cos(i * 7) * 10,
      3 + (i % 5),
      1 - a,
    );
  }
  ctx.globalAlpha = 1;
  sparkGlow(x, y, 35, "#64eaff");
  const rear = points.at(-1)[4] > points[0][4];
  const pose = (rear ? 12 : 4) + (p < 0.7 ? 1 : 2);
  ctx.drawImage(
    atlases.IceSpirits[0],
    (pose % 4) * 128,
    Math.floor(pose / 4) * 128,
    128,
    128,
    x - 24,
    y - 24,
    48,
    48,
  );
  ctx.restore();
}
function frostGround(x, y, age, golem) {
  const p = age / (golem ? 20 : 6);
  if (p >= 1) return;
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(1, 0.72);
  const radius = (golem ? 90 : 67.5) * Math.min(1, 0.45 + age * 0.32);
  ctx.globalAlpha = Math.min(1, (1 - p) * 3);
  if (golem) {
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, radius);
    g.addColorStop(0, "#f3ffff66");
    g.addColorStop(0.78, "#99eaff91");
    g.addColorStop(1, "#21bffaac");
    oval(0, 0, radius, radius, g, "#12a9e9ce", 4);
    for (let i = 0; i < 24; i++) {
      const angle = i * 2.4 + p * 0.18,
        r = radius * (0.84 + 0.1 * Math.sin(i * 13));
      oval(
        Math.cos(angle) * r,
        Math.sin(angle) * r,
        3 + (i % 4),
        4,
        i % 2 ? "#1f99e980" : "#dcffffbf",
      );
    }
    for (let i = 0; i < 12; i++)
      oval(
        Math.sin(i * 8) * 25,
        Math.cos(i * 4) * 19,
        7 + (i % 10),
        10,
        "#be36d492",
      );
  } else oval(0, 0, radius, radius, "#e6fbff42", "#ff808479", 5);
  ctx.restore();
}
function frostBurst(x, y, age, golem) {
  const p = age / (golem ? 16 : 22);
  if (p >= 1) return;
  ctx.save();
  for (let i = 0; i < 10; i++) {
    const a = i * 2.4,
      r = (golem ? 50 : 31) * Math.sqrt(p);
    puff(
      x + Math.sin(a) * r,
      y - 31 + Math.cos(a) * r * 0.62 - p * 70,
      25 + (i % 4) * 4,
      golem && i % 2 ? "#ff85ed" : "#dcffff",
      (golem ? 0.36 : 0.18) * (1 - p) ** 1.5,
    );
  }
  ctx.globalAlpha = Math.max(0, 1 - p * 6) * 0.77;
  sparkGlow(x, y - 30, 70, "#b5faff");
  for (let i = 0; i < 17; i++) {
    const a = i * 2.4,
      r = (golem ? 88 : 59) * (0.25 + 0.75 * Math.sqrt(p));
    snowflake(
      x + r * Math.cos(a),
      y - 15 + r * 0.7 * Math.sin(a) - p * 49,
      3 + (i % 6),
      (1 - p) * 0.9,
    );
  }
  ctx.restore();
}
const coldSheets = new WeakMap();
function icy(sheet) {
  if (!coldSheets.has(sheet)) {
    const c = document.createElement("canvas");
    c.width = sheet.width;
    c.height = sheet.height;
    const g = c.getContext("2d");
    g.drawImage(sheet, 0, 0);
    g.globalCompositeOperation = "source-atop";
    g.fillStyle = "#498dff";
    g.fillRect(0, 0, c.width, c.height);
    coldSheets.set(sheet, c);
  }
  return coldSheets.get(sheet);
}
function unit(u, x, y, moving, cold) {
  const [id, side, kind, , , hp, max, , , deploy, hx, hy] = u;
  if (!atlases[kind]) return;
  const [sheet, size, period] = atlases[kind];
  const strike = data.scene.attacks?.[id]?.find(
    (tick) => t >= tick * 50 - 400 && t < tick * 50 + 300,
  );
  const delta = strike === undefined ? null : t - strike * 50;
  const attacking = delta !== null;
  const phase = t / period + id * 0.17;
  // World Y increases toward the top. Heading tracks the target even
  // between strikes, while movement can be zero or reflect knockback.
  const front = hy === 0 ? Boolean(side) : hy < 0;
  const length = Math.hypot(hx, hy);
  const aimX = length ? hx / length : 0,
    aimY = length ? -hy / length : front ? 1 : -1;
  // The front Knight holds his sword on screen left. The front
  // ranged poses aim right, and their rear poses aim left.
  const pointsRight = kind === "Knight" ? !front : front;
  const mirror = Math.abs(aimX) > 0.18 && aimX > 0 !== pointsRight;
  let img = sheet,
    cols = 4,
    frame = front ? 0 : 8;
  if (front && kind === "Giant" && attacking) {
    img = punch;
    cols = 3;
    frame = Math.min(8, Math.floor((delta + 400) / 80));
  } else if (front && kind === "HogRider") {
    img = gallop;
    cols = 3;
    frame = attacking
      ? delta < 0
        ? 6
        : delta < 145
          ? 7
          : 8
      : moving
        ? Math.floor(phase * 6) % 6
        : 0;
  } else if (attacking) {
    frame += delta < -210 ? 4 : delta < 0 ? 5 : delta < 135 ? 6 : 7;
  } else if (moving && kind !== "Cannon") {
    frame += Math.floor(phase * 4) % 4;
  }
  // Ground the sprite with a soft contact shadow.
  const shadow = ctx.createRadialGradient(0, 0, 0, 0, 0, size * 0.43);
  shadow.addColorStop(0, "#19110870");
  shadow.addColorStop(1, "#19110800");
  ctx.save();
  ctx.translate(x - 5, y - 4);
  ctx.scale(1, 0.45);
  ctx.fillStyle = shadow;
  ctx.fillRect(-size / 2, -size / 2, size, size);
  ctx.restore();
  const bounce =
    moving && !attacking
      ? Math.abs(Math.sin(phase * Math.PI * 2)) * size * 0.045
      : 0;
  const lean = attacking
    ? Math.max(0, 1 - Math.abs(delta) / 140) * size * 0.08
    : 0;
  ctx.save();
  ctx.translate(x + lean * aimX, y - bounce + lean * aimY);
  if (mirror) ctx.scale(-1, 1);
  if (deploy) ctx.globalAlpha = 0.58;
  ctx.drawImage(
    img,
    (frame % cols) * 128,
    Math.floor(frame / cols) * 128,
    128,
    128,
    -size / 2,
    -size * 0.95,
    size,
    size,
  );
  if (cold) {
    ctx.globalAlpha = cold;
    ctx.drawImage(
      icy(img),
      (frame % cols) * 128,
      Math.floor(frame / cols) * 128,
      128,
      128,
      -size / 2,
      -size * 0.95,
      size,
      size,
    );
  }
  ctx.restore();
  health(x, y - size - 9, size * 0.75, 10, hp, max, side);
}
function drawScene(players) {
  field();
  const tick = t / 50,
    k = Math.min(Math.floor(tick), data.scene.frames.length - 1),
    units = data.scene.frames[k];
  const next = new Map(data.scene.frames[k + 1]?.map((v) => [v[0], v]));
  const px = (x) => 24 + x * 0.045,
    py = (y) => 1369 - y * 0.03225;
  const ice = iceIndex(data.scene),
    cold = new Map(),
    frost = [];
  for (const { hit, targets, golem } of ice.events) {
    const age = tick - hit.tick;
    if (age < 0 || age > 70) continue;
    const effect = [px(hit.x), py(hit.y), age, golem];
    frostGround(...effect);
    frost.push(effect);
    for (const [id, start] of targets) {
      const remaining = start + (golem ? 50 : 22) - age;
      if (age >= start && remaining > 0)
        cold.set(
          id,
          Math.max(
            cold.get(id) || 0,
            (golem ? 0.44 : 0.61) * Math.min(1, remaining / 4),
          ),
        );
    }
  }
  const bars = [];
  for (const base of data.scene.frames[0]) {
    if (base[7] !== "TOWER") continue;
    const v = units.find((v) => v[0] === base[0]);
    const king = base[2] === "KingTower",
      side = base[1],
      hp = v?.[5],
      max = base[6];
    const x = px(base[3]),
      y = py(base[4]);
    tower(x, y, king, side, hp);
    if (hp && (!king || hp < max || players[1 - side][0] > 0))
      bars.push([x, y, king, side, hp, max]);
  }
  for (const u of units) {
    if (
      u[7] === "TOWER" ||
      u[2] === "FireballSpell" ||
      u[2] === "IceSpiritsProjectile"
    )
      continue;
    const v = next.get(u[0]) || u,
      dx = v[3] - u[3],
      dy = v[4] - u[4];
    const x = px(u[3] + dx * (tick - k)),
      y = py(u[4] + dy * (tick - k));
    if (u[2].startsWith("LogProjectile")) rollingLog(u, x, y, tick);
    else if (u[7] === "PROJECTILE") {
      const prev = next.has(u[0])
        ? null
        : data.scene.frames[k - 1]?.find((v) => v[0] === u[0]);
      if (prev && u[2] === "ArrowsSpell") continue;
      projectile(
        u,
        x,
        y,
        prev ? u[3] - prev[3] : dx,
        prev ? u[4] - prev[4] : dy,
      );
    } else if (u[6]) unit(u, x, y, dx || dy, cold.get(u[0]));
  }
  // Keep the animation deterministic when scrubbing through a defeat.
  for (let back = 0; back < 12 && back < k; back++) {
    const alive = data.scene.frames[k - back];
    for (const lost of data.scene.frames[k - back - 1]) {
      if (
        lost[2] === "LogProjectileRolling" &&
        !alive.some((u) => u[0] === lost[0])
      ) {
        splinters(px(lost[3]), py(lost[4]), tick - k + back, lost[1] ? 1 : -1);
      }
      if (back < 5 && lost[5] > 0 && !lost[8]) {
        const damage =
          lost[5] - (alive.find((v) => v[0] === lost[0])?.[5] ?? 0);
        if (
          damage > 10 &&
          alive.some(
            (v) =>
              v[2] === "LogProjectileRolling" &&
              v[1] !== lost[1] &&
              Math.abs(v[3] - lost[3]) < 1950 + lost[12] &&
              Math.abs(v[4] - lost[4]) < 400 + lost[12],
          )
        ) {
          ctx.globalAlpha = 1 - (tick - k + back) / 5;
          sparkGlow(px(lost[3]), py(lost[4]) - 18, 54, "#ff9954");
          ctx.globalAlpha = 1;
        }
      }
      if (ice.departures.has(lost[0]) || lost[2] === "IceGolemite") continue;
      if (
        back >= 8 ||
        !lost[6] ||
        alive.some((u) => u[0] === lost[0] && u[5] > 0) ||
        !lost[5]
      )
        continue;
      const structure = lost[7] === "TOWER" || lost[2] === "Cannon";
      const size = (structure ? 135 : 59) * (0.65 + back * 0.09);
      ctx.globalAlpha = 1 - back / 8;
      draw(
        ammo[structure ? 7 : 8],
        px(lost[3]),
        py(lost[4]) - size * 0.35,
        size,
        size * 0.84,
      );
    }
  }
  ctx.globalAlpha = 1;
  for (const jump of ice.jumps.values()) spiritJump(jump, tick, px, py);
  for (const effect of frost) frostBurst(...effect);
  impacts(tick, px, py);
  for (const bar of bars) towerHealth(...bar);
  const [elapsed, ot, rate, upcoming] = data.scene.hud[k];
  const clock = matchClock(elapsed, ot);
  box(687, 348, 151, 88, 9, ot ? "#a11c13de" : "#110f16ce", "#150f16", 5);
  battleText(clock.title, 761, 372, 23, "#ffedb2");
  battleText(clock.time, 761, 409, 45);
  if (rate > 1) elixir(785, 478, 67, "×" + rate);
  handPanel(1, 0, players[1], upcoming[1]);
  handPanel(0, 1380, players[0], upcoming[0]);
}

// A completed round can have several seconds of recorded end animations.
function matchClock(elapsed, ot) {
  const remaining = Math.max(0, (ot ? 300000 : 180000) - elapsed);
  return {
    title: ot ? (remaining ? "Overtime" : "Tiebreak") : "Time left:",
    time: fmt(Math.ceil(remaining / 1000) * 1000),
  };
}
