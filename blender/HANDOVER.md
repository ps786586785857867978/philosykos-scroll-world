# Handover: the fig grove walk in Blender

Read `CLAUDE.md` in the main folder first. It holds the owner's rules and the table of the five stops.

The animation is finished and live: on 29 December 2026 the owner approved putting the films, stills and `frames.js` on `main` (commit `b83fe61`). This `blender/` folder is only on this branch. This branch holds a newer phone part 1, where the fig opens while it is still on a phone's screen (`1-p.mp4`, `1-p.webp` and `frames.js`, commit `bb16ecb`). The owner has seen the clip and chose not to publish it yet. The three files belong together. Nothing more goes to `main` without the owner's clear yes.

## Where it stands

| Piece | State |
| --- | --- |
| Grove, trees, grass, stone, bottle, coconut, open fig | Built |
| Camera path, ripening fig, rolling coconut | Built |
| Stills of all five stops | Shown to the owner, see `pictures/` |
| Final film, wide (1600 x 900) | Finished, four parts, 70.5 MB |
| Final film, tall (720 x 900) | Finished, four parts, 32.3 MB |
| Ten stills and `frames.js` | Made, same names and format as before |

**There is no single `.blend` file of the walk.** `scan/world.py` builds the scene from scripts each time, and moves the camera, fig and coconut frame by frame. There are no keyframes. The owner approved the timing on a rough clip of the whole walk, and the full render after it.

**The lossless copies are not saved here.** They live in `scan/master2/` (about 1.4 GB, ignored by git) and are lost with the machine that rendered them. Any other size or compression needs a new render: roughly 10 hours for the wide film and 5 for the tall one on 4 cores.

## What the owner has decided

- **The website's code and text stay as they are.** Only the videos, stills and `public/grove/frames.js` get replaced, with the same names and format.
- **The story:** first tree, hill, orchard alley, old tree, bottle.
- **One fig only**, on its own tree. Green and closed while the page rests. It ripens to violet and splits open only as the camera sets off, never before.
- **The alley is already built and stays as it is.** It leads to the final tree. No branch, fruit or anything else hangs in it.
- **The grass holds still.** The same blades from frame to frame, no flicker.
- **The light** is one low golden evening sun. No flash look, no dull colours, nothing like a video game.
- **The bottle** is a modelled stand-in with a simplified label. The owner agreed to use it.
- **Show stills or a short clip before any long render.** Check everything for faults first.

## Files

| Path | What it is |
| --- | --- |
| `scan/world.py` | Builds the whole grove and renders frames |
| `scan/walk.py` | The camera path. Stops at frames 0, 218, 391, 632 and 899 of 900. `TALL` is the upright framing |
| `scan/first.py` | The opening tree |
| `scan/props.py` | Final tree, stone, bottle, coconut, and the fig's ripening (`age_at`, `split_at`) |
| `kit/`, `tree/tree.py` | Shared modelling and materials: figs, leaves, bark, bottle |
| `scan/lab/` | Turns rendered frames into finished pictures and film |
| `scan/assemble.py`, `scan/review.py` | Make the site's videos, stills and `frames.js` from the finished parts; join the parts into one video |
| `scan/get.py`, `scan/list`, `scan/list2` | Where the scanned models came from |
| `pictures/` | Stills shown to the owner |

## Running it

Needs Linux, Python 3.13, `gcc`, `ffmpeg` and about 11 GB of free memory. Run one heavy job at a time: two at once ran out of memory on a 15 GB machine.

```bash
./setup.sh
```

One still, here the hill:

```bash
./run.sh scan/world.py --frames 218 --w 1600 --h 900 --spp 38
```

The film, part by part. It stops after each part so it can be checked, and carries on where it left off:

```bash
./run.sh scan/lab/serial.py w 7000
```

Use `n` instead of `w` for the tall version.

## How the film is made, and why

1. Blender renders one ray per quarter pixel, about 28 seconds a frame on 4 cores. `LIGHT` in `walk.py` lists the frames. Only calm stretches of the first part skip every second one: a picture without rays of its own shows grain and broken leaf edges where leaves pass close to the camera.
2. `scan/lab/light.py` and `gather5.c` put the rays of neighbouring frames back in the scene and view them from the exact camera. This gives each picture enough light.
3. `film2.py` cleans, adds lens blur and colour, and steadies the ground.

