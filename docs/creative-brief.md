# Creative brief — The whole fig tree

**Project:** A scroll world for Diptyque Philosykos Eau de Parfum  
**Audience:** Fragrance-curious visitors and people drawn to Mediterranean summer landscapes  
**Purpose:** Make the fragrance legible as a portrait of an entire fig tree rather than a single sweet fruit. The user travels from grove to leaf, fruit, bark and bottle.  
**Core message:** Philosykos holds the green freshness of fig leaves, the milky character of the fruit and the woody strength of the tree in one scent.

## Story map

The painting fills the screen from the first pixel to the last. There is no separate opening page and nothing after the bottle.

| Place | Visual moment | On-page copy | Share of the scroll |
| --- | --- | --- | --- |
| Start | The whole tree on its hillside | “The whole fig tree” | 0% |
| Leaf | Under the canopy, first fig in sight | “A green world, held in light.” | 15% |
| Fruit | Close fig and leaf | “A fig, still warm from the sun.” | 29% |
| (crossing) | Down through a band of fig leaves | None | 35 to 58% |
| Wood | Slow descent along the old trunk | “Stay close to the bark.” The coconut remains a visual cue only | 68% |
| Scent | The bottle on its stone | “The whole tree, held in a scent.” | 100% |

Leaf, fruit and wood are also the notes of the perfume, so the former “Not only the fruit” notes section now lives inside the walk, each note shown where you can see it.

The word “coconut” is not presented as an official Eau de Parfum note. Diptyque describes Philosykos through the fig tree, its leaves, fruit and wood, and notes white cedar in the Eau de Parfum. The coconut in the supplied video is treated as a visual/sensory cue, not a product claim.

## Visual direction

- **Palette:** Sampled from the painting. Fig skin (`#3b1c2e`) for the navigation strip and shade, evening-sky cream (`#fbefd4`) for words. The greens and golds belong to the film alone.
- **Light:** Late-summer Mediterranean sun, softly diffused through a dense canopy.
- **Materials:** Oil-painted foliage, dry limestone, deeply textured bark, glass and paper.
- **Typography:** One family, GFS Neohellenic, from the Greek Font Society: a Greek typeface for a scent remembered from Mount Pelion. Even strokes stay readable over moving paint. Nothing smaller than about 16 px.
- **Camera:** One forward journey through the grove, then a descent along the trunk toward the bottle. Scroll moves the visitor in either direction.
- **Mood:** Quiet, botanical and tactile. The only interface is one strip along the bottom that works as a map of the walk.
- **Text treatment:** All copy is HTML layered over the video, never baked into footage. Words always sit on the ground at the bottom left, and shade falls behind them only while they are there. On upright phones the last scene gives them a solid panel so they never cover the bottle.

## Technical plan

- **Stack:** Static HTML, CSS and vanilla JavaScript; no framework or build step.
- **Picture:** The page does not scrub video. An earlier version did, and it could not follow the scroll: a film only has a picture every few pixels of scroll, so small movements showed nothing or a jump. `tools/prepare_world.py` takes 59 key pictures from the export and measures how the paint moves between them; WebGL 2 draws the exact in-between picture for any scroll position.
- **What was left out:** The orchard run in the export (5.9 to 9.8 seconds) is motion-blurred and cross-dissolved, so any stop inside it showed a double exposure. It is not used.
- **The crossing:** Fig leaves cut from the project's own paintings form a band that rises with the scroll. The fig is above it and the old tree already below, so nothing fades and every stopping point is a finished picture.
- **Pacing:** Keys are chosen by distance moved, not by time. Equal scroll gives equal movement along the whole walk.
- **Scroll:** Native scrolling, with no snapping and no scroll hijacking. The picture follows within about a twentieth of a second. Words travel at exactly the speed of the scroll.
- **Loading:** The exact first picture shows at once, then light copies of every key, then sharp ones, nearest first. Only the sharp pictures near the visitor stay on the graphics card.
- **Navigation:** Leaf, Fruit, Wood and Scent stand on the strip at their true positions in the walk. Choosing one travels there through the grove; any scroll, tap or key press takes over at once.
- **Phones:** Upright screens get their own crop, with the framing following the subject.
- **Reduced motion:** A page of paintings and text, with a button to play the film. The same page appears without JavaScript or WebGL 2, or if the pictures cannot load.
- **Accessibility:** Semantic sections, visible keyboard focus, skip link, real links for navigation. Words are checked against the painting behind them at WCAG AA contrast.

