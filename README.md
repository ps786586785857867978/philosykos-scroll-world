# The whole fig tree

A scroll world for Diptyque Philosykos. The visitor walks through a painted Mediterranean fig grove by scrolling, forward or backward, past leaf, fruit and wood to the bottle. A student-made digital study.

## Run locally

This is a static site with no build step. From the project folder, run:

```sh
python3 -m http.server 4173
```

Then open <http://localhost:4173>.

## How it works

- The film fills the screen for the whole page. Native scroll position decides which frame shows, with a short glide between the two. The method follows [oso95/scroll-world](https://github.com/oso95/scroll-world): filmed clips that meet on consecutive frames, held in memory, about 3.3 seconds of film per screen of scroll.
- `player.js` decodes frames directly (WebCodecs) a little ahead of where the visitor is heading, so the picture keeps up with the scroll in both directions. Browsers without WebCodecs use video elements instead. Add `?tapes` to the address to see that version.
- The line along the bottom is both the navigation and the progress line: each place stands where it is in the walk.
- With reduced motion, without JavaScript, or if the film cannot load, the page becomes paintings and text.

| File | What it holds |
| --- | --- |
| `index.html` | All the words, in reading order |
| `styles.css` | The map, the words over the film, and the still version of the page |
| `script.js` | Length of the walk, words, and travel between places |
| `player.js` | Loading the clips and showing any frame at once |
| `film.js` | Clip and place positions. Written by the script below; do not edit by hand |
| `public/media/film/` | Clips and stills. Also written by the script |

To make the walk longer or shorter, change `SCREENS` at the top of `script.js`.

## The film

`public/media/philosykos-journey.mp4` is the user-provided Magnific export `pikaso-untitled-project-2026-10-05.mp4`, kept as provided. `tools/prepare_film.py` makes the clips from it:

```sh
pip install numpy opencv-python-headless
python3 tools/prepare_film.py
```

It needs `ffmpeg` and takes about two minutes. It leaves the colours as exported, drops repeated frames, thins out a second in which nothing moves, and repairs one join: the export cross-dissolves from the valley into the orchard, which shows as a double exposure when you stop on it. Those frames are replaced by a camera move built from the film's own footage, in which the orchard rises in front of the valley. The numbers at the top of the script belong to this export; check them again for a new film.

The four user-generated oil paintings are kept in `public/media`. One of them, `grove-wide.jpg`, opens the reduced-motion page.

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