The reason is time. An ordinary render with 64 rays per pixel would take roughly 7 to 8 minutes a frame, or about 110 hours for 900 frames on 4 cores. That is an estimate, not a measurement. With a faster machine or a graphics card, an ordinary render is simpler and safer.

## Faults found in the first part, and their fix

The first finished part (fig to hill) was not good enough to show:

- background visible through the fig, around frames 44 to 54
- thin grid lines on the trunk, around frames 100 to 130
- stripes on the leaves at the top left, around frames 206 to 218

All three came from step 2, not from the Blender scene. `gather5.c` and the fig rule in `light.py` (`places`, `like`) fix them. The finished first part no longer shows them.

A fourth fault turned up there: grain and eaten edges on the leaves nearest the camera, frames 125 to 153, on every picture without rays of its own. `LIGHT` in `walk.py` now covers those frames.

A fifth fault showed in the last part: while the coconut rolled, its shadow broke into pale streaks where it touches the stone. The cleaning step carries the coconut's light along as it turns and took a ring of stone with it. `places()` in `lab/light.py` now uses only the light of the same moment there until the coconut stands still (frame 862).

A sixth fault was in the tall film only: the fig opened on the wide picture's timing and had already slid out of the narrow one when it did, so phones never saw the red inside. `GONE` in `walk.py` holds the frame at which it leaves each picture (56 wide, 38 tall), and it is fully open by then. `SPLIT` holds how far it opens (.40 wide, .26 tall): that much earlier, the camera looks straight along the front and back splits, and with a wider opening the hills showed through the fig. The first correction used 48 and is the version that went live in `b83fe61`: right for the full 720 pixels, but a tall phone shows only the middle 416 of them, so the fig still left before the red showed. Check the tall film at phone size, not only in full. The wide film is unchanged.

## Changed in the scene since the stills in `pictures/`

All of these are in the finished film.

- The long branch at the top left of the hill is gone, at the owner's request. It was nearly six metres long.
- The branch beside the fig no longer looks like a knot at frames 44 to 54. The camera looks straight along its far part, so its bends piled up. `first.py` now keeps that part calmer.
- Two round leaves by the trunk, around frames 66 to 98, looked like unripe figs. `lone_leaf` in `props.py` hides them.

## Export

`scan/assemble.py leg w|n part 26` for each of the eight parts, then `scan/assemble.py index` for the stills and `frames.js`. Copy `scan/release/grove/` over `public/grove/` and keep `CREDITS.md`.

Two parts meet in the same picture at each stop, so that one picture gets extra data in both files. Do not give extra data to the whole group of six around it: the player unpacks the group in one go, and paused for about a tenth of a second at every stop when that was tried.

## Tests

Run on the finished files with the site's own code unchanged:

| Test | Result |
| --- | --- |
| `media.py`, `approach.py` | Pass |
| `sweep.cjs`, wide and `PHONE=1` | Pass |
| `landings.cjs`, wide and `PHONE=1` | Pass with a longer time limit, see below |
| `walk.cjs`, all five modes | Pass with a longer time limit, see below |
| `pace.py` | Fails |

The 12 second limit in `landings.cjs` and `walk.cjs` is too short for the jump between the bottle and the first tree on a machine without a graphics card. The old films stop there too. The tests in the repository are unchanged; they were run from copies with a longer limit.

`pace.py` asks for one constant speed, as the old film had (9% variation). The new camera, on the timing the owner approved, varies by 68%: slow at the stops, fastest where it turns to the final tree (frames 600 to 625, up to 43 pixels a frame wide and 58 tall). To even it out, spread that turn over more frames in `KEYS` in `walk.py` and render the end of part 3 and the start of part 4 again.

## For whoever finishes the site

- `public/grove/CREDITS.md` still lists the models of the old film. The new one uses only what is under Credits below.
- `README.md` still gives the old sizes, 89 MB wide and 36 MB tall. They are now 70.5 and 32.3 MB.

## Known mismatches with the site's text

- The orchard caption about sap on a broken stem has no matching picture any more.
- The mountains are not Mount Pelion.
- The flowers are orange, not poppy red.

## Credits

- Trees, grass, flowers, stone, ground, bark and sky: [Poly Haven](https://polyhaven.com), CC0.
- Fig leaf photographs, modified, from iNaturalist, CC BY: [Martin Kalfatovic](https://www.inaturalist.org/photos/214942300) and [Daniel Cahen](https://www.inaturalist.org/photos/91700261). They must stay credited.
- The Diptyque and Philosykos names and the label design belong to Diptyque. The label here was redrawn for a student project.
