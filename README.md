# The whole fig tree

A scroll world for Diptyque Philosykos. The visitor walks through a painted Mediterranean fig grove by scrolling, forward or backward, past leaf, fruit and wood to the bottle. A student-made digital study.

## Run locally

This is a static site with no build step. From the project folder, run:

```sh
python3 -m http.server 4173
```

Then open <http://localhost:4173>.

## How it works

- The film fills the screen for the whole page. Native scroll position decides which frame shows.
- Scroll distance follows how much the picture moves, so still passages do not feel stuck and fast ones do not fly past.
- The strip along the bottom is both the navigation and the progress line: each place stands where it is in the walk.
- With reduced motion, without JavaScript, or if the film cannot load, the page becomes paintings and text.

| File | What it holds |
| --- | --- |
| `index.html` | All the words, in reading order |
| `styles.css` | The strip, the words over the film, and the still version of the page |
| `script.js` | Loading, scrubbing, words and travel between places |
| `film.js` | Pacing, clip and place positions. Written by the script below; do not edit by hand |
| `public/media/film/` | Clips and stills. Also written by the script |

## Change the film

Replace `public/media/philosykos-journey.mp4`, set the places and cuts at the top of `tools/prepare_film.py`, then run:

```sh
pip install numpy opencv-python-headless
python3 tools/prepare_film.py
```

It needs `ffmpeg` and takes a minute or two. To change only how long the walk is, edit `TRAVEL` (screens of scroll) or the reading room given to each place in `BEATS`. If the subject moves, adjust `LOOK` in `script.js`, which keeps it in view on phones.

## Media

`philosykos-journey.mp4` is the user-provided Magnific export `pikaso-untitled-project-2026-10-05.mp4`, kept as provided. The site serves clips made from it and plays the original only on the reduced-motion page. Two of the four user-generated oil paintings (`grove-wide.jpg`, `fig-detail.jpg`) also appear there.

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
