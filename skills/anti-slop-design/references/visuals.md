# Visuals

How to replace decorative filler with a visual that belongs to this product.

## Decide whether the screen needs one

- Dashboards, settings and most app screens do not. Their moments come from the product: a chart drawn with care, figures set beautifully, real content.
- Landing heroes, empty states, onboarding and marketing moments usually do.
- **Deletion test:** remove the picture. If the page loses no fact, cut it. A city at night, a laptop on a desk, an office building, a handshake, abstract shapes: all fail.

## Priority

Take the first one available:

1. **The client's own material:** photos, screenshots, a screen recording, product photography.
2. **Screenshots of the real product.** If the product runs (a URL, a dev server, an app that starts with one command), start it, capture it, stop what you started. Capture at 2x, at 1440x900 and 390x844. Check every capture for real names, emails, tokens, file paths, error states and debug overlays before using it. Crop to the part that sells; never upscale. Never place it inside a hand-drawn browser or OS window. A login screen is not a product shot.
3. **The product built in code**, only when it cannot be captured. Build the one moment that proves the headline, not the whole app: a scheduling tool shows one week with a booked slot, a code review tool one diff with a comment. At least eight real elements, the brief's own nouns, plausible sample values. It sits in a slot the real screenshot replaces later, and the handoff says so.
4. **One generated scene or object** from the product's world (below).
5. **Type at scale** and nothing else. A strong headline on a calm surface beats a weak picture.

Never: an image URL from memory, placeholder services, AI-looking stock (glossy 3D blobs, orbs, nebulas, liquid chrome, floating cubes, neon circuits, holograms, glowing brains, robots, rockets, crystals), illustration kits (unDraw, Humaaans, isometric scenes), text or fake UI baked into an image, visible labels like `Your screenshot here`, more than four empty slots in a row.

## Placing pictures

- Big or not at all: at least half the grid and 440 tall, or full-bleed. A hero image is 60 to 75% of the screen height.
- Pictures take at most a third of the page below the hero. Never two picture-led sections in a row.
- Match the image edges to the page: a background that matches, or a soft mask (`mask-image: radial-gradient(closest-side, #000 70%, transparent)`) or a gradient into the page color. A hard rectangle of a different black is a tell.
- Text over a picture sits on a scrim from the text's edge (35 to 65%) and reaches 4.5:1 against the image.
- A fine inset outline in ink at 6 to 10% keeps light images from dissolving into a light page.
- WebP or AVIF at twice the display size, fixed dimensions so nothing jumps, a real `alt` that says what is shown. The hero image gets `fetchpriority="high"` and is never lazy-loaded.
- Static, or one slow subtle motion that fits the subject. No parallax, no zoom on hover.
- Video: under about 2MB per 10 seconds, `muted playsinline`, a poster image, and a pause control past 5 seconds.

## Generating an image

Only when the user has an image tool connected (an MCP server for fal, Replicate, OpenAI images, Higgsfield or similar). Show the prompt, model and size and ask before running, since it costs money. Run once, judge it against the one sentence and the palette, change the prompt rather than rerolling. Save into the project's assets, never a temporary URL. Without a tool, leave an empty slot of the exact size (a plain surface step with the layout's radius and no text inside) and put the prompt in the handoff.

**Write the scene as one sentence first,** from the world and character in the direction. If it does not fit in one sentence, it is not clear yet. The shape of a good sentence (derive yours, never reuse these): a backup tool becomes a small lighthouse on a dark rocky coast with its beam reaching into fog; a logistics API becomes one container ship seen from straight above on a calm grey sea.

**Prompt recipe, in order:** subject (the one sentence) · setting (simple) · light and palette (name the page background color so edges blend, and the light direction) · style (one: cinematic photo of one object, painted background art, soft matte 3D, product object render, light and optics, engraving in one ink) · composition (where the subject sits so text has room; 16:9 or wider for a hero with the lower fifth calm) · exclusions (no text, letters, logos, UI or watermark) · format (the slot's aspect at twice display size).

What fails: asking for film or paper grain (models bake a checker pattern; add texture in code if at all), a print style on one image inside an otherwise plain modern page (it reads as a filter), several subjects or a collage, any purple-blue glossy abstraction.

**Objects for moments:** one object from the product's world (a payment card, a parcel, a notebook), studio lit on a plain background in the exact page color with a soft contact shadow, at the angle the layout needs. Place it overlapping the edge of a card or window, slightly rotated, shadowed in the ramp's darkest color. Everything inside one visual tells the same story: if the list shows invoice INV-0142 for a client, the phone shows the same client and amount.

**Treatments in code** (glyphs, halftone, dither, duotone into the page palette) can make a generated image feel native. Use one only when it fits the character, on the main visual only. Read pixels once, animate at 8 to 12 steps a second at most, pause off-screen.

---

Adapted from unslop by Damir Sokolovsky (CC BY 4.0) and Hallmark by Together AI (MIT). See CREDITS.md.
