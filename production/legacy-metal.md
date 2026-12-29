# Earlier Metal render · Archived production notes

The website ships with both finished desktop and portrait movies. Only use this workflow to change the footage. The Blender project and all intermediates stay outside the deployed site.

## Structure

The original five locations have independent, camera-dependent planting. A single walk needs permanent geometry between landmarks. The shared `route.py` lays out a shorter, approximately 93 metre hillside, the orchard, the stone and a 900-frame camera spline. The last part of the track uses a macro lens and settles on the product. `animate.py` rolls the scanned coconut using its contact with the actual stone. `continuous.py` builds an editable Blender scene and exports those same rolling transforms.

The Metal renderer draws the terrain, three-dimensional vegetation, stone, coconut, fruit and glass from every camera position. Its two depth maps approximate direct shadows and sky occlusion. The bottle uses a Cycles rendering projected onto the matching geometry for refraction and label detail. The camera travels continuously across all chapter boundaries. The portable web player only needs the exported movies, stills and frame index.

## Timing and staging

The five website stops use frames 0, 218, 391, 632 and 899. Add one for Blender. The camera follows a smoothed curve through the hill and the orchard. The timing curve in `route.py` redistributes frames using the measured motion of the pilot render. It eases down for the close-up. The chapter buttons ease up to cruising speed and slow down at the destination. Native scroll follows the document without snapping. Both stop on exact source frames.

The fruiting limb starts under the main fork of the first tree. Its two side shoots carry scanned leaves, and short stalks connect the figs at separate leaf joints. The main limb shares the trunk’s bark and shading in the web render. The geometry is defined in `details.py`. Each shoot, stalk and leaf is editable in Blender. After reopening the saved scene, `verify_route.py` checks the connections from the instanced trunk through both fruit stalks and each of the 17 new leaf stems.

[The Rutgers guide to figs](https://extension.rutgers.edu/fs1198) describes where the main crop grows. [This close-up of figs on a branch](https://sikovni.zahradnici.sk/clanky/ako-spravne-pestovat-figovnik) and [this short-stalked fig](https://naturehills.com/collections/fig-trees) informed the placement. All fruit and leaf meshes come from the supplied Blender assets.

At a chapter click the camera accelerates for up to 800 ms and slows for the same time at arrival. `samples.py` samples the integrated velocity curve at 60 Hz for adjacent stops. It evaluates new 3D camera poses along the original route. The encoder combines these with the 900 master poses, then writes a map from sample index to master time in `frames.js`. For the last 38 frames, `route.py` uses measured image displacement to remove a second slowdown after the coconut settles. The endpoint remains unchanged.

The clearing stays in the scene at a distance. A rise in the ground and the viewing angle reveal the stone as the path bends left. The rock and leaf arrangement in `details.py` masks the coconut until it rolls in during frames 816–862. Keep the flowers in the background focus pass to avoid sharp silhouettes in the defocused image. Portrait framing changes the amount of scenery that moves across the screen. The second render adjusts the timing between landmarks for the narrower field of view, holds the same stops and widens the lens for the final approach.

## Tools and paths

Use an Apple Silicon Mac with Metal and the command line developer tools, Blender 5.3.1, Python with NumPy, OpenCV and OpenEXR, and FFmpeg with ffprobe and libx264. Unpack all three archives together. Work in a separate scratch folder. The assembly script writes a new `Philosykos grove walk.blend` next to the original. Back up any changes to that copy before rebuilding.

```sh
export SITE="/absolute/path/to/philosykos-scroll-world"
export GROVE_DIR="/absolute/path/to/Philosykos-Blender"
export BLENDER="/absolute/path/to/Blender.app/Contents/MacOS/Blender"
export PYTHONPATH="$GROVE_DIR"
P="$SITE/production"
mkdir -p renders trip cine
```

## Source geometry and camera

```sh
"$BLENDER" -b --factory-startup --disable-autoexec "$GROVE_DIR/grove_scenes.blend" --python-exit-code 1 -P "$P/extract.py"
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$P/plate.py" -- 5 1600 22 renders
python3 "$P/develop.py" 5
python3 "$P/route.py"
python3 "$P/pack.py"
python3 "$P/details.py"
"$BLENDER" -b --factory-startup --disable-autoexec "$GROVE_DIR/grove_scenes.blend" --python-exit-code 1 -P "$P/continuous.py"
"$BLENDER" -b --factory-startup --disable-autoexec "$GROVE_DIR/Philosykos grove walk.blend" --python-exit-code 1 -P "$P/verify_route.py"
```

The Blender viewport uses linked library assets. The offline renderer clusters vertices for the trees and flowers, builds tapered grass blades, and uses the original packed textures and sky. This keeps memory reasonable on an 8 GB Mac. Blender edits are independent of regeneration. Adjust the shared camera or planting definitions in `route.py` and rebuild both copies to keep them in sync.

## Preview and render

```sh
clang++ -O3 -std=c++17 -fobjc-arc -framework Metal -framework Foundation "$P/film.mm" -o film
./film "$P/grove.metal" 2560 4 0 899 40 | python3 "$P/grade.py" 2560 4 0 899 40
# Inspect the samples in cine before rendering every frame.
./film "$P/grove.metal" 3200 4 0 899 1 | python3 "$P/grade.py" 3200 4 0 899 1
PORTRAIT=1 ./film "$P/grove.metal" 2560 4 0 899 1 | PORTRAIT=1 python3 "$P/grade.py" 2560 4 0 899 1
last=$(python3 "$P/samples.py")
INBETWEEN=1 ./film "$P/grove.metal" 3200 4 0 "$last" 1 | INBETWEEN=1 python3 "$P/grade.py" 3200 4 0 "$last" 1
INBETWEEN=1 PORTRAIT=1 ./film "$P/grove.metal" 2560 4 0 "$last" 1 | INBETWEEN=1 PORTRAIT=1 python3 "$P/grade.py" 2560 4 0 "$last" 1
python3 "$P/encode.py" 1 2 3 4 index
python3 "$SITE/tests/media.py"
python3 "$SITE/tests/pace.py" --constant-speed
python3 "$SITE/tests/approach.py"
```

The render parameters are width, MSAA sample count, first frame, last frame and frame interval. The grade downsamples to 1600 × 900, applies background defocus from the focus pass and keeps exposure fixed. Portrait framing follows the same timeline. The encoder writes H.264 without B-frames and an IDR every six frames. Always regenerate `public/grove/frames.js` with the movies. Its byte offsets and decoder configuration are specific to those files.
