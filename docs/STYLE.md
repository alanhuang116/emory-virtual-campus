# Look of the interface: Emory's own style

The interface follows Emory's published brand guide, so that a visitor who comes from emory.edu feels at home. Sources, read 22 December 2026:
<https://brand.emory.edu/color.html>, <https://brand.emory.edu/typography.html>, and the home page <https://www.emory.edu/>.
Screenshots for reference (never shipped) are in `.cache/ref/brand/site_*.jpg`.

## Colours

| Role | Name in the guide | Hex |
|---|---|---|
| main colour: bars, headings, text on light | Emory Blue | `#002F6C` |
| the accent: thin rules, the main button, goal, tracked task | Emory Yellow | `#F2A900` |
| page background, about 80 % of any page | Dogwood White | `#F6F6F6` and white |
| links, selected things, the player's arrow | WaterHub Blue | `#0033A0` |
| darkest ground for bars over the 3D view | Eagle Blue | `#0C2340` |
| pressed or hovered yellow, always together with Emory Yellow | Scepter Gold | `#B58500` |
| soft fills | Emory Yellow 10 %, Emory Blue 10 % | `#FEF6E6`, `#E4E7EF` |
| map categories and small signs only | Candler Lake, Wise Heart, Lullwater, Dusk, Oxford Farm, Wisteria | `#007DBA` `#D14124` `#00482B` `#535486` `#778921` `#C8B8F1` |

Rules from the guide that shape the design: warm white dominates or the picture fills the screen; a blue background covers at most 30 %; accents stay under 20 %;
gold never appears with blue unless Emory Yellow is there too; secondary colours are never the background of more than a third.

## Type

* **Crimson Pro** (SIL Open Font License), extra light (200) or light (300) for titles and headings, slightly tightened (about −0.03 em at display size), in Emory Blue; italics only to stress one word.
  Over the 3D view and at small sizes use regular (400) so that it stays readable.
* **Open Sans** (SIL Open Font License), regular for text, bold or semibold capitals with wide tracking (0.08–0.12 em) for the small labels above titles, buttons and key hints. No italics, no headlines.
* Chinese: a light Song face for titles, a clean sans for text, subset to the characters in use, with a licence that allows shipping.

## Forms

* A deep blue bar with a 4–6 px yellow rule under it is the signature of every Emory page: use it for page headers, the start screen and the talk box.
* Buttons are rectangles with a 2 px radius: yellow with dark blue capitals for the one main action, blue with white text for the second, blue outline for the rest; over a picture a thin white outline (the way to the film on the start page). Labels in pale yellow pills.
* Pages breathe: large margins, big thin headlines, photographs (our own views of the campus) edge to edge. Thin rules instead of boxes and shadows.
* The campus itself supplies the texture: white and grey-pink Georgia marble, red clay tiles, dogwood blossom, black lamp posts with yellow and blue banners. Use it sparingly, as an accent.
* Over the 3D view: as little as possible, white text on translucent Eagle Blue, yellow only for what matters now.

## Limits

* One mark is used: the logo of the Department of Environmental Sciences, as the department supplied it in December 2026 (`public/assets/ui/logo-white.png` on dark grounds, `logo-ink.png` on light ones; `src/ui/brand.ts`). Never redraw, recolour, cut or stretch it, keep room around it, and never put it on a building, a sign or a person.
* No other Emory shield, seal, wordmark, athletics marks or their likeness, and no lettering that imitates the wordmark: they are registered trademarks and need Emory's permission.
* The site names its publisher in plain words: Emory Environmental Sciences, as the department agreed in December 2026. It does not claim to speak for the whole university.
