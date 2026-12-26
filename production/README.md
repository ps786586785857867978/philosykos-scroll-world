# Building the grove

All web media is included. This offline workflow is only for changing the photography. The full Blender sources and their linked scan libraries travel separately from the published site.

## Inputs

Use Blender 5.3.1, the three supplied archives unpacked together, Python 3.12 with NumPy, OpenCV and OpenEXR, a C++17 compiler and FFmpeg with libx264. Start in an empty scratch directory and set these paths to the project, the unpacked grove and the Blender executable.

```sh
export SITE="/absolute/path/to/philosykos-scroll-world"
export GROVE_DIR="/absolute/path/to/philosykos-blender"
export BLENDER="/absolute/path/to/blender"
export PYTHONPATH="$GROVE_DIR"
P="$SITE/production"
mkdir -p renders
```

## Edit the animation

```sh
"$BLENDER" -b --factory-startup --disable-autoexec "$GROVE_DIR/grove_scenes.blend" --python-exit-code 1 -P "$P/animate.py"
```

This saves a new `Philosykos motion.blend` beside the source. It contains five overlapping shots with local camera moves, global frame numbers and a keyframed coconut. Scrub the fifth scene from frame 395 to 441. The shell's orientation is determined by distance along the stone and a 45 mm rolling radius. Ray tests against the stone set the height of the scanned mesh. Keep the six linked libraries beside the file.

The site uses the transforms in `motion.py`. Change the shared values there and rebuild both the editable file and the web media. Hand edits to the copy are independent of this build.

## Web production

```sh
for i in 1 2 3 4 5; do
  samples=12
  if [ "$i" = 5 ]; then samples=22; fi
  "$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$P/plate.py" -- "$i" 1600 "$samples" renders || exit 1
done
"$BLENDER" -b --factory-startup --disable-autoexec --python-exit-code 1 -P "$P/roll.py"
python3 "$P/develop.py" 1 2 3 4 5
c++ -O3 -std=c++17 -fPIC -shared "$P/project.cpp" -o project.so
python3 "$P/encode.py" 1
# Inspect renders/test*.jpg and renders/m*.jpg before continuing.
python3 "$P/encode.py" 2 3 4
```

For the five still views, the supplied scene builder reassembles the original placements with fewer unique crown meshes, limits texture sizes and renders one scene at a time. The web settings are intended for an 8 GB Mac. The last plate omits the coconut so it can move independently. The separate shell pass uses the actual 3D scan, the scene lighting and a transparent background. Its contact shadow is approximated during compositing.

The supplied finishing transform uses the Cycles mist and noisy-image passes. In addition, the depth pass allows a small forward camera movement across the visible surfaces of each shot. The near branch has its own layer. A single depth surface keeps the transparent glass and label aligned. A moving, softly feathered transition through the light joins the five locations. This is a sequence of short camera moves, not a reconstruction of every metre of intervening terrain. The portrait movies are reframed along a separate path from the same renders. The two encodes of each join share the same source frame before lossy compression.

Do not deploy the uncompressed EXRs, Python dependencies or Blender libraries to Pages. See [asset credits](../public/grove/CREDITS.md).
