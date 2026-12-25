# The whole fig tree

A scroll world for Diptyque Philosykos. The visitor walks through a painted Mediterranean fig grove by scrolling, forward or backward, past leaf, fruit and wood to the bottle. A student-made digital study.

## Run locally

This is a static site with no build step. From the project folder, run:

```sh
python3 -m http.server 4173
```

Then open <http://localhost:4173>.

## How it works

- **No video is scrubbed.** The page holds 59 sharp key pictures and, between each pair, a small map of how the paint moves. The graphics card (WebGL 2) draws the exact in-between picture for any scroll position, so equal scroll always gives equal movement, in both directions.
- **The crossing** from the fig to the old tree is a band of fig leaves cut from the project's own paintings. It rises with the scroll, with one scene above it and the next below, so every stopping point is a finished picture. It replaces the orchard run in the export, which is motion-blurred and cross-dissolved.
- **Words** rise from behind the strip at the speed of the scroll, rest, and leave upward.
- **The strip** along the bottom is both the navigation and the progress line: each place stands where it is in the walk.
- With reduced motion, without JavaScript or WebGL 2, or if the pictures cannot load, the page becomes paintings and text.

| File | What it holds |
| --- | --- |
| `index.html` | All the words, in reading order |
| `styles.css` | The strip, the words over the picture, and the still version of the page |
| `script.js` | The plan of the walk (length, places, crossing), words, and travel between places |
| `painter.js` | Draws the picture for any point in the walk |
| `world.js` | Facts about the pictures. Written by the script below; do not edit by hand |
| `public/media/world/` | Key pictures (`wide`, `tall` for upright phones, `small` to start quickly), `movement.webp` and `leaves.webp` |

To make the walk longer or shorter, or move a place, change the numbers at the top of `script.js`.

## Change the film

Replace `public/media/philosykos-journey.mp4`, list the usable stretches in `SHOTS` at the top of `tools/prepare_world.py`, then run:

```sh
pip install numpy opencv-python-headless onnxruntime
python3 tools/prepare_world.py --upscaler realesr-general-x4v3.onnx
```

It needs no other tools. The upscaler is optional: it is the BSD-licensed `realesr-general-x4v3` model in ONNX form, it makes the pictures crisper, and it takes about 15 minutes on a 4-core machine. Without it the script takes under a minute. If the subject moves, adjust `LOOK_FIG` and `LOOK_TREE` in `script.js`, which keep it in view on phones, and check the picture numbers used as stills in `index.html`.

## Media

`philosykos-journey.mp4` is the user-provided Magnific export `pikaso-untitled-project-2026-10-05.mp4`, kept as provided. The key pictures are taken from it and upscaled; the original plays only on the reduced-motion page. The leaves in `leaves.webp` are cut from the user-generated oil paintings `fig-detail.jpg`, `fig-path.jpg` and `fig-close.jpg`.

The typeface is GFS Neohellenic by the Greek Font Society, cut down to Latin and renamed under the SIL Open Font License (`public/fonts/OFL.txt`).

## Research

The brief records five references: the required Scroll World skill plus four other interactive or scroll-led experiences. It also summarizes the connected Magnific MCP model catalog and its frame/resolution options. The site uses Diptyque’s official Philosykos Eau de Parfum description for the product language and scent cues.

## Project plan

The concept, audience, visual direction, technical plan and reference research are in [`docs/creative-brief.md`](docs/creative-brief.md).

## Publish

Repository: <https://github.com/ps786586785857867978/philosykos-scroll-world><br>
Live site: <https://ps786586785857867978.github.io/philosykos-scroll-world/>

The GitHub Actions workflow in `.github/workflows/pages.yml` deploys the site on each push to `main`. On first publish, set the repository’s Pages build source to **GitHub Actions** if GitHub has not enabled it automatically. The live URL may take a few minutes to become available after the first deployment.

On Vercel, `vercel.json` serves the project from its root. Without it, Vercel would serve only the `public/` folder and the page would not be found.
