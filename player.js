/* Shows any frame of the film at once, forwards or backwards.
 *
 * Asking a <video> to seek takes several screen refreshes, however fast the machine, and
 * that lag is what makes scrubbed film feel loose. Where the browser allows it (WebCodecs:
 * current Chrome, Edge, Safari and Firefox), this decodes frames itself, a little ahead of
 * where the visitor is heading, and draws them on a canvas. Elsewhere it falls back to
 * video elements, seeking one step at a time.
 *
 * Every frame shown is a frame of the film. Nothing is blended or invented. */

import film from './film.js';

const address = (name) => `./public/media/film/${name}?v=${film.version}`;
const clamp = (v, lo, hi) => Math.min(hi, Math.max(lo, v));

/** The film as clips: { name, from, to, x, w }, where x and w say which part of the picture it holds. */
function clipsFor(upright) {
  return film.clips.map((c, i) => (upright
    ? { name: `tall-${i + 1}.mp4`, from: c.from, to: c.to, x: c.tallX, w: film.tallW }
    : { name: `wide-${i + 1}.mp4`, from: c.from, to: c.to, x: 0, w: 1 }));
}
const lightClip = () => ({ name: 'light.mp4', from: 0, to: film.frames, x: 0, w: 1 });

/** Fetch the first sharp clip, then the light copy of everything, then the rest, nearest first. */
async function fetchAll(player, take) {
  const mine = player.round;
  const lean = navigator.connection?.saveData;
  const away = (c) => Math.max(c.from - player.frame, player.frame - c.to, 0);
  let failures = 0;
  for (;;) {
    const waiting = player.sharp.filter((c) => !c.started).sort((a, b) => away(a) - away(b));
    const next = !player.light.started && waiting.length < player.sharp.length ? player.light : !lean && waiting[0];
    if (!next || mine !== player.round) break;
    next.started = true;
    try {
      const reply = await fetch(address(next.name));
      if (!reply.ok) throw new Error(`${next.name}: ${reply.status}`);
      const data = await reply.arrayBuffer();
      if (mine === player.round || next === player.light) await take(next, data);
    } catch (error) { console.warn(error); failures += 1; }
  }
  if (failures && !player.light.ready && !player.sharp.some((c) => c.ready)) throw new Error('no film');
}

const best = (player, frame) => player.sharp.find((c) => c.ready && frame >= c.from && frame < c.to)
  ?? (player.light.ready ? player.light : null);

/* ---------- decoding frames directly ---------- */

/** Find the frames inside an MP4 file (one H.264 track, as written by tools/prepare_film.py). */
function readFrames(buffer) {
  const view = new DataView(buffer);
  const type = (at) => String.fromCharCode(view.getUint8(at), view.getUint8(at + 1), view.getUint8(at + 2), view.getUint8(at + 3));
  const find = (name, start, end) => {
    for (let at = start; at + 8 <= end;) {
      let size = view.getUint32(at);
      let head = 8;
      if (size === 1) { size = Number(view.getBigUint64(at + 8)); head = 16; }
      if (type(at + 4) === name) return [at + head, at + size];
      at += size || end;
    }
    throw new Error(`no ${name}`);
  };
  let box = [0, buffer.byteLength];
  ['moov', 'trak', 'mdia', 'minf', 'stbl'].forEach((name) => { box = find(name, ...box); });
  const [describe] = find('stsd', ...box);
  const [entry, entryEnd] = find('avc1', describe + 8, box[1]);
  const [avcc, avccEnd] = find('avcC', entry + 78, entryEnd);
  const [size] = find('stsz', ...box);
  const [offset] = find('stco', ...box);
  const [chunk] = find('stsc', ...box);
  const [sync] = find('stss', ...box);

  const keys = new Set();
  for (let i = 0; i < view.getUint32(sync + 4); i += 1) keys.add(view.getUint32(sync + 8 + i * 4) - 1);
  const frames = [];
  const chunks = view.getUint32(offset + 4);
  const runs = view.getUint32(chunk + 4);
  for (let c = 1, run = 0; c <= chunks; c += 1) {
    while (run + 1 < runs && view.getUint32(chunk + 8 + (run + 1) * 12) <= c) run += 1;
    let at = view.getUint32(offset + 8 + (c - 1) * 4);
    for (let n = view.getUint32(chunk + 8 + run * 12 + 4); n > 0; n -= 1) {
      const bytes = view.getUint32(size + 12 + frames.length * 4);
      frames.push({ at, bytes, key: keys.has(frames.length) });
      at += bytes;
    }
  }
  const hex = (n) => view.getUint8(avcc + n).toString(16).padStart(2, '0');
  return { frames, config: { codec: `avc1.${hex(1)}${hex(2)}${hex(3)}`, description: new Uint8Array(buffer, avcc, avccEnd - avcc), optimizeForLatency: true } };
}

