import world from './world.js';
import { makePainter } from './painter.js';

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

/* ---------- the walk, measured in screens of scroll ----------
   Movement is spread evenly, so the same turn of the wheel always moves you
   the same amount. Change LENGTH to make the whole walk longer or shorter. */

const LENGTH = 7;
const PLACES = { start: 0, leaf: 1.05, fruit: 2.05, wood: 4.75, scent: LENGTH };
const CROSSING = [2.45, 4.05];                    // the band of leaves enters, and has gone
const FIG = [[0, 0], [3.3, world.shots.fig.moved.at(-1)]];
const TREE = [[2.6, 0], [LENGTH, world.shots.tree.moved.at(-1)]];

// What to keep in view when the sides are cropped (phones): [movement, 0 left to 1 right].
const LOOK_FIG = [[0, 0.52], [300, 0.5], [628, 0.53]];
const LOOK_TREE = [[0, 0.62], [160, 0.66], [332, 0.66], [628, 0.52], [760, 0.5], [972, 0.5]];

const FOLLOW = 45;   // ms the picture takes to catch up: enough to hide a jerky wheel, no more
const REST = 0.2;    // screens for which words stand still, either side of their place

function walk() {
  const stage = $('.stage');
  const canvas = $('.stage canvas');
  const line = $('.map-line i');
  const stops = [...document.querySelectorAll('.stop')];
  const upright = matchMedia('(max-aspect-ratio: 4/5)');
  const beats = [...document.querySelectorAll('.beat')].map((el) => (
    { el, id: el.id, at: PLACES[el.id], words: el.querySelector('.words') }));

  let painter = null;
  try { painter = makePainter(canvas, { upright, wake }); } catch (error) { console.warn(error); }
  if (!painter) { becomeStill(); return; }

  root.style.setProperty('--screens', LENGTH);
  stops.forEach((stop) => stop.style.setProperty('--at', PLACES[stop.hash.slice(1)] / LENGTH));

  /* ---------- size ---------- */

  let height, screen, panel;
  let pos = 0; // screens walked

  function measure() {
    // One screen is read from CSS (lvh), not innerHeight, so a phone's address bar
    // sliding away does not move the picture.
    const now = $('.walk').offsetHeight / (LENGTH + 1);
    const resized = screen && Math.abs(now - screen) > 1;
    screen = now;
    height = stage.clientHeight;
    painter.resize(stage.clientWidth, height);
    panel = upright.matches ? $('.beat-scent .words').offsetHeight : 0;
    beats.forEach((beat) => { beat.key = null; });
    if (resized) scrollTo({ top: pos * screen, behavior: 'instant' });
  }

  /* ---------- drawing ---------- */

  function drawPicture() {
    const fig = along(FIG, pos);
    const tree = along(TREE, pos);
    const settle = smooth((pos - LENGTH + 0.95) / 0.65); // the last picture drawing back, upright screens only
    const result = painter.draw({
      fig: { moved: fig, look: along(LOOK_FIG, fig) },
      tree: { moved: tree, look: along(LOOK_TREE, tree) },
      crossing: clamp((pos - CROSSING[0]) / (CROSSING[1] - CROSSING[0])),
      room: height - panel * settle,
    });
    if (result.whole) stage.classList.add('is-live');
    return result.more;
  }

  function drawWords() {
    beats.forEach((beat) => {
      const d = pos - beat.at; // screens past this place
      const past = Math.max(d - REST, 0);
      const before = beat.id === 'scent' && panel ? 0 : Math.max(-d - REST, 0);
      // Words travel at exactly the speed of the scroll: up from behind the strip, a rest, then away.
      const key = Math.abs(d) > 1.2 ? 'away' : `${past.toFixed(4)} ${before.toFixed(4)} ${panel ? d.toFixed(3) : ''}`;
      if (key === beat.key) return;
      beat.key = key;
      let show = key === 'away' ? 0 : 1 - smooth((past - 0.02) / 0.24);
      if (before) show = Math.min(show, 1 - smooth((before - 0.12) / 0.3));
      if (beat.id === 'scent' && panel) show = smooth((d + 0.5) / 0.3);
      beat.el.style.opacity = show;
      beat.el.style.visibility = show ? 'visible' : '';
      beat.el.classList.toggle('is-here', show > 0.5);
      beat.words.style.transform = `translate3d(0, ${((before - past) * screen).toFixed(2)}px, 0)`;
    });

    line.style.transform = `scaleX(${pos / LENGTH})`;
    let here = null;
    beats.forEach((beat) => { if (pos >= beat.at - 0.5) here = beat.id; });
    if (here === walk.here) return;
    walk.here = here;
    stops.forEach((stop) => {
      if (stop.hash === `#${here}`) stop.setAttribute('aria-current', 'true');
      else stop.removeAttribute('aria-current');
    });
  }

  /* ---------- loop: runs only while something is changing ---------- */

  let running = false;
  let last = 0;
  let slow = 0; // frames in a row that came late

  function tick(now) {
    if (!root.classList.contains('walking')) return;
    const goal = clamp(scrollY / screen, 0, LENGTH);
    slow = now - last > 24 ? slow + 1 : 0;
    if (slow > 9) { painter.lighten(); slow = 0; }
    pos += (goal - pos) * (1 - Math.exp(-Math.min(now - last, 64) / FOLLOW));
    last = now;
    if (Math.abs(goal - pos) * screen < 0.1) pos = goal;
    const more = drawPicture();
    drawWords();
    running = pos !== goal || more;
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
    const to = beat.at * screen;
    const time = clamp(600 + (Math.abs(to - from) / screen) * 320, 600, 2800);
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
    if (!(id in PLACES)) return;
    trip += 1;
    scrollTo({ top: PLACES[id] * screen, behavior: 'instant' });
  };

  document.addEventListener('click', (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link || !root.classList.contains('walking')) return;
    event.preventDefault();
    travel(link.hash.slice(1));
    history.replaceState(null, '', link.hash);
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
  upright.addEventListener('change', () => { painter.turn(); measure(); wake(); });
  document.fonts?.ready.then(() => { measure(); wake(); });

  measure();
  if (location.hash) jump(location.hash.slice(1));
  pos = clamp(scrollY / screen, 0, LENGTH);
  drawWords();
  wake();
  painter.load().catch((error) => { console.warn(error); becomeStill(); });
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
