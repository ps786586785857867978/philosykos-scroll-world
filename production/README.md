# Producing the final walk

The [Blender source at the film export](https://github.com/ps786586785857867978/philosykos-scroll-world/tree/215858c96f5f179ff1a27da159309c6b48d74215/blender) and the [finished web assets](../public/grove/) are separate. The website only needs the second set. The rendered films entered the website at [b83fe61](https://github.com/ps786586785857867978/philosykos-scroll-world/commit/b83fe61).

## Building the grove

The camera follows the same landscape all the way through. In the linked Blender source, `scan/world.py` builds the scene for each render. `scan/walk.py` sets the camera path, `scan/first.py` supplies the first tree and `scan/props.py` controls the ripening fruit, final tree, stone, perfume and rolling coconut. There is no single animated project file. The lossless intermediate renders were kept outside Git.

The rendering process combines neighbouring samples in camera space for lighting, then applies lens blur and colour. The first stretch needs a fresh light sample when nearby leaves cross the lens. During the roll, the coconut and contact shadow need light from the current frame to keep the stone still. The original films remain untouched.

## Delivery

The [assembly script](https://github.com/ps786586785857867978/philosykos-scroll-world/blob/215858c96f5f179ff1a27da159309c6b48d74215/blender/scan/assemble.py) uses FFmpeg with libx264, CRF 26, YUV 4:2:0, no audio, no B-frames and an independently decodable keyframe every six samples. Fast start puts the MP4 metadata first. Each endpoint receives additional encoding quality.

| Clip | Scroll positions | Samples in each file | Wide | Portrait |
| --- | ---: | ---: | ---: | ---: |
| 1 | 0–218 | 309 | 15.54 MB | 7.64 MB |
| 2 | 218–391 | 264 | 15.11 MB | 6.19 MB |
| 3 | 391–632 | 332 | 22.65 MB | 9.76 MB |
| 4 | 632–899 | 358 | 17.16 MB | 8.68 MB |

Each orientation has 1,263 encoded samples. Removing three shared endpoints leaves 1,260 distinct positions. Of those, 360 are fractional positions for smooth approaches to the five stops. The [time grid](samples.py) is shared with the earlier player.

For any replacement film, regenerate the five posters for its orientation and the MP4 packet index together. The byte offsets and codec description in [frames.js](../public/grove/frames.js) belong to these exact files. FFprobe verifies the offsets, sizes and keyframes in [the continuity test](../tests/continuity.py).

## Loading on a slow connection

The opening still and local WOFF2 fonts take priority. The three Latin font subsets total about 53 kB. They retain the original letter outlines, spacing and layout features for the site copy. The original TTF files remain as fallbacks. The first wide clip is 15.54 MB, and the first portrait clip is 7.64 MB. A browser without WebCodecs can seek the MP4 directly on a server that supports byte ranges. Whole-file servers use a local blob.

With WebCodecs, the current film streams in order. If the visitor stops scrolling for 140 ms while waiting on missing data, [the player](../player.js) can request just the bytes from the preceding keyframe through the exact target. It reads the start and end offsets from the packet index, checks the HTTP 206 response and inserts the bytes into the same buffer used by the normal decoder. Changing direction cancels an obsolete request. If the server ignores ranges, the regular stream still works.

This trades a small amount of repeat traffic for shorter waits during a jump. Continuous playback still depends on bandwidth. The films, keyframes, colour, resolution and timeline are unchanged.

### Lighter video during buffering

If a moving frame is still missing after 90 ms, the player can load a smaller H.264 copy of that part of the walk. It uses the same sample numbers in both directions. Landscape previews are 640 × 360 and portrait previews are 384 × 480. The player returns to the original as soon as the requested frame is available. It only marks a picture as resting after drawing an original video frame or a full-size chapter still.

Run `python3 production/previews.py` from the repository root with FFmpeg and ffprobe installed to rebuild these tracks after replacing the original films. The script keeps all the camera samples, checks timestamps and byte offsets, and writes [previews.js](../public/grove/previews.js). The previews use groups of 24 samples so that fewer frames need to be encoded independently.

## Motion and framing

The opening crop follows the ripening fruit and returns to the centre of the trail. The phone framing opens up again at the end so the stone, coconut, bottle and fig can share the screen. Both adjustments are functions of the painted frame, including when scrolling backward.

The fastest turn is just before position 632. Across 25-position windows in the first 800 steps, measured optical-flow variation was 67.8% wide and 84.1% portrait. The former 25% threshold described the earlier constant-speed camera. The current [pace check](../tests/pace.py) still reports that measurement and keeps the original limits behind `--constant-speed`. Its standard checks compare each displacement with the surrounding 11 positions and verify the final slowdown.

Run `python3 production/timing.py` with NumPy and OpenCV after replacing the films. It measures how far visible features move between successive whole frames, accounts for the crop, smooths the measurements over 21 positions and reserves time for the opening fig and rolling coconut. It writes four distance profiles to [motion.js](../public/grove/motion.js). The player interpolates the profiles for the viewport and uses the same mapping for scroll, chapter travel and reversal. Every whole position remains reachable.

The [timing check](../tests/retiming.py) estimates speed variation as the standard deviation of motion divided by its mean across 32 equal scroll intervals. Through frame 800, the estimate fell from 67.0% to 15.3% at 16∶10 and from 84.2% to 15.3% at a tall phone aspect ratio of 0.46. Including the deliberate slowdown at the bottle, the figures were 25.5% and 28.4% respectively. These measurements describe the movement in the pictures. Browser tests separately check rendering delays.

At rest, the canvas keeps the exact frame and applies a small sharpening filter to the image alone. A wider kernel covers high-density displays. The filter leaves the background focus of the Blender render intact. The [hold test](../tests/holds.cjs) compares the displayed frame with the same frame without sharpening.

## Earlier versions

The [previous Metal pipeline](legacy-metal.md) and its [asset credits](legacy-credits.md) document an earlier render. The Metal rendering scripts produce a different landscape. The current [credits](../public/grove/CREDITS.md) list the sources used in the delivered films.