## Reference study

Reviewed 5 October 2026. These references informed pacing, scene continuity and the balance between imagery and concise copy; this project uses its own painting, narrative and layout.

### Required reference: Scroll World skill

[oso95/scroll-world](https://github.com/oso95/scroll-world) describes a scroll-scrubbed continuous camera journey built from connected pre-rendered video clips, with scene planning, frame continuity, a portable scrub engine and mobile/reduced-motion considerations. Its process foregrounds frame-matched connectors. This project adapts the continuous journey, but draws it live from key pictures instead of scrubbing clips, and uses Magnific exports, an editorial fig-grove story and a static HTML implementation.

### Four other interactive or scroll-led experiences

1. **[The Boat — SBS](https://www.sbs.com.au/theboat/)** — Interactive graphic-novel storytelling. The [SBS learning resource](https://www.sbs.com.au/learn/resources/a-refugee-story-the-boat/) describes a journey through the story; the related production uses illustration, text and sound. Takeaway: let the reader set the pace and let text remain short enough to read while the image carries atmosphere.
2. **[AirPods Pro — Apple](https://www.apple.com/airpods-pro/)** — A long-form product story with staged feature moments and image-led sections. Takeaway: each chapter needs one clear message, and the ending should make the product’s role explicit.
3. **[Emons Logistics](https://www.emons.de/en)** — A reference named in the Scroll World README for continuous world-like product storytelling. The current site moves through service areas with large imagery and concise labels. Takeaway: use a journey to turn separate information into one connected place; this project applies that principle to a grove rather than logistics.
4. **[Firestorm: how we did it — The Guardian](https://www.theguardian.com/guardian-masterclasses/firestorm-john-henley-journalism-course)** — The Guardian’s account of its interactive bushfire story describes a blend of long-form writing, documentary video and interactive elements. Takeaway: vary media and pacing while keeping one narrative thread; here the video is the continuous thread and the notes provide brief pauses.

### Product language source

[Diptyque Philosykos Eau de Parfum](https://us.diptyqueparis.com/en-us/products/eau-de-parfum-philosykos-philop75cv1) describes the fragrance as an ode to the fig tree and calls out white cedar and the tree’s woody strength. Product copy in the site paraphrases that description.

## Generation and transition note

The Magnific video was treated as a finished user-authored export. The transition was iterated in Magnific: early attempts barely changed the scene or mismatched at the join; later attempts were adjusted for the descending camera, coconut rolling down the trunk and bottle reveal. The user approved the final stitched editor export for this site. The web version takes upscaled stills from the export and leaves out its blurred middle.

For a later media revision, compare each clip’s last frame with the next clip’s first frame before assembly; prompt text alone cannot guarantee a pixel-identical join.


## Magnific MCP notes

The connected Magnific MCP catalog was inspected on 5 October 2026 using `video_models_list`; this is a snapshot of the account-visible catalog, which may change. The final video is user-authored and kept unchanged.

- **Seedance 2.5** (`bytedance-seedance-pro-2.5`) supports 16:9, 1080p, 4–30 seconds, image start and end keyframes, image/video references, and prompt/camera-motion controls. The catalog labels it the top overall video recommendation. Image keyframes cannot be combined with its reference pool in the same request.
- **MiniMax H3 Max** (`minimax-video-3_0-max`) supports 480p/768p, 5–15 seconds, start/end keyframes, and up to 9 image references. Use it for draft staging; its listed output is below the 1080p project target.
- **Wan 3.0** (`wan-3-0`) lists 480p/720p/1080p, 2–30 seconds and start/end keyframes, but the current catalog marks it private/beta. Access may depend on account availability.
- The generation tool accepts model slugs, duration, aspect ratio, resolution, prompt, camera motion, references, and optional keyframes. The MCP session supplies account access; no credentials are stored in this repository. Generation responses expose credit usage, but exact per-model cost and this account’s balance were not recorded here. The student-facing brief warns that credits are shared, so no further generation was run during this audit.
