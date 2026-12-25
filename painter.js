/* Draws the grove for any point in the walk.
 *
 * Between two key pictures the paint is moved, not faded: a small map says where every
 * part of one picture goes to in the next, and both are pushed part of the way along it.
 * So the picture follows the scroll exactly, with no video to seek and no frame rate.
 *
 * The crossing from the fig to the old tree is a band of painted leaves that rises with
 * the scroll, with one scene above it and the next already below. */

import world from './world.js';

const path = (name) => `./public/media/world/${name}.webp?v=${world.version}`;
const clamp = (v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));

/* ---------- shaders ---------- */

const SCENE_V = `#version 300 es
in vec2 at; out vec2 v;
void main() { v = vec2(at.x, 1. - at.y); gl_Position = vec4(at * 2. - 1., 0, 1); }`;

const SCENE_F = `#version 300 es
precision highp float;
uniform sampler2D here, next, movement;
uniform vec4 view;          // part of the picture on screen: x, y, width, height
uniform vec3 crop;          // left edge of each key's file, and their width
uniform vec4 cell;          // this pair's movement maps on the sheet: x, y, width, height
uniform vec2 reach;         // largest movement each way
uniform float t;
in vec2 v; out vec4 colour;

vec2 moved(vec2 p, float back, float top) {
  vec2 q = clamp(p, vec2(.003, .005), vec2(.997, .995));
  vec2 m = texture(movement, cell.xy + (q + vec2(back, 0)) * cell.zw).rg;
  return (m * 255. - 128.) / 127. * top / vec2(1920., 1080.);
}
float within(vec2 p) {
  vec2 d = min(p, 1. - p);
  return smoothstep(0., .006, min(d.x, d.y));
}
void main() {
  vec2 p = view.xy + v * view.zw;
  vec2 a = p - t * moved(p, 0., reach.x);
  a = p - t * moved(a, 0., reach.x);
  vec2 b = p - (1. - t) * moved(p, 1., reach.y);
  b = p - (1. - t) * moved(b, 1., reach.y);
  a.x = (a.x - crop.x) / crop.z;
  b.x = (b.x - crop.y) / crop.z;
  // Near the rim, paint may come from outside one of the two pictures. Trust the other one there.
  float w = smoothstep(.15, .85, t);
  float one = (1. - w) * within(a) + 1e-4 * (1. - w);
  float two = w * within(b) + 1e-4 * w;
  colour = vec4((texture(here, a).rgb * one + texture(next, b).rgb * two) / (one + two), 1);
}`;

const LEAF_V = `#version 300 es
in vec2 at, spot; in float light; out vec2 v; out float l;
void main() { v = spot; l = light; gl_Position = vec4(at, 0, 1); }`;

const LEAF_F = `#version 300 es
precision mediump float;
uniform sampler2D leaves; in vec2 v; in float l; out vec4 colour;
void main() {
  vec4 c = texture(leaves, v);
  // Leaves further in are darker and cooler, as they are under a real canopy.
  colour = vec4(c.rgb * mix(vec3(.8, .95, .8), vec3(1., .97, .88), clamp(l, 0., 1.)) * l, c.a);
}`;

/* ---------- foliage ---------- */

// Where each leaf sits on the 2048 px sheet.
const LEAVES = [[0, 0, 1140, 1002], [1150, 0, 656, 880], [0, 1020, 930, 1000], [1120, 1190, 840, 758]];
const DEEP = [0.05, 0.085, 0.045]; // what shows between the leaves
const CORE = 0.25;                 // half the depth of the solid part of the band

function growFoliage() {
  let seed = 11;
  const rnd = () => { // small seeded generator, so the band is the same for everyone
    seed = (seed + 0x6d2b79f5) | 0;
    let x = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    x = (x + Math.imul(x ^ (x >>> 7), 61 | x)) ^ x;
    return ((x ^ (x >>> 14)) >>> 0) / 4294967296;
  };
  const list = [];
  const lift = [1, 1, 1, 1.45]; // the fourth leaf was painted in shadow
  const row = (count, y, spread, size, light, speed, kinds) => {
    for (let i = 0; i < count; i += 1) {
      const kind = kinds[Math.floor(rnd() * kinds.length)];
      list.push({
        kind,
        x: ((i + 0.5 + (rnd() - 0.5) * 0.8) / count) * 2.9 - 1.45,
        y: y + (rnd() - 0.5) * 2 * spread,
        size: size * (0.82 + rnd() * 0.42),
        turn: (rnd() - 0.5) * 2.3,
        light: light * lift[kind] * (0.86 + rnd() * 0.26),
        flip: rnd() < 0.5,
        speed,
      });
    }
  };
  row(17, -CORE, 0.03, 0.44, 0.66, 0, [1, 2, 3, 2]);   // these two hide the edges of the solid part
  row(17, CORE, 0.03, 0.44, 0.6, 0, [1, 2, 3, 2]);
  row(22, 0, 0.24, 0.44, 0.6, 0, [1, 2, 3]);
  row(26, 0, 0.34, 0.46, 0.78, 0.1, [1, 2, 2, 0]);
  row(17, 0, 0.42, 0.56, 1, 0.24, [1, 2, 2, 0]);
  return list;
}

