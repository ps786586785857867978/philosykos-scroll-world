/* The scroll method follows https://github.com/oso95/scroll-world (MIT, (c) 2026 cyw):
   real filmed clips that meet on consecutive frames, held in memory, with scroll
   driving time and a short glide between the two. player.js shows the frames. */

import film from './film.js';
import { makePlayer } from './player.js';

const root = document.documentElement;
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
const LOOK = [[0, 0.52], [74, 0.5], [128, 0.53], [150, 0.56], [238, 0.62], [258, 0.67], [290, 0.67], [318, 0.585], [345, 0.5], [415, 0.5]];

const SCREENS = 5.2; // length of the walk in screens of scroll, about 3.3 seconds of film each
const GLIDE = 84;    // ms the camera takes to catch up with the scroll (0.18 per frame at 60 Hz)

function walk() {
  const stage = $('.stage');
  const first = $('.first');
  const line = $('.map-line i');
  const motes = $('.motes');
  const stops = [...document.querySelectorAll('.stop')];
  const upright = matchMedia('(max-aspect-ratio: 4/5)');
  const lastFrame = film.frames - 1;

  const beats = [...document.querySelectorAll('.beat')].map((el) => ({
    el,
    id: el.id,
    words: el.querySelector('.words'),
    at: { start: 0, scent: 1 }[el.id] ?? { ...film.places, path: 196 }[el.id] / lastFrame,
  }));

  root.style.setProperty('--screens', SCREENS);
  stops.forEach((stop) => {
    stop.style.setProperty('--at', beats.find((b) => `#${b.id}` === stop.hash).at);
  });

  /* ---------- size ---------- */

  let width, height, screenHeight, run, panel;
  let pos = 0;

  function measure() {
    // The walk is SCREENS + 1 screens tall. Reading the height from CSS (lvh) rather than
    // innerHeight means a phone's address bar sliding away does not move the film.
    const screen = $('.walk').offsetHeight / (SCREENS + 1);
    const resized = run && Math.abs(screen * SCREENS - run) > 1;
    width = stage.clientWidth;
    height = stage.clientHeight;
    run = screen * SCREENS;
    screenHeight = screen;
    player.resize(width, height);
    panel = upright.matches ? $('.beat-scent .words').offsetHeight + $('.strip').offsetHeight : 0;
    if (resized) scrollTo({ top: pos * run, behavior: 'instant' });
  }

  /* ---------- film ---------- */

  const player = makePlayer(stage, { upright, wake, lost: becomeStill });
  const start = { x: upright.matches ? film.clips[0].tallX : 0, w: upright.matches ? film.tallW : 1 };

  /** Which part of a clip's picture to show, as shares of it, and how much of the height to fill. */
  function framing(at) {
    const look = along(LOOK, at * lastFrame);
    const settle = smooth(((at - 1) * SCREENS + 0.95) / 0.6); // the last picture drawing back, upright screens only
    const tall = height - panel * settle;
    const scale = Math.max(width / 1920, tall / 1080);
    const w = width / (1920 * scale);
    const h = tall / (1080 * scale);
    return (clip) => ({
      part: [clamp((look - w / 2 - clip.x) / clip.w, 0, 1 - w / clip.w), (1 - h) / 2, w / clip.w, h],
      fill: tall / height,
    });
  }

  function drawFilm(at) {
    const see = framing(at);
    if (!stage.classList.contains('is-live')) {
      const { part: [x, , w] } = see(start);
      first.style.objectPosition = `${w < 1 ? (x / (1 - w)) * 100 : 50}% 50%`;
    }
    player.draw(Math.round(at * lastFrame), see);
  }

  /* ---------- words and map ---------- */

  function drawWords(at) {
    beats.forEach((beat) => {
      const d = (at - beat.at) * SCREENS; // screens past this beat
      let show = smooth((0.38 - Math.abs(d)) / 0.13); // gone before the next words arrive
      if (beat.id === 'start') show = smooth((0.4 - d) / 0.2);
      if (beat.id === 'scent') show = smooth((d + (panel ? 0.42 : 0.6)) / 0.2);
      if (show === beat.show) return;
      beat.show = show;
      beat.el.style.opacity = show;
      beat.el.classList.toggle('is-here', show > 0.5);
      // Words drift gently against the camera, and rest once you arrive at the bottle.
      const drift = beat.id === 'scent' ? Math.max(-d, 0) : -d;
      beat.words.style.transform = `translate3d(0, ${(drift * 0.09 * screenHeight).toFixed(1)}px, 0)`;
    });

    line.style.transform = `scaleX(${at})`;
    motes.style.transform = `translate3d(0, ${(-at * 70).toFixed(2)}%, 0)`;
    let here = null;
    beats.forEach((beat) => { if (at >= beat.at - 0.4 / SCREENS) here = beat.id; });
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
    pos += (goal - pos) * (1 - Math.exp(-Math.min(now - last, 64) / GLIDE));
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
    const time = clamp(900 + (Math.abs(to - from) / run) * SCREENS * 620, 900, 3600);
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

  addEventListener('scroll', wake, { passive: true });
  addEventListener('resize', () => { measure(); wake(); });
  addEventListener('hashchange', () => jump(location.hash.slice(1)));
  upright.addEventListener('change', () => { player.turn(); measure(); wake(); });

  document.fonts?.ready.then(() => { measure(); wake(); });
  scatter(motes);
  measure();
  if (location.hash) jump(location.hash.slice(1));
  pos = clamp(scrollY / run);
  wake();
  player.load().catch((error) => { console.warn(error); becomeStill(); });
}

/** Dust in the evening sun: a few specks that drift on their own and slide by as you move. */
function scatter(motes) {
  for (let i = 0; i < 26; i += 1) {
    const mote = document.createElement('i');
    const r = (n) => ((Math.sin((i + 1) * n) * 43758.5453) % 1 + 1) % 1; // same scatter every visit
    mote.style.cssText = `left:${r(12.9) * 100}%;top:${r(78.2) * 100}%;--size:${(2 + r(37.7) * 5).toFixed(1)}px;`
      + `--glow:${(0.25 + r(4.4) * 0.5).toFixed(2)};animation-duration:${(9 + r(9.1) * 14).toFixed(1)}s;animation-delay:${(-r(5.5) * 20).toFixed(1)}s`;
    motes.append(mote);
  }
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
