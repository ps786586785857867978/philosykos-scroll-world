# From one tree to the next

## The first complete transition

![Nine frames showing the first tree, movement under the canopy and the view from the hill](first-transition.jpg)

Read left to right, then down. The frames are 0, 36, 55, 80, 113, 144, 177, 200 and 218 in the supplied wide film. The opening fig moves out of view, the branch passes above the camera and the path continues through the rows below. At the hill, the end of clip 1 and start of clip 2 share camera position 218. [Wide film](../public/grove/1.mp4) · [Portrait film](../public/grove/1-p.mp4)

The portrait render contains the opening fruit near its right edge. A centred 390 × 844 phone viewport showed only about 416 of the 720 source pixels and lost the split. The page now follows the fruit to the right for the first 44 positions and eases back to centre. At position 45 the split is visible in both directions. The original film is unchanged.

This is a check of the finished media. The [earlier Magnific project](https://github.com/ps786586785857867978/philosykos-scroll-world/tree/ba12d1d) documents iterations on camera movement and the bottle reveal. The available records do not establish that a complete Magnific MCP first/last-frame test preceded every other render. The final films were produced in Blender.

## How the joins were checked

The two adjacent encodes share one source image. H.264 compression means the decoded pixels can differ slightly. The player draws the incoming copy once. It never pauses on a second copy, inserts a still at a boundary or clears the canvas to black.

| Shared position | Files | Mean error, wide | Mean error, portrait |
| ---: | --- | ---: | ---: |
| 218 · Hill | 1 → 2 | 2.387 | 2.461 |
| 391 · Orchard | 2 → 3 | 2.171 | 1.911 |
| 632 · Old tree | 3 → 4 | 2.788 | 2.988 |

The numbers are full-resolution mean absolute differences per colour channel on a 0–255 scale, measured by [media.py](../tests/media.py). All six were below the four-level limit. [continuity.py](../tests/continuity.py) separately compares area-averaged frames and posters, verifies each MP4 packet against its byte index and checks for blank frames, exposure changes and jumps. The largest change in average brightness between adjacent samples was 3.63 levels wide and 2.45 portrait. Tests cannot rule out every small visual artefact.

To inspect the first junction from the repository root, extract both sides from the actual MP4s. The last sample of part 1 is 308 because the films include extra slow approach samples.

```sh
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,avg_frame_rate,nb_frames,duration public/grove/1.mp4
ffmpeg -v error -i public/grove/1.mp4 -vf "select=eq(n\,308)" -frames:v 1 /tmp/grove-out.png
ffmpeg -v error -i public/grove/2.mp4 -frames:v 1 /tmp/grove-in.png
```

For the next junctions the final samples are 263 and 331. Use the same numbers with the `-p` files for the portrait check. The page joins the files by sample index, so the layout never needs to download a single large combined movie.

## Adapting the reference skill for Magnific MCP

The first version used an assembled Magnific export. The final Blender camera already includes the connectors. This is a reusable recipe for a future generated transition. No new generation or credits were used to finish this site.

1. Connect Codex to [Magnific MCP](https://docs.magnific.com/modelcontextprotocol) at `https://mcp.magnific.com` and sign in through the browser with OAuth. Keep credentials outside the site. Check `account_balance` and `video_models_list` for current access and parameters.
2. Extract the last image of scene A and first image of scene B at matching dimensions. For a replacement of the first move, use the tree at 0 and hill at 218. Reserve the identical file-boundary pair above for quality checks. Two identical endpoints give the model no destination to travel toward.
3. Choose [Seedance 2.5 Pro](https://docs.magnific.com/api-reference/video/seedance-2-5-pro/overview) in first/last-frame mode. Set the current MCP tool’s start and end keyframes to those two images. The API calls the fields `image` and `image_end`. The start image sets the aspect ratio. Keep the separate reference pool empty and audio off. The model supports 4–30 seconds at 480p, 720p or 1080p.
4. Start with a four-second 480p test. Run `simulate_cost` with the exact generation arguments before using any shared credits. The [published rates](https://www.magnific.com/ai/seedance/seedance-2-5) list 200, 440 and 1,100 credits per second respectively. A four-second draft would use 800 credits at that rate. Use the current account estimate for any real request.
5. For an approved test, use `video_generate`, then `creations_wait`, `video_metadata` and `video_extract_frames`. Inspect the approach, connector and departure forward and backward at the intended crop. Check trunk position, grass, horizon, focus, exposure and colour. Resolve any jump in this short test before spending credits on further scenes.

### Example transition prompt

> Start under the fig canopy in the first image. As the camera begins moving, the single green fig turns violet and splits. Glide past it on the left. Keep the branch attached to the trunk as it passes above us. Follow the path through the grass to the exact hill view in the final image. Keep the low evening sun on the left, the grass still and the horizon level. One continuous move with a gentle landing. No cut, dissolve, text or new objects.

The [October catalogue snapshot](https://github.com/ps786586785857867978/philosykos-scroll-world/blob/ba12d1d/docs/creative-brief.md#magnific-mcp-notes) also records MiniMax H3 Max and Wan 3.0. Availability and settings can differ between accounts. Check the connected catalogue before reusing a model identifier.
