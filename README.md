# Philosykos · A walk through the fig grove

[Live website](https://ps786586785857867978.github.io/philosykos-scroll-world/) · [GitHub repository](https://github.com/ps786586785857867978/philosykos-scroll-world)

One green fig ripens as you start to scroll. Walk over the hill, through the orchard and down the old tree to a bottle of Philosykos. Reverse your scroll to retrace the same path.

This independent student project explores the scent of a whole fig tree through a continuous camera move. **Four scenes and three transitions** form the walk. The last scene has two stops, one at the trunk and one at the bottle.

| [First tree](https://ps786586785857867978.github.io/philosykos-scroll-world/#first-tree) | [The hill](https://ps786586785857867978.github.io/philosykos-scroll-world/#hill) | [Orchard](https://ps786586785857867978.github.io/philosykos-scroll-world/#orchard) | [Old tree](https://ps786586785857867978.github.io/philosykos-scroll-world/#old-tree) | [The bottle](https://ps786586785857867978.github.io/philosykos-scroll-world/#bottle) |
| --- | --- | --- | --- | --- |
| ![A green fig](public/grove/1.webp) | ![Valley](public/grove/2.webp) | ![Orchard path](public/grove/3.webp) | ![Sunlit trunk](public/grove/4.webp) | ![Bottle on the stone](public/grove/5.webp) |
| Frame 0 | 218 | 391 | 632 | 899 |

## From Magnific to Blender

**I made the original version in Magnific.** I created a painted journey through the fig grove, stitched the scenes together in the Magnific editor and connected the 1920 × 1080 export to the scroll position. In early tests, the camera barely moved or the view jumped at the join. I revised the descent along the trunk and timed the coconut’s roll to lead into the bottle reveal.

[Original Magnific video from the first commit](https://github.com/ps786586785857867978/philosykos-scroll-world/blob/ae2af20160f8363c5bdc0d7fb6f72d634ce14545/public/media/philosykos-journey.mp4) · [Original transition workflow](https://github.com/ps786586785857867978/philosykos-scroll-world/blob/2e5d6ad6791fc9a4e948832d6b7728ef219a9495/docs/creative-brief.md#generation-and-transition-note) · [Magnific MCP research](https://github.com/ps786586785857867978/philosykos-scroll-world/blob/2e5d6ad6791fc9a4e948832d6b7728ef219a9495/docs/creative-brief.md#magnific-mcp-notes)

**For the live version, I rebuilt the grove in Blender.** Keeping the trees, path and bottle in one 3D scene gave me control over how the camera moves between them.

- **One continuous camera path** keeps the trees and horizon aligned under the same evening light. Each clip ends on the same rendered frame that starts the next, so the view lines up when scrolling in either direction.
- **More precise animation** lets the fig ripen and split on the branch. The coconut’s shadow follows it across the stone without dragging the stone’s texture along with it.
- **Separate landscape and portrait renders** let the player follow the opening fig on narrow screens and widen the view for the bottle reveal.

The [transition study](docs/transitions.md) shows the first move through the canopy and compares all three joins in both orientations.

## Experience the walk

Scroll or swipe in either direction. Choose a chapter name, numbered marker, arrow or walking cue to move between stops. The four walks share a cruising speed, with gentle starts and stops. The camera gives the fig time to ripen and open before moving past the tree. Longer shortcuts and replay pick up speed. Touch, scroll or press a key to take control again.

Left and right arrows move between stops. Home and End go to the first tree and the bottle. **Scent notes** links each note to a view. Escape closes either dialog. At the end, **Discover the fragrance** opens the official product page and **Walk again** retraces the route.

## How I used Python and Codex

The live site runs in your browser using **HTML, CSS and vanilla JavaScript**. JavaScript maps your scroll position to a frame in the film. Scroll up and the same sequence plays in reverse. **Visitors don’t need to install Python.**

I used Codex to help develop the site and run Python scripts during production and testing.

- **Local preview** — I ran a temporary web server on my computer to try the site before publishing it.
- **Video analysis** — I compared the last frame of each clip with the first frame of the next, checked sharpness at stops and measured camera movement to even out the pace.
- **Quality checks** — I scanned the films for blank frames and sudden changes in brightness that could look like flashes. I also checked that local links pointed to files in the repository.

## Optional local preview

Open `index.html` in Chrome for a local preview using native video. For the progressive player, run the following command at the repository root and visit [localhost](http://127.0.0.1:4189/).

```sh
python3 -m http.server 4189 --bind 127.0.0.1
```

No build, API key or generation service is required. GitHub Pages serves the version on `main`. Reviewing another branch locally leaves the live site unchanged.

## How scrolling drives the film

1. [script.js](script.js) uses [motion.js](public/grove/motion.js) to map scroll distance to positions 0–899. The player gives more scroll distance to frames with more visible movement, especially on the turn toward the old tree. Manual scrolling and chapter navigation follow the same curve in both directions.
2. [frames.js](public/grove/frames.js) lists 900 whole positions and 360 additional samples near the stops. Each pair of adjacent MP4s shares an endpoint. The player displays it once and keeps the text, framing and progress indicator in sync with the picture.
3. [player.js](player.js) uses WebCodecs to decode nearby groups of up to six samples. It keeps the last picture visible until the next is ready. Browsers without WebCodecs use native HTML video. At 30 encoded samples per second, the native seek time is the local sample index divided by 30, with a small offset into the frame.
4. The opening poster and small WOFF2 fonts load first. The four lightweight clips cover the whole walk. On GitHub Pages, browsers with WebCodecs can download short sections of the original video around the camera and reuse them when you scroll back. Reduced motion uses five stills with the same controls and no video requests.
5. When movement stops, the canvas holds one frame. A light sharpening filter compensates for browser scaling at any stop, including pauses between chapters. The original depth of field remains visible in the background.

| Delivery | Resolution | Size of all four original films | Fallback |
| --- | --- | ---: | --- |
| Landscape | 1600 × 900 | 70.5 MB | Five WebP stills |
| Portrait and square | 720 × 900 | 32.3 MB | Five WebP stills |

### Lighter video during buffering

On a first visit, the player can **use a lighter video while the original buffers, then switch back to the original**. The four lightweight clips total 4.5 MB for landscape or 3.8 MB for portrait. They cover the entire route so the opening film doesn't hold up the later scenes. Both versions share the same camera positions. The picture can look softer until the original catches up.

Each chapter has a full-size still for its landing. For a pause between chapters, the player [requests just the missing bytes for that exact frame](production/README.md#loading-on-a-slow-connection) as the camera settles. It can pause preview downloads and resume them from the same byte. Nearby stops often share a keyframe, so a small adjustment may need only one extra sample.

The amount transferred depends on where you go, how long you stay and which frames are already buffered. A new stop can still take time to reach full detail on a slow connection. Browsers without WebCodecs and servers without byte ranges may load whole films.

If the page loads slowly or you scroll faster than the clips arrive, the player can use a smaller file with 88 frames from across the walk. This lets you keep moving in either direction while the regular clips load. Motion can look less fluid during that time. The extra file adds about 0.7 MB for landscape or 0.6 MB for portrait only when needed.

## Process and sources

- [Creative brief, scene plan and reference study](docs/creative-brief.md)
- [Blender transition checks and a reusable Magnific MCP workflow](docs/transitions.md)
- [Blender source, encoding and playback](production/README.md)
- [Image, model and type credits](public/grove/CREDITS.md)
- [Original Magnific site and source code](https://github.com/ps786586785857867978/philosykos-scroll-world/tree/ba12d1d5d59e2b86d986218ce62e438271188e96)

The [Scroll World reference](https://github.com/oso95/scroll-world) informed the matched frames and scrubbing approach.

## Reproduce the checks

Run these from the repository root with FFmpeg, ffprobe, Python 3, NumPy and OpenCV installed.

```sh
python3 tests/continuity.py
python3 tests/previews.py
python3 tests/media.py
python3 tests/approach.py
python3 tests/pace.py
python3 tests/retiming.py
```

`pace.py` checks the source films for isolated jumps. Its optional `--constant-speed` diagnostic reports the original camera acceleration and exceeds the old uniform-speed limits. `retiming.py` measures movement over equal scroll intervals with the [playback timing](production/README.md#motion-and-framing) applied, across six screen shapes.

For browser checks, use Node.js, Playwright and Google Chrome with the local server running. Install Playwright if needed with `npm install --no-save --no-package-lock playwright`. Set `SITE_URL` to test a different server.

```sh
node tests/walk.cjs
node tests/fallbacks.cjs
node tests/sweep.cjs
PHONE=1 node tests/sweep.cjs
node tests/landings.cjs
PHONE=1 node tests/landings.cjs
node tests/holds.cjs
node tests/loading.cjs
node tests/recovery.cjs
node tests/gestures.cjs
FAST=1 node tests/gestures.cjs
SLOW=1 node tests/gestures.cjs
node tests/stops.cjs
PHONE=1 node tests/stops.cjs
```

The walkthrough covers desktop, mobile, landscape, reduced motion, unavailable video, rotation, history and interrupted navigation. The fallback tests compare actual native video times around all three joins. The sweeps check that drawn frames move in order. The landing tests measure pace, easing and single-frame reversals. The hold test compares edge contrast and brightness in screenshots of all five stops and four intermediate frames on desktop and a high-density phone viewport.

The preview check compares every lighter frame with its original and verifies their timestamps. The loading test suspends the full-size downloads after their first six samples. It checks that the player restores the original picture at each pause in both directions. It then gives the first film a larger buffer and checks that the next film starts loading early.

The recovery test lets the first original time out while you are in the orchard. It checks that scrolling back still reaches the right frame in the lighter clip and that the original returns at the same position after one retry.

The gesture tests start with an empty browser cache and simulate a 5 Mbps connection. They scroll directly through the scenes, pause briefly and change direction. They measure gaps between visible frames, how far the picture trails the scroll position and whether the last frame returns to full detail.

The `SLOW=1` gesture test uses 1 Mbps and checks that the smaller file covering all four scenes loads first. The stop test measures nine pauses from the last scroll input to the sharp original, checking the decoded width, frame number and byte requests. Its default speed is 5 Mbps. Set `MBPS=1` or `MBPS=15` to try other speeds. For these tests set `SITE_URL` to a server that supports HTTP byte ranges, such as the live GitHub Pages deployment.