function makeReel(stage, { upright, wake, giveUp }) {
  const canvas = document.createElement('canvas');
  stage.querySelector('picture').after(canvas);
  const paint = canvas.getContext('2d', { alpha: false });
  const player = { frame: 0, round: 0, sharp: clipsFor(upright.matches), light: lightClip() };
  const KEEP = upright.matches ? 22 : 30; // decoded frames held ready
  const ready = new Map();                // `${clip name} ${frame}` -> { clip, frame, image }
  const coming = new Set();
  let decoder = null;
  let loaded = null;                      // the clip the decoder is set up for
  let busy = 0;
  let heading = 1;
  let speed = 0;                          // frames of film per millisecond, smoothed
  let last = 0;
  let turnaround = 40;                    // ms from asking for a stretch to having it, measured
  let shown = '';
  let stopped = false;

  const id = (clip, frame) => `${clip.name} ${frame}`;

  function open() {
    decoder = new VideoDecoder({
      output: async (picture) => {
        const [clip, frame] = [loaded, Math.round(picture.timestamp / 1000)];
        const name = id(clip, frame);
        try {
          const image = await createImageBitmap(picture);
          ready.get(name)?.image.close();
          ready.set(name, { clip, frame, image });
        } catch { /* a dropped frame is asked for again */ }
        picture.close();
        coming.delete(name);
        tidy();
        wake();
      },
      error: (error) => { console.warn(error); if (!stopped) { stopped = true; giveUp(); } },
    });
    loaded = null;
  }

  function tidy() {
    if (ready.size <= KEEP) return;
    const far = (r) => Math.abs(r.frame - player.frame) + ((r.frame - player.frame) * heading < 0 ? 6 : 0)
      + (r.clip === player.light && best(player, r.frame) !== player.light ? 1000 : 0);
    [...ready.entries()].sort((a, b) => far(b[1]) - far(a[1])).slice(0, ready.size - KEEP)
      .forEach(([name, r]) => { r.image.close(); ready.delete(name); });
  }

  /** The next stretch worth decoding: where the visitor will be by the time it is ready,
   *  then onwards, then what lies between, then a little behind. */
  function nextStretch() {
    const lead = Math.min(40, Math.round(speed * turnaround * 1.25));
    const skip = speed * turnaround > 7;    // moving faster than every frame can be decoded
    const order = [];
    for (let i = 0; i <= (skip ? 2 : 13); i += 1) order.push(lead + i * (skip ? 4 : 1));
    if (!skip) { for (let i = 0; i < lead; i += 1) order.push(i); order.push(-1, -2, -3, -4); }
    for (const step of order) {
      const frame = clamp(player.frame + step * heading, 0, film.frames - 1);
      const clip = best(player, frame);
      if (!clip) return null;
      let start = frame - clip.from;
      while (!clip.frames[start].key) start -= 1;
      // At speed one picture per group is plenty; otherwise decode the whole group.
      const goal = skip ? start + clip.from : frame;
      if (!ready.has(id(clip, goal)) && !coming.has(id(clip, goal))) {
        let end = start + 1;
        while (!skip && end < clip.frames.length && !clip.frames[end].key) end += 1;
        return { clip, start, end };
      }
    }
    return null;
  }

  function pump() {
    while (busy < 2 && !stopped) {
      const next = nextStretch();
      if (!next) return;
      const { clip, start, end } = next;
      if (loaded !== clip) {
        if (busy) return; // finish what is in hand before changing clips
        decoder.configure(clip.config);
        loaded = clip;
      }
      busy += 1;
      for (let i = start; i < end; i += 1) {
        const f = clip.frames[i];
        coming.add(id(clip, i + clip.from));
        decoder.decode(new EncodedVideoChunk({ type: f.key ? 'key' : 'delta', timestamp: (i + clip.from) * 1000, data: new Uint8Array(clip.data, f.at, f.bytes) }));
      }
      const asked = performance.now();
      decoder.flush().then(() => { turnaround += (performance.now() - asked - turnaround) * 0.2; busy -= 1; pump(); }, () => { busy = 0; });
    }
  }

  open();

  return {
    async load() {
      await fetchAll(player, async (clip, data) => {
        const { frames, config } = readFrames(data);
        if (!(await VideoDecoder.isConfigSupported(config)).supported) { stopped = true; giveUp(); return; }
        Object.assign(clip, { data, frames, config, ready: true });
        wake();
      });
    },
    turn() {
      player.round += 1;
      player.sharp = clipsFor(upright.matches);
      this.load().catch(() => {});
      wake();
    },
    resize(width, height) {
      const dense = Math.min(devicePixelRatio || 1, 2, 1920 / width);
      canvas.width = Math.round(width * Math.max(dense, 1));
      canvas.height = Math.round(height * Math.max(dense, 1));
      paint.imageSmoothingQuality = 'medium';
      shown = '';
    },
    /** Draw a frame through `see(clip)`, which gives the part to show as [x, y, w, h] shares, and the height to fill. */
    draw(frame, see) {
      const now = performance.now();
      const passed = clamp(now - last, 8, 100);
      last = now;
      if (frame !== player.frame) heading = Math.sign(frame - player.frame);
      speed += (Math.abs(frame - player.frame) / passed - speed) * 0.3;
      player.frame = frame;
      if (!stopped) pump();

      const clip = best(player, frame);
      let use = clip && ready.get(id(clip, frame));
      if (!use) { // nearest frame at hand, so the picture always moves with you
        let gap = Infinity;
        ready.forEach((r) => {
          const d = Math.abs(r.frame - frame) + (r.clip === player.light ? 0.5 : 0);
          if (d < gap) { gap = d; use = r; }
        });
      }
      if (!use) return false;
      const { part: [x, y, w, h], fill } = see(use.clip);
      const picture = `${id(use.clip, use.frame)} ${x.toFixed(4)} ${fill.toFixed(3)}`;
      if (picture !== shown) {
        const { width: iw, height: ih } = use.image;
        const tall = Math.round(canvas.height * fill);
        if (fill < 1) { paint.fillStyle = '#1f160c'; paint.fillRect(0, tall, canvas.width, canvas.height - tall); }
        paint.drawImage(use.image, x * iw, y * ih, w * iw, h * ih, 0, 0, canvas.width, tall);
        shown = picture;
      }
      stage.classList.add('is-live');
      return true;
    },
    close() { stopped = true; player.round += 1; if (decoder.state !== 'closed') decoder.close(); ready.forEach((r) => r.image.close()); ready.clear(); canvas.remove(); },
  };
}

