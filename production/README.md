# Producing the final walk

The [Blender source at the film export](https://github.com/ps786586785857867978/philosykos-scroll-world/tree/215858c96f5f179ff1a27da159309c6b48d74215/blender) and the [finished web assets](../public/grove/) are separate. The website only needs the second set. The rendered films entered the website at [b83fe61](https://github.com/ps786586785857867978/philosykos-scroll-world/commit/b83fe61).

## Building the grove

The camera follows the same landscape all the way through. In the linked Blender source, `scan/world.py` builds the scene for each render. `scan/walk.py` sets the camera path, `scan/first.py` supplies the first tree and `scan/props.py` controls the ripening fruit, final tree, stone, perfume and rolling coconut. There is no single animated project file. The lossless intermediate renders were kept outside Git.

The rendering process combines neighbouring samples in camera space for lighting, then applies lens blur and colour. The first stretch needs a fresh light sample when nearby leaves cross the lens. During the roll, the coconut and contact shadow need light from the current frame to keep the stone still. The website makes no changes to the pixels in these films.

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

## Motion and framing

The opening crop follows the ripening fruit and returns to the centre of the trail. The phone framing opens up again at the end so the stone, coconut, bottle and fig can share the screen. Both adjustments are functions of the painted frame, including when scrolling backward.

The fastest turn is just before position 632. Across 25-position windows in the first 800 steps, measured optical-flow variation was 67.8% wide and 84.1% portrait. The former 25% threshold described the earlier constant-speed camera. The current [pace check](../tests/pace.py) still reports that measurement and keeps the original limits behind `--constant-speed`. Its standard checks compare each displacement with the surrounding 11 positions and verify the final slowdown.

Guided travel allocates more time to positions 24–60 and 568–650. This preserves the source and keeps all 900 master positions individually reachable by hand. The film itself still turns quickly during a fast manual scroll.

## Earlier versions

The [previous Metal pipeline](legacy-metal.md) and its [asset credits](legacy-credits.md) document an earlier render. The scripts in this directory belong to that production. Running them would produce a different landscape. The current [credits](../public/grove/CREDITS.md) list the sources used in the delivered films.
