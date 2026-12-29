# Philosykos · A walk through the fig grove

[Live website](https://ps786586785857867978.github.io/philosykos-scroll-world/) · [GitHub repository](https://github.com/ps786586785857867978/philosykos-scroll-world)

One green fig ripens as you start to scroll. Walk over the hill, through the orchard and down the old tree to a bottle of Philosykos. Reverse your scroll to retrace the same path.

This independent student project explores the scent of a whole fig tree through a continuous camera move. **Four scenes and three transitions** form the walk. The last scene has two stops, one at the trunk and one at the bottle.

| [First tree](https://ps786586785857867978.github.io/philosykos-scroll-world/#first-tree) | [The hill](https://ps786586785857867978.github.io/philosykos-scroll-world/#hill) | [Orchard](https://ps786586785857867978.github.io/philosykos-scroll-world/#orchard) | [Old tree](https://ps786586785857867978.github.io/philosykos-scroll-world/#old-tree) | [The bottle](https://ps786586785857867978.github.io/philosykos-scroll-world/#bottle) |
| --- | --- | --- | --- | --- |
| ![A green fig](public/grove/1.webp) | ![Valley](public/grove/2.webp) | ![Orchard path](public/grove/3.webp) | ![Sunlit trunk](public/grove/4.webp) | ![Bottle on the stone](public/grove/5.webp) |
| Frame 0 | 218 | 391 | 632 | 899 |

## Experience the walk

Scroll or swipe in either direction. A chapter name or numbered marker takes you to a stop. The lower arrows and the walking cue move more slowly. Touch, scroll or press a key to take control again.

Left and right arrows move between stops. Home and End go to the first tree and the bottle. **Scent notes** links each note to a view. Escape closes either dialog. At the end, **Discover the fragrance** opens the official product page and **Walk again** retraces the route.

## Preview this branch

Open `index.html` in Chrome for a local preview using native video. For the progressive player, run the following command at the repository root and visit [localhost](http://127.0.0.1:4189/).

```sh
python3 -m http.server 4189 --bind 127.0.0.1
```

No build, API key or generation service is required. GitHub Pages serves the version on `main`. Reviewing another branch locally leaves the live site unchanged.

## How scrolling drives the film

1. [script.js](script.js) maps the distance down the document to a position from 0 to 899. A damped response softens wheel movement. Guided navigation gives the opening split and the sharp turn toward the old tree a little more time.
2. [frames.js](public/grove/frames.js) lists 900 whole positions and 360 additional samples near the stops. Each pair of adjacent MP4s shares an endpoint. The player displays it once and keeps the text, framing and progress indicator in sync with the picture.
3. [player.js](player.js) streams the current file, decodes nearby groups of six samples with WebCodecs and retains the last picture while the next is loading. Native HTML video handles browsers without WebCodecs. At 30 encoded samples per second, the native seek time is the local sample index divided by 30, with a small offset into the frame.
4. The page preloads the opening poster, loads neighbouring clips as needed and chooses media by orientation. Reduced motion uses five stills with the same controls and no video requests. If a clip fails or a download stalls, the story can still reach the ending.

| Delivery | Resolution | Four silent H.264 files | Fallback |
| --- | --- | ---: | --- |
| Landscape | 1600 × 900 | 70.5 MB | Five WebP stills |
| Portrait and square | 720 × 900 | 32.3 MB | Five WebP stills |

## Process and sources

- [Creative brief, scene plan and reference study](docs/creative-brief.md)
- [First transition, six annotated join measurements and Magnific MCP workflow](docs/transitions.md)
- [Blender source, encoding and playback](production/README.md)
- [Image, model and type credits](public/grove/CREDITS.md)
- [Original painted Magnific prototype](https://github.com/ps786586785857867978/philosykos-scroll-world/tree/ba12d1d)

The [Scroll World reference](https://github.com/oso95/scroll-world) informed the matched frames and scrubbing approach. The finished films use a continuous Blender camera. The earlier Magnific export remains available in the repository history.

## Reproduce the checks

Run these from the repository root. The media checks use FFmpeg, ffprobe and Python 3. The last three Python commands also need NumPy and OpenCV.

```sh
python3 tests/continuity.py
python3 tests/media.py
python3 tests/approach.py
python3 tests/pace.py
```

The Blender camera accelerates around the old tree and settles on the label. The pace test reports variation and checks for isolated jumps against nearby frames. The original uniform-speed limits are available with `python3 tests/pace.py --constant-speed`. The current render exceeds those limits. The [production guide](production/README.md) explains the difference.

For browser checks, use Node.js, Playwright and Google Chrome with the local server running. Install Playwright if needed with `npm install --no-save --no-package-lock playwright`. Set `SITE_URL` to test a different server.

```sh
node tests/walk.cjs
node tests/fallbacks.cjs
node tests/sweep.cjs
PHONE=1 node tests/sweep.cjs
node tests/landings.cjs
PHONE=1 node tests/landings.cjs
```

The walkthrough covers desktop, mobile, landscape, reduced motion, unavailable video, rotation, history and interrupted navigation. The fallback tests compare actual native video times around all three joins. The sweeps check that drawn frames move in order. The landing tests measure easing and single-frame reversals.
