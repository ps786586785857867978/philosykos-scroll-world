# Creative brief — The whole fig tree

**Project:** A scroll world for Diptyque Philosykos Eau de Parfum<br>
**Audience:** Fragrance-curious visitors and people drawn to Mediterranean summer landscapes<br>
**Purpose:** Show how the leaves, fruit and bark of a fig tree contribute to the fragrance.<br>
**Core message:** Philosykos holds the green freshness of fig leaves, the milky character of the fruit and the woody strength of the tree in one scent.

## Current story map

| Stop | Frame | View |
| --- | ---: | --- |
| First tree | 0 | Three ripe figs frame the sunlit path. |
| The hill | 100 | A view across the valley introduces the scent of green leaves. |
| Orchard | 200 | The path enters the rows of trees. The text describes milky sap. |
| Old tree | 300 | The old trunk in the clearing brings the woody note into focus. |
| Bottle | 450 | A coconut rolls away across the stone, leaving the perfume and figs in the final composition. |

## Creative and technical approach

A low evening sun, warm stone, olive foliage and violet fruit carry the visitor from a meadow to a still life. Cream Cormorant Garamond headings sit over the scenery. Small DM Sans labels identify controls. The visitor can pause on any frame. The final product link stays with the bottle. Coconut is a visual cue and is not included in the list of fragrance notes.

The source is a set of five linked Blender scenes. Small camera moves use the Cycles depth passes. Soft, spatially staggered dissolves compress the distance between the planted areas. The scanned coconut rotates across the stone in a separate transparent render. First and last frames of each segment are shared with adjacent segments, then encoded at short keyframe intervals. A separate portrait edit follows the branch and shell before settling on the bottle. See the [production guide](../production/README.md).

One HTML canvas, native page scrolling and vanilla JavaScript drive the experience. The player holds the last good frame during a seek. Direct chapter links use the precise landing images. A reduced-motion preference switches the walk to five stills. The site preloads nearby footage only when motion is enabled.

## Earlier assignment research

The following study and catalog notes come from the original painted prototype. The five-view Blender production supersedes the original media plan.

## Reference study

Reviewed 5 October 2026. These references informed pacing, scene continuity and the balance between imagery and concise copy in the original painted prototype.

### Required reference: Scroll World skill

[oso95/scroll-world](https://github.com/oso95/scroll-world) describes a scroll-scrubbed continuous camera journey built from connected pre-rendered video clips, with scene planning, frame continuity, a portable scrub engine and mobile/reduced-motion considerations. Its process foregrounds frame-matched connectors. The original prototype mapped scroll position to one video assembled from Magnific exports. The new player maps the same journey across four separately decoded clips.

### Four other interactive or scroll-led experiences

1. **[The Boat — SBS](https://www.sbs.com.au/theboat/)** — Interactive graphic-novel storytelling. The [SBS learning resource](https://www.sbs.com.au/learn/resources/a-refugee-story-the-boat/) describes a journey through the story; the related production uses illustration, text and sound. Takeaway: let the reader set the pace and let text remain short enough to read while the image carries atmosphere.
2. **[AirPods Pro — Apple](https://www.apple.com/airpods-pro/)** — A long-form product story with staged feature moments and image-led sections. Takeaway: each chapter needs one clear message, and the ending should make the product’s role explicit.
3. **[Emons Logistics](https://www.emons.de/en)** — A reference named in the Scroll World README for continuous world-like product storytelling. The current site moves through service areas with large imagery and concise labels. Takeaway: use a journey to turn separate information into one connected place; this project applies that principle to a grove rather than logistics.
4. **[Firestorm: how we did it — The Guardian](https://www.theguardian.com/guardian-masterclasses/firestorm-john-henley-journalism-course)** — The Guardian’s account of its interactive bushfire story describes a blend of long-form writing, documentary video and interactive elements. Takeaway: vary media and pacing while keeping one narrative thread; here the video is the continuous thread and the notes provide brief pauses.

### Product language source

[Diptyque Philosykos Eau de Parfum](https://us.diptyqueparis.com/en-us/products/eau-de-parfum-philosykos-philop75cv1) describes the fragrance as an ode to the fig tree and calls out white cedar and the tree’s woody strength. Product copy in the site paraphrases that description.

## Magnific MCP notes

The connected Magnific MCP catalog was inspected on 5 October 2026 using `video_models_list`. The available models may change. These notes describe the earlier painted version. The current Blender production uses no paid generation services.

- **Seedance 2.5** (`bytedance-seedance-pro-2.5`) supports 16:9, 1080p, 4–30 seconds, image start and end keyframes, image/video references, and prompt/camera-motion controls. The catalog labels it the top overall video recommendation. Image keyframes cannot be combined with its reference pool in the same request.
- **MiniMax H3 Max** (`minimax-video-3_0-max`) supports 480p/768p, 5–15 seconds, start/end keyframes, and up to 9 image references. Use it for draft staging; its listed output is below the 1080p project target.
- **Wan 3.0** (`wan-3-0`) lists 480p/720p/1080p, 2–30 seconds and start/end keyframes, but the current catalog marks it private/beta. Access may depend on account availability.
- The generation tool accepts model slugs, duration, aspect ratio, resolution, prompt, camera motion, references, and optional keyframes. The MCP session supplies account access; no credentials are stored in this repository. Generation responses expose credit usage, but exact per-model cost and this account’s balance were not recorded here. The student-facing brief warns that credits are shared, so no further generation was run during this audit.