/* ---------- video elements, for browsers without WebCodecs ---------- */

function makeTapes(stage, { upright, wake }) {
  const player = { frame: 0, round: 0, sharp: clipsFor(upright.matches), light: lightClip() };
  let front = null;
  let touched = false;

  // iPhones only paint a muted video's frames once it has been played after a touch.
  const prime = (clip) => clip.video?.play().then(() => { clip.video.pause(); clip.asked = -1; wake(); }).catch(() => {});
  addEventListener('touchend', () => {
    if (touched) return;
    touched = true;
    [player.light, ...player.sharp].forEach((clip) => { if (clip.ready) prime(clip); });
  }, { passive: true });

  function drop(clip) {
    if (!clip.video) return;
    if (front === clip) { front = null; stage.classList.remove('is-live'); }
    URL.revokeObjectURL(clip.video.src);
    clip.video.remove();
  }

  function seek(clip, frame) {
    // One seek at a time: asking again mid-seek is what makes scrubbed video freeze.
    if (clip.asked === frame || clip.video.seeking) return;
    clip.asked = frame;
    clip.video.currentTime = (frame - clip.from + 0.5) / film.fps;
  }

  return {
    async load() {
      await fetchAll(player, (clip, data) => new Promise((done, fail) => {
        const video = document.createElement('video');
        Object.assign(video, { muted: true, playsInline: true, preload: 'auto', disablePictureInPicture: true });
        Object.assign(clip, { video, asked: -1, at: -1 });
        video.addEventListener('loadeddata', () => { clip.ready = true; if (touched) prime(clip); wake(); done(); }, { once: true });
        video.addEventListener('error', () => { video.remove(); fail(new Error(`${clip.name}: cannot play`)); }, { once: true });
        video.addEventListener('seeked', () => { clip.at = clip.asked; wake(); });
        video.src = URL.createObjectURL(new Blob([data], { type: 'video/mp4' }));
        stage.querySelector('picture').after(video);
        video.load();
      }));
    },
    turn() {
      player.round += 1;
      player.sharp.forEach(drop);
      player.sharp = clipsFor(upright.matches);
      this.load().catch(() => {});
      wake();
    },
    resize() {},
    draw(frame, see) {
      player.frame = frame;
      const clip = best(player, frame);
      if (!clip) return false;
      seek(clip, frame);
      // Clips either side wait on their nearest edge, so crossing a join is only a swap.
      player.sharp.forEach((c) => { if (c.ready && c !== clip) seek(c, clamp(frame, c.from, c.to - 1)); });
      if (clip !== front && clip.at >= 0 && Math.abs(clip.at - frame) <= 3) {
        front?.video.classList.remove('is-front');
        clip.video.classList.add('is-front');
        front = clip;
        stage.classList.add('is-live');
      }
      [clip, front].forEach((c) => {
        if (!c) return;
        const { part: [x, , w], fill } = see(c);
        c.video.style.height = `${fill * 100}%`;
        c.video.style.objectPosition = `${w < 1 ? (x / (1 - w)) * 100 : 50}% 50%`;
      });
      return Boolean(front);
    },
    close() { player.round += 1; [player.light, ...player.sharp].forEach(drop); },
  };
}

/** options: { upright: MediaQueryList, wake(): something new can be drawn } */
export function makePlayer(stage, options) {
  let current;
  let size = null;
  const swap = () => { current.close(); current = makeTapes(stage, options); if (size) current.resize(...size); current.load().catch(options.lost); options.wake(); };
  const direct = 'VideoDecoder' in window && 'EncodedVideoChunk' in window && !/[?&]tapes\b/.test(location.search);
  current = direct ? makeReel(stage, { ...options, giveUp: swap }) : makeTapes(stage, options);
  return {
    load: () => current.load(),
    turn: () => current.turn(),
    resize: (...to) => { size = to; current.resize(...to); },
    draw: (...what) => current.draw(...what),
  };
}
