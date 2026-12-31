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

Normally the first request for moving footage is the lightweight clip at the current chapter. At 75% of each file the player can start the next request, prioritising the direction of travel. A jump changes the order.

If the page takes more than 1.2 seconds to start the player, browsers with WebCodecs fetch the 88-frame route first. During manual scrolling, the player then loads one chapter preview at a time to leave bandwidth for an exact stop. If someone starts a guided walk before the smaller file is 75% complete, the player cancels that download to give the chapter clip priority.

On a host that advertises byte ranges, WebCodecs can keep the original films on the server and fetch only the parts near the current view. Once the previews are buffered, the player looks ahead in the direction of travel by up to five groups of six samples. If the previews took over 1.8 seconds, it limits that window to two groups. Fast scrolling can skip over groups entirely. The player keeps downloaded samples available for reversals during the same visit and screen orientation.

After 65 ms without a change of scroll target, [the player](../player.js) can start an exact request while the camera is still easing to a stop. The packet index identifies the preceding keyframe and the last byte of the target sample. Because the films contain no B-frames, the decoder can display that sample without later packets. The player checks the HTTP 206 response, reuses any complete samples from the same group and requests only the missing bytes. It can suspend competing preview transfers, then resume them at the next byte. Moving again cancels obsolete work.

If the server ignores range requests, the player falls back to sequential downloads. That path can preload the following film after 32 camera positions if it has enough buffered footage. Delivery time still depends on bandwidth. The original films, keyframes, colour, resolution and timeline are unchanged.

### Lighter video during buffering

Landscape previews are 640 × 360 and portrait previews are 384 × 480. Both preserve the original frame numbers in both directions. The player can decode an incoming preview frame as soon as the bytes through that frame arrive. It switches back to the original when available and only marks a picture as resting after drawing an original video frame or a full-size chapter still.

For a quick swipe that outruns the previews, a separate MP4 carries 88 actual frames spaced along the scroll path, including every chapter landing. The player only draws one of these frames if it lies between the visible pose and the requested one. The full previews use groups of 24 samples and the fast-scroll clips use groups of 12.

After updating the films and timing profiles, run `python3 production/previews.py` with FFmpeg and ffprobe installed. It generates both sets of clips, checks the timestamps and writes the byte offsets and pose mapping to [previews.js](../public/grove/previews.js).

## Motion and framing

The opening crop follows the ripening fruit and returns to the centre of the trail. The phone framing opens up again at the end so the stone, coconut, bottle and fig can share the screen. Both adjustments are functions of the painted frame, including when scrolling backward.

The fastest turn is just before position 632. Across 25-position windows in the first 800 steps, measured optical-flow variation was 67.8% wide and 84.1% portrait. The former 25% threshold described the earlier constant-speed camera. The current [pace check](../tests/pace.py) still reports that measurement and keeps the original limits behind `--constant-speed`. Its standard checks compare each displacement with the surrounding 11 positions and verify the final slowdown.

Run `python3 production/timing.py` with NumPy and OpenCV after replacing the films. It measures how far visible features move between successive whole frames and accounts for the crop. A shorter averaging window near the trunk follows the change of direction more closely. The script writes four distance profiles to [motion.js](../public/grove/motion.js), each with one distance per whole frame. The player interpolates them for the viewport and uses the same mapping for scroll, chapter travel and reversal.

Adjacent walks cruise at 48 distance units per second. The integrated smoothstep curve brings acceleration to zero at both ends of each 660 ms ramp. Frames 20–60 take about 1.6 seconds during a guided walk. The split takes about 0.38 seconds at frames 48–57 in landscape and 38–47 in portrait. A manual scroll covers more distance here, so visitors can watch the fruit open or close at their own pace.

The [timing check](../tests/retiming.py) measures the variation in visible movement across 48 equal scroll intervals between the fruit and the bottle approach (frames 92–764). Dividing the standard deviation by the mean gives 5.1% at 16∶10 and 4.3% on a tall phone at aspect ratio 0.46. The separate 32-interval measurement of the full journey includes both deliberately slower sequences, giving 39.6% and 40.8% respectively. The [browser checks](../tests/landings.cjs) measure the actual time between displayed frames, opening duration and chapter landings in both directions.

At rest, the canvas keeps the exact frame and applies a small sharpening filter to the image alone. A wider kernel covers high-density displays. The filter leaves the background focus of the Blender render intact. The [hold test](../tests/holds.cjs) compares the displayed frame with the same frame without sharpening.

## Earlier versions

The [previous Metal pipeline](legacy-metal.md) and its [asset credits](legacy-credits.md) document an earlier render. The Metal rendering scripts produce a different landscape. The current [credits](../public/grove/CREDITS.md) list the sources used in the delivered films.
