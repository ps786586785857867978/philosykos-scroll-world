# Philosykos · A walk through the fig grove

A student project following the scent of a fig tree from the first leaves to the perfume bottle. Scroll forward or backward through five connected Blender views. The coconut rolls along the stone and out of frame as the bottle comes into focus.

[Repository](https://github.com/ps786586785857867978/philosykos-scroll-world) · [GitHub Pages](https://ps786586785857867978.github.io/philosykos-scroll-world/)

## Preview

Run `python3 -m http.server 4189 --bind 127.0.0.1` from the repository root and visit [the local site](http://127.0.0.1:4189/). No build or API keys are required. The Pages workflow publishes the root HTML, CSS, JS, icon and public folder after a push to main.

## Controls

Scroll or swipe in either direction. Choose a chapter to go straight to its still frame. Use the lower arrows or the walking cue to travel through one segment. Wheel or touch input interrupts that movement. Left and right arrow keys jump between stops. Home and End go to the first tree and the bottle. The notes panel links to the locations that illustrate each fragrance note. Escape closes either panel.

## Playback

Four 30 fps H.264 clips cover frames 0–450. Every adjacent pair uses the same source frame at its join. Each stop has a separate WebP still. The player draws decoded frames to one canvas and groups scroll events by animation frame. A decoder gets one outstanding seek at a time. When it finishes, the player checks the latest requested frame and discards results from an obsolete segment. A direct jump uses the chapter still so it never has to decode the intervening sections.

Desktop movies are 1600 × 900 with a keyframe every eight frames. Portrait movies are 720 × 900 with a keyframe every four frames and a separate framing path. The current clip and nearby clips load as local blobs. Reduced motion skips movie requests entirely. The same stills provide the fallback for unavailable videos. No audio is included.

## Sources and production

- [Current creative brief, chapter map and original research](docs/creative-brief.md)
- [Blender and encoding workflow](production/README.md)
- [Credits for modified scans and photographs](public/grove/CREDITS.md)
- [Scroll World by oso95](https://github.com/oso95/scroll-world) informed the matched endpoints, close keyframes, portrait treatment and decoder scheduling. This implementation uses the supplied Blender project and its own player.
- Cormorant Garamond and DM Sans are bundled under the SIL Open Font License in public/type.

The original painted version remains available at commit `ba12d1d`. The current version uses staged camera moves and depth-assisted transitions between the five Blender views. The moving coconut is a separate Cycles render of the animated scan.

## Browser checks

With Playwright installed and Chrome available, run `node tests/walk.cjs` while the local server is running. Set SITE_URL to test another deployment and SHOTS to an existing directory to keep screenshots.

Run `python3 tests/media.py` with NumPy and OpenCV installed to decode both sets of clips, check frame counts and sizes, screen for blank frames and compare the joins.
