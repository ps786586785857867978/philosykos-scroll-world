# The whole fig tree

## Subject and audience

How can someone smell a perfume through a screen? For a visitor curious about fragrance, the first clue is a familiar fruit. At rest it is green. The slightest movement starts to ripen it. By the time the bottle comes into view, the visitor has also passed beneath leaves and stood in front of sun-warmed bark. The idea is that Philosykos holds the scent of the whole tree.

This is an independent student interpretation of [Diptyque’s Philosykos Eau de Parfum](https://us.diptyqueparis.com/en-us/products/eau-de-parfum-philosykos-philop75cv1). The grove evokes a summer in Greece. Its geography is imagined. The notes panel names fig leaf, fig fruit and white cedar. The rolling coconut is a visual association with creaminess.

## Four scenes, three transitions

The numbers refer to the 900 positions on the scroll timeline. The boundaries below describe the action. The MP4 splits fall on shared camera positions inside that action.

| Beat | Positions | What changes |
| --- | ---: | --- |
| 1 · First tree | 0–55 | A single green fig ripens and splits as the visitor sets off. |
| Transition 1 | 56–177 | The camera slips under the branch. A gap in the foliage opens onto the hillside. |
| 2 · Hill | 178–250 | Long shadows reveal rows of trees stretching down the slope. The air smells of leaves. |
| Transition 2 | 251–354 | Follow the central path downhill until the trees rise on both sides. |
| 3 · Orchard | 355–497 | Pass through the shaded avenue. The fruit returns in a line about milky sweetness. |
| Transition 3 | 498–631 | The rows open out. Follow the curve across the grass to the old trunk. |
| 4 · Old tree and bottle | 632–899 | Descend along the bark toward the stone. The coconut rolls beside the glass. The product link and replay control appear. |

The five navigation stops are the first tree, hill, orchard, old tree and bottle. The fourth scene has two stops so visitors can linger on the wood or go straight to the perfume. The video always remains in the same grove.

## Art direction

One low sun lights the grove from the left. The colour moves from green leaves and olive shadow through ochre grass and small orange flowers to bark, pale stone, violet fruit and clear glass. The camera travels at walking height, opens onto the valley and draws close to the label. The stillness of the grass gives the moving fruit and coconut more weight.

Cormorant Garamond sets the title and italic sensory lines. DM Sans carries the controls. Warm ivory text sits directly over the film. Captions fade out during the longer stretches of travel. All words and controls are HTML, including the final link.

## Reference study

[Scroll World by oso95](https://github.com/oso95/scroll-world/tree/main) explains how to work back from two adjacent frames to a connecting shot. Its [scrub engine](https://github.com/oso95/scroll-world/blob/main/skills/scroll-world/references/scrub-engine.js) keeps a poster visible during loading and coalesces seeks. Here, a single 3D camera supplies the connecting moves. The browser decodes nearby groups of six samples, retains the last picture while waiting and drives the copy from what it has drawn.

| Interactive story | Observation | Decision for this walk |
| --- | --- | --- |
| [The Deep Sea · Neal Agarwal](https://neal.fun/deep-sea/) | Depth and occasional labels give the reader a sense of scale. | Keep one progress line with five named landmarks on desktop and numbered stops on phones. |
| [If the Moon Were Only 1 Pixel · Josh Worth](https://www.joshworth.com/dev/pixelspace/pixelspace_solarsystem.html) | The distance between objects is part of the story. | Leave time without text between the hill, the avenue and the old tree. |
| [The historical cost of light · The Pudding](https://pudding.cool/2020/12/lighting-cost/) | The first gesture operates a light switch. A shortcut lets the reader skip a long interval. | Make the first scroll change the fig. Let visitors choose a destination as well as scroll. |
| [The Big [Censored] Theory · The Pudding](https://pudding.cool/2022/08/censorship/) | The piece provides static alternatives to interactive visuals. | Preserve every stop, its caption, navigation and the closing link with stills alone. |
| [AirPods Pro · Apple](https://www.apple.com/airpods-pro/) | The product appears in stages with a short message for each feature. | Use one fragrance impression per stop, then let the bottle and one action close the story. |

The [original study and Magnific catalogue notes](https://github.com/ps786586785857867978/philosykos-scroll-world/blob/ba12d1d/docs/creative-brief.md) record the research for the painted prototype. The table above revisits the design choices for the finished grove.

## Technical plan

- Serve HTML, CSS, local fonts, WebP stills, H.264 movies and JavaScript from GitHub Pages. No build pipeline or API key is needed in the browser.
- Deliver 1600 × 900 on landscape screens and 720 × 900 on square or portrait screens. Load the selected orientation only. The first poster is preloaded. Fetch the current film and prepare its neighbours as the visitor approaches them.
- Map scroll distance to positions 0–899 in either direction, giving more distance to the fastest camera moves. Chapter travel follows the same timing and eases into a precise resting frame. A touch, pointer, wheel or keyboard gesture interrupts travel. Hold and sharpen the current image wherever the visitor pauses.
- Use WebCodecs and an indexed canvas player where available. Otherwise seek the same films in muted HTML video. Keep the last good picture while waiting. If the motion profile is missing, use a linear timeline. If the MP4 sample index is missing or the visitor requests reduced motion, show stills and make zero movie requests.
- Check every shared endpoint, then inspect the path on desktop and phone, including reverse travel, a change of orientation and the product link. The [transition study](transitions.md) and [production guide](../production/README.md) document the implementation and its limits.
