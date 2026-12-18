# Credits and licenses

This skill is Alster's merge of three open-source projects, with rules from a fourth. It copies and adapts text from them; the scripts are written from scratch.

Alster's own work in this repository is under the MIT License, in `LICENSE` at the repository root. Text adapted from unslop stays under CC BY 4.0, and text adapted from Hallmark and Astryx under their MIT licenses, below.

## unslop

- By Damir Sokolovsky ([@heydamir](https://x.com/heydamir)), <https://github.com/heydamir/unslop>
- License: Creative Commons Attribution 4.0 International (CC BY 4.0), <https://creativecommons.org/licenses/by/4.0/>
- Used: the audit-direction-passes process, the nine passes, the signs catalog, the token tables (neutral ramps, type scale, radius, motion), the visuals guidance and the prompt recipe.
- Changes: rewritten and merged with Hallmark and Astryx, reconciled where they disagree, shortened, Swedish and Alster rules added. The story-video feature and its scripts were not ported.

## Hallmark

- By Together AI and the Hallmark contributors, <https://github.com/nutlope/hallmark>
- License: MIT (below), Copyright (c) 2026 Hallmark contributors
- Used: the floor and the tier model (floor, reflex, warn) with waivers, ask once, the material inventory, never inventing facts, the mirror and competitor tests, building from the visitor's job, layout numbers, the app-screen and component branches, the redesign keeps and inventory, the fresh-context reviewer and its verdict words, data-viz, forms and state rules, the font lists, and the map of linter checks that `slopcheck.py` reimplements.
- Changes: theme dealing, logs, stamps, the photo library, image generation and the Node tooling were not ported.

## Astryx

- By Meta Platforms, Inc., <https://github.com/meta/astryx>
- License: MIT (below), Copyright (c) 2026 Meta Platforms, Inc.
- Used: frame-first layout, records as rows, the content-line rule, elevation by stacking, one edge language, density tiers and control heights, the non-text contrast suppression test, system, user and agent states, feedback prominence, hover-intent timing, reduced-motion rules, the token skeleton and the evidence rule for reviews.
- Changes: principles only, rewritten; no component code or API.

## UI UX Pro Max

- By Next Level Builder, <https://github.com/nextlevelbuilder/ui-ux-pro-max-skill>
- License: MIT (below), Copyright (c) 2024 Next Level Builder
- Used: rules from its UX guidelines and quick reference, rewritten: forms after an error (error summary, kept values, forgiving formats, unsaved changes), maps (normalized choropleths, ordered ramps, visible attribution, text and keyboard access, clustering, safe popups, reduced motion), charts (a finding in words with a table behind it, keyboard-reachable values, more chart forms), zoom left on, long tokens and clipped text, the WCAG 2.2 rules on obscured focus, dragging and target size, and IME composition and labelling in AI interfaces. Those rows cite WCAG 2.2, GOV.UK and OpenStreetMap's attribution guidelines, which we follow too.
- Not used: the style, color, typography and product databases and the design-system generator (they pick a look by industry, which this skill does not), the landing-page patterns, the motion rules, the pie and gauge recommendations, and the other skills in the repository. The ui-styling skill there is under the Apache 2.0 license and nothing was taken from it.
- The three checks `zoom-disabled`, `break-all` and `map-attribution` in `slopcheck.py` are written from scratch.

## 21st.dev

- <https://github.com/serafimcloud/21st>, MIT, Copyright (c) 2024 21st.dev
- A component registry, not an anti-slop source. Nothing was copied; it informed the rule on restyling registry components.

## MIT License (Hallmark, Astryx, UI UX Pro Max)

Copyright (c) 2026 Hallmark contributors
Copyright (c) 2026 Meta Platforms, Inc.
Copyright (c) 2024 Next Level Builder

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
