# Philosykos · A walk through the fig grove

A student project following the scent of a fig tree from the first leaves to the perfume bottle. Scroll forward or backward along a single camera track through the Blender grove. A coconut rolls into view from behind a rock and settles beside the perfume.

[Repository](https://github.com/ps786586785857867978/philosykos-scroll-world) · [GitHub Pages](https://ps786586785857867978.github.io/philosykos-scroll-world/)

## Preview

Run `python3 -m http.server 4189 --bind 127.0.0.1` from the repository root and visit [the local site](http://127.0.0.1:4189/). No build or API keys are required. The Pages workflow publishes the root HTML, CSS, JS, icon and public folder after a push to main.

## Controls

Scroll or swipe in either direction. Choose a chapter to travel to it. Use the lower arrows or the walking cue for a slower, guided walk through one segment. Wheel or touch input interrupts that movement. Left and right arrow keys move between stops. Home and End go to the first tree and the bottle. The notes panel links to the locations that illustrate each fragrance note. Escape closes either panel.

## Playback

The camera starts beside a ripe fig growing from the fork of the first tree. It travels up and over the crest, through the orchard and down to the bottle. Native scroll position maps to 900 frames at 30 fps. Chapter controls animate that same scroll position. Manual gestures cancel the guided motion. A damped response softens individual mouse wheel ticks. Guided travel eases into and out of each selected chapter, holding its exact frame until the next gesture. The canvas and text are updated together, using the frame that was actually drawn.

The footage is split for delivery at frames 218, 391 and 632. Adjacent clips share a single source frame at each join. H.264 keyframes are spaced six frames apart. On a secure site or localhost, supported browsers can start decoding groups of frames using WebCodecs as the bytes arrive. A small cache keeps nearby samples available in both directions. Browsers without WebCodecs seek in the same movies with HTML video. Chapter stills support entry, reduced motion and unavailable movies. A reduced-motion preference skips all movie requests.

Desktop video is 1600 × 900. Portrait video uses a 720 × 900 crop that follows the path. The portrait camera follows the same route with its own speed adjustment between stops. Its lens widens for the arrival at the stone. The full route transfers about 69 MB of desktop video or 28 MB of portrait video. No audio is included.

## Sources and production

- [Current creative brief, chapter map and original research](docs/creative-brief.md)
- [Blender and encoding workflow](production/README.md)
- [Credits for modified scans and photographs](public/grove/CREDITS.md)
- [Scroll World by oso95](https://github.com/oso95/scroll-world) informed the matched endpoints, close keyframes, portrait treatment and decoder scheduling. This implementation uses the supplied Blender project and its own player.
- Cormorant Garamond and DM Sans are bundled under the SIL Open Font License in public/type.

The original painted version remains available at commit `ba12d1d`. The current version builds a unified world from the supplied linked Blender assets. Metal renders each frame offline, with a Cycles texture for the glass and label. The camera, vegetation and rolling coconut share the same world coordinates.

## Browser checks

With Playwright installed and Chrome available, run `node tests/walk.cjs` while the local server is running. Set SITE_URL to test another deployment and SHOTS to an existing directory to keep screenshots.

Run `python3 tests/media.py` with NumPy and OpenCV installed to decode both sets of clips, check frame counts and sizes, screen for blank frames and compare the joins.

Run `python3 tests/pace.py` to estimate the variation in visible motion across the main walk. It uses optical flow to compare groups of 25 frames, checks for sudden jumps and tests the final slowdown separately.

Run `node tests/landings.cjs` to check acceleration and deceleration, exact stops, and single-frame movement on both sides of chapter boundaries. Set `PHONE=1` for the portrait layout.

Run `node tests/sweep.cjs` to scroll down and back at speed. Set `PHONE=1` for the portrait test. It records every source drawn to the canvas, checks direction, fails if a still is inserted during motion and reports the time between draws. The rotation test in `walk.cjs` deliberately blocks the final portrait still to exercise the matching video frame.
