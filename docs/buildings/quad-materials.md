# Materials and street furniture of the Quadrangle and the west side

What the walls, roofs, paths and small things in this part of campus are made of, for builders and for whoever paints the textures. **[S]** seen in photographs, **[M]** measured in them or in the lidar, **[D]** from a document (architect's article of 1920, Emory Campus Design Guidelines 2012), **[I]** inferred. The third column of the tables names the kit material that comes nearest (`tools/buildings/materials.json`).

**White balance.** All colours are sRGB medians out of ordinary photographs, not measurements of the stone. "Sun, neutral" are pictures in which white window paint or marble steps came out within 5 units of grey. Open shade on a clear day is blue here (white stone 122,134,144 or 175,181,191), low sun and evening pictures are yellow (white stucco of Rich 220,210,191, cream slabs of Theology 199,182,167). Read a colour only together with its light; for the true surface take the neutral ones. As a rule the marble returns 0.60 to 0.70 of the light (white stones), 0.30 to 0.45 (grey), 0.35 to 0.50 (pink) [I].

## 1. Georgia marble

### 1a. The mixed ashlar of 1916 to 1919 (Carlos Hall, Convocation Hall, Bowden, Callaway): the face of the Quad

First-sawn waste slabs from the quarries at Tate, Georgia, polished and set as a thin facing, "random range regardless of size and colour", joints closed tight with plaster [D].

* **Pattern** [S,M]: rectangles only, all level and upright; **no courses**. A bed joint runs on for one to three stones, seldom more than 1.5 m, then steps by any amount; small square and flat pieces fill the gaps between large ones. No stone is turned, no two neighbours match in veining.
* **Joints** [S]: hairlines under 3 mm. From 5 m one sees the change of colour, not a joint. Never draw grey mortar.
* **Sizes** (Carlos Hall, 45 pink stones measured on the straightened front): width 0.23 / **0.58** / 0.94 m, height 0.19 / **0.44** / 0.65 m (10 % / middle / 90 %), the largest 1.3 × 0.65 and 0.9 × 0.9 m, the smallest 0.2 × 0.2 and 0.45 × 0.1 m; white and grey ones have the same range. Convocation Hall 0.3–1.2 × 0.2–0.55 m; Callaway and Bowden smaller, 0.25–0.9 × 0.2–0.35 m, and calmer because courses run on further.
* **Share of the colours**, by area:

| Building, light | pink, salmon, tan | grey with strong black veins | the rest: white, cream-white, plain pale blue-grey |
|---|---|---|---|
| Carlos Hall, open shade, 58 m² [M] | **24 %** | 9 % dark, 19 % with the half-dark ones | 57–67 % |
| Callaway south wing, sun [M] | **13–18 %**, paler | 2 % dark, 8 % half-dark | about 75 % |
| Callaway north wing, shade [M] | **10–14 %**, tan rather than pink | 11 %, 21 % with the half-dark | 65–70 % |
| Convocation Hall, bright shade [M, small sample] | **10–17 %**, in small pieces | about 20 % [S] | about 65 % |
| Bowden [S, one picture] | about 20 % | about 25 % | about 55 % |

(The figures of the single briefs were read by eye and give Callaway a little too much pink.)

* **The five kinds of stone** [S]:

| Stone | Look | Sun, neutral | Open shade | Kit |
|---|---|---|---|---|
| White | milky, a few soft green-grey clouds or one broad diagonal vein | 211,213,218 to 241,241,240 | 170,172,175 | `marble_slab`, `marble_calico` |
| Pale blue-grey | nearly plain, cool | 189,191,194 | 156,160,168 | same |
| Black-veined ("zebra") | white ground, close wavy black-green streaks 1 to 4 cm wide at 20 to 45 degrees, sometimes curled | 136 to 224 in one stone, middle 163,166,176 | 111,116,127 (dark parts 94,99,109, light 157,160,171) | same |
| Salmon to brown-pink | ribbons along the slab, some with grey-green threads | 229,201,180; 201,175,156; 184,152,138 | salmon 163,132,110, brown 141,126,115 | `marble_pink` |
| Tan to ochre | striped like wood; rare, one or two stones in a hundred on Carlos Hall, more on Callaway north | 206,178,162 with stripes 227,203,188 | 164,146,123 to 179,161,143 | same |

* **Trim out of the same quarries** [S]: pink marble for window edges, friezes under the eaves, corner pilasters (stone set upright, one piece 1 to 2 m high) and arches: 203,193,192 to 190,171,160 in sun, 151,134,125 in shade. White torus 0.3 m high all round the foot: 224,221,223 to 231,227,226.
* **Weathering** [S]: the faces look matt, hardly a reflection. Brown-black dirt sits in the joints of the torus and in a line under it; short black drips below sills; brown runs on the stucco beside the downspouts; edges of the steps are darker. No moss seen on the walls.

### 1b. Large slabs, 1920s to 1950s

* **Candler Library 1926** [S,M]: near-regular courses 0.45–1.1 m high, slabs 1–2.5 m long, neighbours often **book-matched** so that veins make a V or a diamond; grey-white, one pink frieze. Sun 207,210,218, veins 157,163,172, overcast 179,180,179. Kit `marble_white`.
* **Gate 1937** [M]: calm white with long soft grey veins. Tablet in sun 224,225,229, shaft 204,205,211, plinth 172,178,186. Spread within one slab 6 to 14 units, on the plinth 21 to 26.
* **Administration 1955** [S,M]: regular courses 0.44 m high, blocks about 1.2 m, half bond, white-grey; ground storey with channels cut at 45 degrees and boldly streaked stones, tan stains along the channels. Overcast 164,167,171, sun 238,238,238. Kit `marble_ashlar`, `marble_veined`.

### 1c. Thin facings since 1980

* **Carlos Museum 1993**: slabs 1.6–1.9 × 0.97 m in half bond, joints 6–8 mm and dark, pink bands 0.25 m every 2.2 m: sun 220,218,215 and 196,156,139. Kit `marble_panel`, `marble_etowah`.
* **Boisfeuillet Jones, late 1980s** [I date]: corner strips of slabs 0.8 × 1.6 m, book-matched, on white stucco: shade 170,164,162.
* **Entrances round Tull Plaza, 1990s** [I date]: single pink-brown blocks with bold dark veins as accents, 181,142,125. Kit `marble_tull`.
* **Oxford Road Building 2010** [M]: white-grey, stones 0.61 m long, courses of 0.10 / 0.20 / 0.30 / 0.41 m, dark joints 6 mm, flush in white stucco; 6.5 cm edge stones round the windows. Lit 202,196,187, shade 138,134,129.
* **Not from Georgia**: Rosa Borba, Portugal, on Theology 2008 to 2014, PAIS, Goizueta, Nursing [D]: brown-pink with thin dark dashes along the slab, 185,171,162. Kit `marble_rosa`.

## 2. What stands in for marble

| Material | Where | Colour | Notes |
|---|---|---|---|
| Rough cream stucco | basements of all old Quad buildings | 202,187,178; 194,187,185; pinkish 212,191,178 | hand-floated, flakes off in palm-sized grey spots near the ground [S] |
| Smooth stucco, white to cream | Modern Languages, B. Jones, Rich, Math & Science, Emerson, Atwood, PAIS, Oxford Road | sun 230,222,207; 242,236,226; 236,233,228; overcast 218,218,209 | fine joints 1 to 2 cm wide at floor lines and window axes, white one-piece sills |
| Cast stone, tan | portals of 1951 | sun 173,152,133 | smooth, no joints |
| Limestone "Mocha Crema" | PAIS base and bands | 203,191,177 | courses 0.63 m [M] |
| Tan limestone | Oxford Road base, sills, lintels | 213,196,182; 188,175,162 | upright joints every 0.9 m |
| Cast concrete | White Hall, Cannon Chapel | overcast 160,160,154; sun 199,197,194 | see their briefs |
| Granite | walls and kerbs: Elberton or Lithonia | 126,141,147; dark base 76,74,69 | blocks 0.15–0.35 × 0.15–0.6 m, joints under 16 mm; cap 183,183,183 [D,S] |

## 3. Roofs

* **Clay tile**: one-piece S-shaped "Spanish" tile by Ludowici or alike, 0.25 × 0.34 m, of which **0.21 × 0.26 m** shows (maker's sheet) [I for which roof]; Modern Languages has a larger one, rolls 0.25 m, courses 0.35 m [M]. Straight columns up the slope, every lower edge a scallop with a black line of shadow, hips and ridges of half-round tiles 0.35 m long lapping like scales. Slopes 3.5:12 to 5:12.
* **Colour** (close-ups in high sun, June 2010): middle **165,108,94**; neighbours differ by 5 to 10 % in brightness and between brick red and orange-brown, crowns 209,143,128, shaded side 85,45,37; a few in a hundred clearly more orange, single replaced ones sand-yellow [S]. Old roofs of the Quad lean to brown (114,86,85; 101,42,43 in shade), Candler Library is mixed orange and brown, the museum's new tile (2024) is light brown (aerial 159,132,118). Lichen only as a faint grey bloom.
* **Gutter in the slope**: Candler Library, Bowden and Administration carry a copper trough four to five tile rows above the eave (0.6 to 1.1 m), seen from below as a dark or green line; the last rows of tile hang below it. Verdigris 150,185,178 in sun, 107,127,128 in shade, brown where water runs.
* **Slate** on Rich and Schwartz 116,109,101, with copper ridge. Flat roofs: grey gravel or white sheet behind a parapet.
* **Eaves** are the mark of the campus: 1.25 to 1.5 m deep on the old buildings, cream brackets or modillions on a dark soffit, 1 to 2 m and plainer on the later ones.

## 4. Windows, metal

White or cream paint outside: metal casements in small panes (Carlos Hall, Convocation Hall; paint 223,210,180 in warm light), wooden sashes 6/6 or 8/8 (Callaway south wing, Candler Library 231,227,227); dark bronze frames with one large pane and often a transom (Callaway north wing, Rich 30,27,31, White Hall 45,42,36 (estimate)); champagne grey on the buildings since 2000 (193,188,172). Glass lies 0.10 to 0.20 m behind the wall face, at least 0.10 m by rule [D]; blinds half down in many upper windows. Downspouts round, 0.13 m, with ring brackets: dark bronze 41,40,46 on the Quad, verdigris copper on Callaway north, zinc grey since 2008.

## 5. Things that stand about

| Thing | Description | Colour |
|---|---|---|
| Walk lamp | "Lancaster II" [D]: fluted black post 3.66 m on a bell-shaped foot, above it an acorn 0.4 m thick: frosted glass below that looks amber by day, black ribbed hood and finial above, total about 4.6 m (estimate); banner arm on many | black, blue sky in the hood 18,36,57; glass in shade 136,115,79, lit edge 180,154,113 |
| Teak bench | Kingsley-Bate Hyde Park, 1.52 m long [D], upright slats, arms [S] | new 183,112,61 in sun; old silver-grey 178,168,160 in sun, 64,50,28 in evening shade |
| Marble bench | slab about 1.6 × 0.45 × 0.12 m on two blocks, 0.45 m high (estimate), one or two in front of most Quad buildings | sun 207,204,206, shade 132,137,159 |
| Ball-top post with one chain | black square steel post of 5 cm [D], 0.9 m high, about 3 m apart (estimate), along the lawns [S] | black |
| Pipe fence | two rails, 0.9 m, posts every 2.3 m, along sunk areas in front of basements [S] | black |
| Bollard | "Wadsworth" [D], cast aluminium, 0.99 m, domed cap | 28,28,28 at Theology |
| Litter pair | slatted steel drums with a domed lid: dark green for litter, blue for recycling, 0.7 m thick, 1.0 m high (estimate) | in shade 17,27,27 and 6,18,69, lit slats 97,117,114 and 84,104,152 |
| Cycle rack | black wave ("Boa") [D] | black |
| Sign slabs | dark blue panels on two posts; kept plain here | 18,33,65 |

## 6. Paving

| Paving | Where | Colour | Kit |
|---|---|---|---|
| Concrete, joints every 1.5 m or none | main walks of the Quad, 2.4 to 3 m wide | sun 225,210,196; overcast 167,162,147; darkened towards the steps | `walk_concrete` |
| Brick pavers 10 × 20 cm, mixture of four reds and browns [D] | forecourts, crossings, the gate | 150,112,92; shade 109,74,56; purple 92,75,82; new 175,116,108 | `paver_brick`, `paver_herring` |
| Bond | running bond along the way, herringbone in courts and at crossings, granite or white marble strips between fields | | |
| Concrete pavers 0.6 m | roof courts: Theology 177,178,170, Tull Plaza 184,163,155 | | `paver_pale`, `paver_rose` |
| Slate, blue-grey to brown | terraces of Math & Science, Emerson, PAIS | 157,150,125; 113,129,138 | `slate_paving`, `flags_mauve` |
| Steps | white-grey marble on the Quad, 5 to 10 risers | 177,177,186 | `marble_grey` |
| Steps, later buildings | granite: White Hall, Math & Science | overcast 131,132,127; 111,113,107 | `step_granite` |

Main pictures for this page: `callaway/tour_8566`, `tour_8579`, `Calloway_Memorial_Center…May_2015`, `carlos-hall/tour_8177`, `convocation-hall/Old_Theology…`, `administration/tour_8164`, `_flickr/fl_47212…` to `fl_47219…` (roofs, 2010); documents in `_docs/`. Measured with `rectwall.py`, `stoneshare.py`, `polyshare.py` in `.cache/ref/quad/_tools/`.
