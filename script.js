import film from './film.js';

const root = document.documentElement;
const mediaUrl = (name) => `./public/media/film/${name}?v=${film.version}`;
const $ = (selector) => document.querySelector(selector);
const clamp = (v, lo = 0, hi = 1) => Math.min(hi, Math.max(lo, v));
const smooth = (v) => { const x = clamp(v); return x * x * (3 - 2 * x); };

/** Read a value from a sorted list of [x, y] points, straight lines between them. */
function along(points, x) {
  let i = 1;
  while (i < points.length - 1 && points[i][0] < x) i += 1;
  const [x0, y0] = points[i - 1];
  const [x1, y1] = points[i];
  return y0 + (y1 - y0) * clamp((x - x0) / (x1 - x0));
}

/* What to keep in view when the picture is cropped at the sides (phones):
   [film frame, horizontal position in the full picture, 0 left to 1 right]. */
const LOOK = [[0, 0.52], [74, 0.5], [128, 0.53], [149, 0.56], [235, 0.6], [262, 0.67], [325, 0.67], [357, 0.585], [385, 0.5], [458, 0.5]];

const FOLLOW = 110; // ms the camera takes to catch up with the scroll; higher is floatier

function walk() {
  const stage = $('.stage');
  const first = $('.first');
  const line = $('.map-line i');
  const stops = [...document.querySelectorAll('.stop')];
  const upright = matchMedia('(max-aspect-ratio: 4/5)');
  const frameAt = film.pace.map(([frame, at]) => [at, frame]);

  const beats = [...document.querySelectorAll('.beat')].map((el) => ({
    el,
    id: el.id,
    words: el.querySelector('.words'),
    at: { start: 0, scent: 1 }[el.id] ?? film.beats[el.id],
  }));

  root.style.setProperty('--screens', film.screens);
  stops.forEach((stop) => {
    stop.style.setProperty('--at', beats.find((b) => `#${b.id}` === stop.hash).at);
  });

  /* ---------- size ---------- */

  let width, height, run, panel;
  let pos = 0;

  function measure() {
    // The walk is `screens + 1` screens tall. Reading the height from CSS (lvh) rather than
    // innerHeight means a phone's address bar sliding away does not move the film.
    const screen = $('.walk').offsetHeight / (film.screens + 1);
    const resized = run && Math.abs(screen * film.screens - run) > 1;
    width = stage.clientWidth;
    height = stage.clientHeight;
    run = screen * film.screens;
    panel = upright.matches ? $('.beat-scent .words').offsetHeight : 0;
    if (resized) scrollTo({ top: pos * run, behavior: 'instant' });
  }

  /* ---------- film ----------
     `small` is a light copy of the whole film, ready almost at once. The sharp clips
     arrive behind it, nearest first, and take over wherever they are ready. Each is
     fetched whole, so seeking never waits on the network or on server range support. */

  const makeClip = (src, from, to, x, w) => ({ src, from, to, x, w, video: null, ready: false, asked: -1, shown: -1 });
  const small = makeClip('small.mp4', 0, film.frames, 0, 1);
  let sharp = [];
  let front = null;
  let touched = false;
  let failures = 0;

  function chooseSharp() {
    sharp.forEach((clip) => { clip.dropped = true; discard(clip); });
    sharp = film.clips.map((c, i) => (upright.matches
      ? makeClip(`tall-${i + 1}.mp4`, c.from, c.to, c.tallX, film.tallW)
      : makeClip(`wide-${i + 1}.mp4`, c.from, c.to, 0, 1)));
  }

  function discard(clip) {
    if (!clip.video) return;
    if (front === clip) { front = null; stage.classList.remove('is-live'); }
    URL.revokeObjectURL(clip.video.src);
    clip.video.remove();
  }

  async function load(clip) {
    clip.started = true;
    const reply = await fetch(mediaUrl(clip.src));
    if (!reply.ok) throw new Error(`${clip.src}: ${reply.status}`);
    const blob = await reply.blob();
    if (clip.dropped) return;
    const video = document.createElement('video');
    video.muted = true;
    video.playsInline = true;
    video.preload = 'auto';
    video.disablePictureInPicture = true;
    clip.video = video;
    await new Promise((done, fail) => {
      video.addEventListener('loadeddata', done, { once: true });
      video.addEventListener('error', () => fail(new Error(`${clip.src}: cannot play`)), { once: true });
      video.addEventListener('seeked', () => { clip.shown = clip.asked; wake(); });
      video.src = URL.createObjectURL(blob);
      stage.append(video);
      video.load();
    });
    clip.ready = true;
    if (touched) prime(clip);
    wake();
  }

  async function loadAll() {
    const lean = navigator.connection?.saveData;
    for (;;) {
      const frame = along(frameAt, pos);
      const away = (c) => Math.max(c.from - frame, frame - c.to, 0);
      const next = !small.started ? small
        : !lean && sharp.filter((c) => !c.started).sort((a, b) => away(a) - away(b))[0];
      if (!next) break;
      try { await load(next); } catch (error) {
        console.warn(error);
        failures += 1;
        discard(next);
      }
    }
    if (failures && !small.ready && !sharp.some((c) => c.ready)) becomeStill();
  }

  // iPhones only paint a muted video's frames once it has been played after a touch.
  function prime(clip) {
    clip.video?.play().then(() => { clip.video.pause(); clip.asked = -1; wake(); }).catch(() => {});
  }

  function seek(clip, frame) {
    // One seek at a time. Asking again mid-seek is what makes scrubbed video freeze;
    // the `seeked` event wakes the loop, which then asks for wherever we are by then.
    if (clip.asked === frame || clip.video.seeking) return;
    clip.asked = frame;
    clip.video.currentTime = (frame - clip.from + 0.5) / film.fps;
  }

  function frameUp(el, x, w, look, settle) {
    const tall = height - panel * settle;
    el.style.height = `${tall}px`;
    const scale = Math.max(width / (w * 1920), tall / 1080);
    const spare = w * 1920 * scale - width;
    const left = clamp((look - x) * 1920 * scale - width / 2, 0, Math.max(spare, 0));
    el.style.objectPosition = `${spare > 1 ? (left / spare) * 100 : 50}% 50%`;
  }

  function drawFilm(at) {
    const frame = Math.round(along(frameAt, at));
    const look = along(LOOK, along(frameAt, at));
    const settle = smooth(((at - 1) * film.screens + 1.15) / 0.75); // the last picture drawing back, upright screens only
    const best = sharp.find((c) => c.ready && frame >= c.from && frame < c.to) ?? (small.ready ? small : null);

    if (!front) frameUp(first, upright.matches ? film.clips[0].tallX : 0, upright.matches ? film.tallW : 1, look, settle);
    if (!best) return;

    seek(best, frame);
    frameUp(best.video, best.x, best.w, look, settle);
    // Clips either side wait on their nearest edge, so crossing a join is only a swap.
    sharp.forEach((c) => { if (c.ready && c !== best) seek(c, clamp(frame, c.from, c.to - 1)); });

    if (best !== front && best.shown >= 0 && Math.abs(best.shown - frame) <= 3) {
      front?.video.classList.remove('is-front');
      best.video.classList.add('is-front');
      stage.classList.add('is-live');
      front = best;
    }
  }

  /* ---------- words and map ---------- */

  function drawWords(at) {
    beats.forEach((beat) => {
      const d = (at - beat.at) * film.screens; // screens past this beat
      let show = smooth((0.62 - Math.abs(d)) / 0.3);
      if (beat.id === 'start') show = smooth((0.6 - d) / 0.42);
      if (beat.id === 'scent') show = smooth((d + (panel ? 0.62 : 0.95)) / 0.4);
      if (show === beat.show) return;
      beat.show = show;
      beat.el.style.opacity = show;
      beat.el.classList.toggle('is-here', show > 0.5);
      // Words sit on the ground, so they come closer as you walk up to and past them.
      beat.words.style.transform = `scale(${1 + clamp(d, -0.7, 0.7) * (beat.id === 'scent' ? 0 : 0.07)})`;
    });

    line.style.transform = `scaleX(${at})`;
    let here = null;
    beats.forEach((beat) => { if (beat.id !== 'path' && at >= beat.at - 0.5 / film.screens) here = beat.id; });
    if (here !== walk.here) {
      walk.here = here;
      stops.forEach((stop) => {
        if (stop.hash === `#${here}`) stop.setAttribute('aria-current', 'true');
        else stop.removeAttribute('aria-current');
      });
    }
  }

  /* ---------- loop: runs only while something is moving ---------- */

  let running = false;
  let last = 0;

  function tick(now) {
    if (!root.classList.contains('walking')) return;
    const goal = clamp(scrollY / run);
    pos += (goal - pos) * (1 - Math.exp(-Math.min(now - last, 64) / FOLLOW));
    last = now;
    if (Math.abs(goal - pos) < 0.00004) pos = goal;
    drawFilm(pos);
    drawWords(pos);
    running = pos !== goal;
    if (running) requestAnimationFrame(tick);
  }

  function wake() {
    if (running) return;
    running = true;
    last = performance.now() - 16;
    requestAnimationFrame(tick);
  }

  /* ---------- going somewhere from the map ---------- */

  let trip = 0;

  function travel(id) {
    const beat = beats.find((b) => b.id === id);
    if (!beat) return;
    const from = scrollY;
    const to = beat.at * run;
    const time = clamp(700 + (Math.abs(to - from) / run) * film.screens * 260, 700, 3200);
    const start = performance.now();
    const mine = ++trip;
    const step = (now) => {
      if (mine !== trip) return;
      const t = clamp((now - start) / time);
      const eased = t < 0.5 ? 4 * t ** 3 : 1 - (-2 * t + 2) ** 3 / 2;
      scrollTo({ top: from + (to - from) * eased, behavior: 'instant' });
      if (t < 1) requestAnimationFrame(step);
      else beat.el.focus({ preventScroll: true });
    };
    requestAnimationFrame(step);
  }

  const jump = (id) => {
    const beat = beats.find((b) => b.id === id);
    if (beat) { trip += 1; scrollTo({ top: beat.at * run, behavior: 'instant' }); }
  };

  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || !root.classList.contains('walking')) return;
    event.preventDefault();
    history.replaceState(null, '', link.hash);
    travel(link.hash.slice(1));
  });
  // Any scroll of your own takes over from a trip straight away.
  ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach((type) => {
    addEventListener(type, () => { trip += 1; }, { passive: true, capture: true });
  });
  // Tabbing to a link in words you have not reached yet takes you there.
  beats.forEach((beat) => beat.el.addEventListener('focusin', (event) => {
    if (event.target !== beat.el && !beat.el.classList.contains('is-here')) jump(beat.id);
  }));

  addEventListener('touchend', () => {
    if (touched) return;
    touched = true;
    [small, ...sharp].forEach((clip) => { if (clip.ready) prime(clip); });
  }, { passive: true });
  addEventListener('scroll', wake, { passive: true });
  addEventListener('resize', () => { measure(); wake(); });
  addEventListener('hashchange', () => jump(location.hash.slice(1)));
  upright.addEventListener('change', () => { chooseSharp(); measure(); wake(); loadAll(); });

  document.fonts?.ready.then(() => { measure(); wake(); });
  measure();
  chooseSharp();
  if (location.hash) jump(location.hash.slice(1));
  pos = clamp(scrollY / run);
  wake();
  loadAll();
}

/** The page without the walk: paintings and text, and the film to play if wanted. */
function becomeStill() {
  root.classList.remove('walking');
  document.querySelectorAll('.beat, .words').forEach((el) => el.removeAttribute('style'));
  const play = $('.play');
  play.hidden = false;
  play.addEventListener('click', () => {
    const video = document.createElement('video');
    Object.assign(video, { src: './public/media/philosykos-journey.mp4', controls: true, muted: true, playsInline: true, className: 'still' });
    video.setAttribute('aria-label', 'The painted walk from the fig grove to a bottle of Philosykos');
    $('#start .still').replaceWith(video);
    play.hidden = true;
    video.focus();
    video.play().catch(() => {});
  }, { once: true });
}

if (root.classList.contains('walking')) walk();
else becomeStill();

matchMedia('(prefers-reduced-motion: reduce)').addEventListener('change', () => location.reload());