/* ---------- painter ---------- */

export function makePainter(canvas, { upright, wake }) {
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'high-performance' });
  if (!gl) return null;

  function program(vertex, fragment) {
    const p = gl.createProgram();
    [[gl.VERTEX_SHADER, vertex], [gl.FRAGMENT_SHADER, fragment]].forEach(([type, source]) => {
      const s = gl.createShader(type);
      gl.shaderSource(s, source);
      gl.compileShader(s);
      gl.attachShader(p, s);
    });
    gl.linkProgram(p);
    if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) || 'shader failed');
    const u = {};
    for (let i = 0; i < gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS); i += 1) {
      const { name } = gl.getActiveUniform(p, i);
      u[name] = gl.getUniformLocation(p, name);
    }
    return { p, u };
  }

  const scene = program(SCENE_V, SCENE_F);
  const leaf = program(LEAF_V, LEAF_F);

  const sceneShape = gl.createVertexArray();
  gl.bindVertexArray(sceneShape);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
  const at = gl.getAttribLocation(scene.p, 'at');
  gl.enableVertexAttribArray(at);
  gl.vertexAttribPointer(at, 2, gl.FLOAT, false, 0, 0);

  const foliage = growFoliage();
  const points = new Float32Array(foliage.length * 6 * 5);
  const leafShape = gl.createVertexArray();
  const leafBuffer = gl.createBuffer();
  gl.bindVertexArray(leafShape);
  gl.bindBuffer(gl.ARRAY_BUFFER, leafBuffer);
  gl.bufferData(gl.ARRAY_BUFFER, points.byteLength, gl.DYNAMIC_DRAW);
  [['at', 2, 0], ['spot', 2, 8], ['light', 1, 16]].forEach(([name, size, offset]) => {
    const place = gl.getAttribLocation(leaf.p, name);
    gl.enableVertexAttribArray(place);
    gl.vertexAttribPointer(place, size, gl.FLOAT, false, 20, offset);
  });

  function texture(image, mips = false) {
    const tex = gl.createTexture();
    gl.activeTexture(gl.TEXTURE3); // a slot no drawing uses
    gl.bindTexture(gl.TEXTURE_2D, tex);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, image);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, mips ? gl.LINEAR_MIPMAP_LINEAR : gl.LINEAR);
    if (mips) gl.generateMipmap(gl.TEXTURE_2D);
    image.close?.();
    return tex;
  }

  /* ---------- pictures: light copies first, sharp ones nearest first ---------- */

  const count = world.scale.length;
  const keys = Array.from({ length: count }, () => ({ small: null, sharp: null, file: null, ready: null, busy: false }));
  const lefts = Object.values(world.shots).flatMap((shot) => shot.left);
  let movement = null;
  let leaves = null;
  let focus = [0];         // keys on screen now
  let shape = upright.matches ? 'tall' : 'wide';
  let round = 0;           // goes up when the screen turns and other files are needed

  const away = (i) => Math.min(...focus.map((f) => Math.abs(i - f)));

  async function get(name) {
    const reply = await fetch(path(name));
    if (!reply.ok) throw new Error(`${name}: ${reply.status}`);
    return reply.blob();
  }
  const plain = { premultiplyAlpha: 'none', colorSpaceConversion: 'none' };

  async function drain(pending, lanes, job) {
    await Promise.all(Array.from({ length: lanes }, async () => {
      while (pending.length) {
        pending.sort((a, b) => away(b) - away(a));
        const i = pending.pop();
        try { await job(i); } catch (error) { console.warn(error); }
      }
    }));
  }

  async function load() {
    await Promise.all([
      get('movement').then((b) => createImageBitmap(b, plain)).then((b) => { movement = texture(b); wake(); }),
      get('leaves').then((b) => createImageBitmap(b, { premultiplyAlpha: 'premultiply' })).then((b) => { leaves = texture(b, true); wake(); }),
      drain(keys.map((_, i) => i), 6, async (i) => {
        keys[i].small = texture(await createImageBitmap(await get(`small-${String(i).padStart(2, '0')}`)));
        wake();
      }),
    ]);
    if (!keys.some((k) => k.small)) throw new Error('no pictures');
    if (!navigator.connection?.saveData) await loadSharp();
  }

  async function loadSharp() {
    const mine = ++round;
    await drain(keys.map((_, i) => i), 4, async (i) => {
      if (mine !== round) return;
      const file = await get(`${shape}-${String(i).padStart(2, '0')}`);
      if (mine !== round) return;
      keys[i].file = file;
      wake();
    });
  }

  // Only the sharp pictures near the visitor are kept on the graphics card.
  function tend() {
    keys.forEach((key, i) => {
      const d = away(i);
      if (d > 7 && key.sharp) { gl.deleteTexture(key.sharp); key.sharp = null; }
      if (d > 5 || key.sharp || key.busy || !key.file) return;
      key.busy = true;
      const { file } = key;
      createImageBitmap(file).then((image) => { key.busy = false; if (key.file === file) key.ready = image; wake(); })
        .catch(() => { key.busy = false; key.file = null; });
    });
    // One upload per frame, nearest first, so arriving pictures never cause a hitch.
    const next = keys.map((_, i) => i).filter((i) => keys[i].ready).sort((a, b) => away(a) - away(b))[0];
    if (next === undefined) return false;
    keys[next].sharp = texture(keys[next].ready);
    keys[next].ready = null;
    return true;
  }

  function turn() {
    const now = upright.matches ? 'tall' : 'wide';
    if (now === shape) return;
    shape = now;
    keys.forEach((k) => { if (k.sharp) gl.deleteTexture(k.sharp); k.sharp = null; k.file = null; k.ready = null; });
    loadSharp();
  }

  /* ---------- drawing ---------- */

  let width = 0;
  let height = 0;
  let dense = 1;
  let ease = 1; // drops below 1 on machines that cannot keep up

  function resize(w, h) {
    width = w;
    height = h;
    dense = Math.min(devicePixelRatio || 1, 2, Math.sqrt(6e6 / (w * h))) * ease;
    canvas.width = Math.round(w * dense);
    canvas.height = Math.round(h * dense);
  }

  /** Draw fewer pixels. Keeping up with the scroll matters more than the last bit of detail. */
  function lighten() {
    if (ease < 0.7) return;
    ease *= 0.8;
    resize(width, height);
  }

  /** Where in a shot: the two keys either side, and how far between them. */
  function between(shot, moved) {
    const { first, moved: stops } = world.shots[shot];
    let i = 0;
    while (i < stops.length - 2 && stops[i + 1] <= moved) i += 1;
    return { key: first + i, t: clamp((moved - stops[i]) / (stops[i + 1] - stops[i])) };
  }

  /** Draw one shot between two heights on screen (CSS px from the top). */
  function drawShot({ shot, moved, look, shift = 0 }, top, bottom, room) {
    if (bottom - top < 0.5) return true;
    let { key, t } = between(shot, moved);
    let [a, b] = [keys[key], keys[key + 1]];
    if (!movement) { if (t > 0.5) { key += 1; a = b; } b = a; t = 0; }
    const [one, two] = [a.sharp ?? a.small, b.sharp ?? b.small];
    if (!one || !two) return false;

    const scale = Math.max(width / 1920, room / 1080) * 1.012; // a hair closer, to keep the very rim off screen
    const w = width / (1920 * scale);
    const h = room / (1080 * scale);
    const [lo, hi] = shape === 'tall' ? [lefts[key], lefts[key] + world.tallW - w] : [0, 1 - w];
    const x = clamp(look - w / 2, lo, Math.max(lo, hi));

    gl.useProgram(scene.p);
    gl.bindVertexArray(sceneShape);
    gl.disable(gl.BLEND);
    gl.enable(gl.SCISSOR_TEST);
    gl.scissor(0, Math.floor((height - bottom) * dense), canvas.width, Math.ceil((bottom - top) * dense) + 1);
    gl.viewport(0, Math.round((height - room - shift) * dense), canvas.width, Math.round(room * dense));
    [one, two, movement].forEach((tex, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex); });
    gl.uniform1i(scene.u.here, 0);
    gl.uniform1i(scene.u.next, 1);
    gl.uniform1i(scene.u.movement, 2);
    gl.uniform4f(scene.u.view, x, (1 - h) / 2, w, h);
    const inFile = (k, sharp) => (sharp && shape === 'tall' ? lefts[k] : 0);
    const wide = (sharp) => (sharp && shape === 'tall' ? world.tallW : 1);
    // A sharp phone crop and a light full picture may meet for a moment; use the light pair then.
    const mixed = shape === 'tall' && Boolean(a.sharp) !== Boolean(b.sharp);
    if (mixed) {
      [a.small, b.small].forEach((tex, i) => { gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, tex); });
    }
    const sharp = Boolean(a.sharp) && !mixed;
    gl.uniform3f(scene.u.crop, inFile(key, sharp), inFile(b === a ? key : key + 1, sharp), wide(sharp));
    const [cw, ch] = [0.5 / world.columns, 1 / world.rows];
    gl.uniform4f(scene.u.cell, (key % world.columns) * cw * 2, Math.floor(key / world.columns) * ch, cw, ch);
    gl.uniform2f(scene.u.reach, ...world.scale[key]);
    gl.uniform1f(scene.u.t, t);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
    return true;
  }

  function drawFoliage(middle, unit, k) {
    const core = CORE * unit;
    gl.enable(gl.SCISSOR_TEST);
    gl.scissor(0, Math.round((height - middle - core) * dense), canvas.width, Math.round(core * 2 * dense));
    gl.clearColor(...DEEP, 1);
    gl.clear(gl.COLOR_BUFFER_BIT);
    gl.disable(gl.SCISSOR_TEST);

    let n = 0;
    foliage.forEach((f) => {
      const [sx, sy, sw, sh] = LEAVES[f.kind];
      const size = (f.size * unit) / Math.max(sw, sh);
      const [hw, hh] = [(sw * size) / 2, (sh * size) / 2];
      const turn = f.turn + (k - 0.5) * (0.12 + f.speed);
      const [c, s] = [Math.cos(turn), Math.sin(turn)];
      const cx = width / 2 + f.x * unit;
      const cy = middle + f.y * unit + (middle - height / 2) * f.speed;
      const corner = (ax, ay) => {
        const [px, py] = [ax * hw * (f.flip ? -1 : 1), ay * hh];
        points[n] = ((cx + px * c - py * s) / width) * 2 - 1;
        points[n + 1] = 1 - ((cy + px * s + py * c) / height) * 2;
        points[n + 2] = (sx + ((ax + 1) / 2) * sw) / 2048;
        points[n + 3] = (sy + ((ay + 1) / 2) * sh) / 2048;
        points[n + 4] = f.light;
        n += 5;
      };
      corner(-1, -1); corner(1, -1); corner(-1, 1); corner(-1, 1); corner(1, -1); corner(1, 1);
    });
    gl.useProgram(leaf.p);
    gl.bindVertexArray(leafShape);
    gl.bindBuffer(gl.ARRAY_BUFFER, leafBuffer);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, points);
    gl.viewport(0, 0, canvas.width, canvas.height);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, leaves);
    gl.uniform1i(leaf.u.leaves, 0);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.drawArrays(gl.TRIANGLES, 0, foliage.length * 6);
  }

  /** view: { fig, tree: {moved, look}, crossing: 0..1, room: height left for the picture }
   *  Returns whether the picture is complete, and whether to draw again for new arrivals. */
  function draw({ fig, tree, crossing, room }) {
    const unit = Math.max(Math.min(height, width * 1.2), width / 2.7);
    const rim = 0.92 * unit;
    const middle = height + rim - (height + rim * 2) * crossing;
    const line = clamp(middle, 0, height);
    focus = [];
    if (crossing < 1) focus.push(between('fig', fig.moved).key);
    if (crossing > 0 || fig.moved > 420) focus.push(between('tree', tree.moved).key);
    const more = tend();

    if (room < height) {
      gl.disable(gl.SCISSOR_TEST);
      gl.clearColor(0.2314, 0.1098, 0.1804, 1); // the strip's colour, rising under the last picture
      gl.clear(gl.COLOR_BUFFER_BIT);
    }
    // Each scene drifts a little with the band, as if the camera were sinking through the leaves.
    let whole = crossing >= 1 || drawShot({ shot: 'fig', ...fig, shift: -0.22 * (height - line) }, 0, line, room);
    whole = (crossing <= 0 || drawShot({ shot: 'tree', ...tree, shift: 0.22 * line }, line, Math.min(height, room + 0.22 * line), room)) && whole;
    if (crossing > 0 && crossing < 1 && leaves) drawFoliage(middle, unit, crossing);
    return { whole, more };
  }

  canvas.addEventListener('webglcontextlost', (event) => event.preventDefault());
  canvas.addEventListener('webglcontextrestored', () => location.reload());

  return { load, turn, resize, lighten, draw };
}
