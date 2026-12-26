# People: students, faculty, staff and visitors

The people in this game are invented. Nobody shown is a real member of Emory, and what they say is small talk written for the game.

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/characters/p/f*.bin.gz`, `m*.bin.gz`, `p*.bin.gz` | 64 people in 156 sets of clothes: bodies, clothes, hair, faces, skin and cloth textures | **Microsoft Rocketbox Avatar Library**, Mar Gonzalez-Franco, Eyal Ofek and others, © 2020 Microsoft Corporation, https://github.com/microsoft/Microsoft-Rocketbox | MIT, full text in `public/assets/characters/LICENSE-rocketbox.txt` | some heads put on other bodies; prints and brand marks painted out; textures cleaned, sharpened and made recolourable; new glasses; hair edges and eyes made anew; older faces and heavier or slighter bodies from the same scans; one mesh and one material per person, several levels of detail, for the distance a closed figure wrapped around the original and painted from it, a skeleton of 38 bones, long garments prepared so that they hang over the legs instead of moving with them; more clothes for winter, rain and sport sewn from them, with cloth, quilting and knitted caps of our own (`tools/characters/build_people.py`, `glasses.py`, `tailor.py`, `knitwear.py`, `far.py`, `encode.mjs`, `drape.mjs`) |
| `public/assets/characters/anim.bin.gz` | movements: walking, running, standing, talking, phoning, sitting, waving, nodding, laughing, clapping | motion capture of the same library | MIT, the same text | cut into loops, foot contacts and speeds measured, moved to our skeleton, compressed (`tools/characters/build_anim.py`, `retarget.py`) |
| the same file | the legs while walking and running (joint curves of the thigh, knee, foot and pelvis at eight walking and three running speeds) | **R. K. Fukuchi, C. A. Fukuchi, M. Duarte**, "A public dataset of running biomechanics and the effects of running speed on lower extremity kinematics and kinetics", 2017, https://doi.org/10.6084/m9.figshare.4543435; **C. A. Fukuchi, R. K. Fukuchi, M. Duarte**, "A public dataset of overground and treadmill walking kinematics and kinetics in healthy individuals", 2018, https://doi.org/10.6084/m9.figshare.5722711 | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ | averaged over the young adults (24 walkers) and the runners (31), brought to our speeds and to the lengths of our figures (`tools/characters/gait.py`) |
| the same file | jumping, landing, falling, climbing, sitting and lying on the grass, folded arms | **Mesh2Motion**, Scott Petrovic and contributors, https://github.com/Mesh2Motion/mesh2motion-app | CC0 1.0 | moved to our skeleton, cut, corrected |
| `public/assets/characters/doings/ball.bin.gz`, `salsa.bin.gz`, `yoga.bin.gz`, `fit.bin.gz` | two who throw a football to each other, kicking a ball, stretching, three couples dancing salsa, yoga, a fitness class | **Carnegie Mellon University Graphics Lab Motion Capture Database**, http://mocap.cs.cmu.edu, recordings 10_01, 10_02, 10_05, 11_01, 13_29, 14_20, 33_01 with 34_01, 42_01, 60_01 with 61_01, 60_08 with 61_08, 60_11 with 61_11, 113_28, 113_29; read from the BVH version by B. Hahne. *The data used in this project was obtained from mocap.cs.cmu.edu. The database was created with funding from NSF EIA-0196217.* | free to use and to include in products; the recordings themselves may not be resold, not even converted | moved to our skeleton, feet and hands put on the ground, cut into loops, those who dance or throw together kept together; the way of the football follows from their hands (`tools/characters/bvh.py`, `together.py`) |
| `public/assets/characters/doings/dance.bin.gz`, `talk.bin.gz` | dancing in a group, clapping, cheering, presenting, explaining, drinking, taking a picture | motion capture of the Microsoft Rocketbox library, as above | MIT, the same text | as above |
| no file | riding a bicycle, driving a wheelchair, throwing and catching the disc, pointing, taking a picture, feet on slopes and stairs | computed while the game runs by our own code (`src/characters/rider.ts`, `chair.ts`, `moves.ts`, `limbs.ts`, `feet.ts`) | part of this project | |
| `public/assets/characters/p/backpack.bin.gz` | backpack | **"Jansport School Backpack, Blue Streak"**, Google Scanned Objects, © 2020 Google LLC, https://fuel.gazebosim.org/1.0/GoogleResearch/models/Jansport_School_Backpack_Blue_Streak | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ | brand patches removed, recoloured in several colours, reshaped to fit the back, simplified, new straps |
| `public/assets/characters/p/kit.bin.gz` | shoulder bag, phone, umbrella | our own models, written as code in `tools/characters/build_bags.py` | part of this project | |
| `public/assets/characters/p/things.bin.gz` | what people on the lawn have beside them: blankets, books, laptop, bottle, cup, bags put down; the wheelchair | our own models and patterns, written as code in `tools/characters/build_things.py` and `build_chair.py`; the two backpacks are the scan above | part of this project; the backpacks CC BY 4.0 as above | the blankets were simulated as cloth; the wheelchair has usual sizes and follows no maker's model |
| `public/assets/characters/portraits/*.webp` | pictures of the people to choose from | rendered by our own code from the models above (`tools/characters/portraits.py`) | MIT, as the models | |
| `public/assets/characters/treads.json` | where the steps of the outdoor stairs lie, so that feet are put on them | read from the building and stair models of this project (`tools/characters/treads.mjs`) | as those models, see `docs/credits/buildings.md` and `props.md` | |
| `public/assets/characters/life.json` | busy places, doors, shuttle stops, the way of the campus tour, the ways that somebody in a wheelchair can take, and where people keep on stairs, at edges and beside walls | computed from footpaths, buildings and stops: © OpenStreetMap contributors, https://www.openstreetmap.org/copyright (`tools/characters/build_life.py`, `wheels.mjs`, `stairs.mjs`); how busy a place is, is our estimate | Open Database License 1.0 | |

The scan of the backpack shows the shape of a product; the maker has nothing to do with this game.
Photographs of students and of campus life were only looked at for comparison, none is shipped and none was traced.

## The 64 people and the models they are made of

The names are those of the Microsoft Rocketbox Avatar Library (MIT); 59 of its models are used, those below and those of the next table together. "Body" also stands for the clothes, "head" for face and hair.

| Person | Clothes as shown | Body | Head |
|---|---|---|---|
| f01 | Shirt and jeans | Female_Adult_01 | the same |
| f02 | Sweater and denim skirt | Female_Adult_02 | Female_Adult_11 |
| f03 | Scoop tee and light jeans | Female_Adult_17 | Female_Adult_03 |
| f04 | Leather jacket, cargo trousers | Female_Adult_04 | the same |
| f05 | Blazer and jeans | Female_Adult_05 | the same |
| f06 | Long tunic and headscarf | Female_Adult_06 | the same |
| f07 | Belted jacket, jeans, boots | Female_Adult_07 | the same |
| f08 | Grey tee and jeans | Female_Adult_08 | the same |
| f09 | Long cardigan and trousers | Female_Adult_09 | Female_Adult_02 |
| f12 | Zip hoodie and denim shorts | Female_Adult_12 | the same |
| f13 | Tank top and cargo pants | Sports_Female_02 | the same |
| f14 | Wrap cardigan and jeans | Female_Adult_14 | the same |
| f15 | Long hair, tee and jeans | Female_Adult_17 | Female_Adult_15 |
| f16 | Blue shirt, skirt and boots | Female_Adult_15 | Medical_Female_01 |
| f17 | Green tee and light jeans | Female_Adult_17 | the same |
| f31 | Knit cardigan and jeans | Female_Adult_14 | Business_Female_01 |
| f32 | White shirt and jeans | Female_Adult_01 | Business_Female_01 |
| f33 | Olive jacket and jeans | Female_Adult_07 | Female_Adult_11 |
| f34 | Hoodie and shorts | Female_Adult_12 | Sports_Female_02 |
| f35 | Natural curls, tee and jeans | Female_Adult_08 | Female_Party_02 |
| f36 | Navy tee and jeans | Female_Adult_17 | Female_Adult_08 |
| m01 | Striped polo and shorts | Male_Adult_01 | the same |
| m02 | V-neck sweater | Male_Adult_02 | the same |
| m04 | Dark jacket over a hoodie | Male_Adult_04 | the same |
| m06 | Henley and dark jeans | Male_Adult_06 | the same |
| m07 | Wool jacket and jeans | Male_Adult_07 | the same |
| m08 | Blue shirt, sleeves rolled | Male_Adult_08 | the same |
| m09 | Dark tee and light jeans | Male_Adult_09 | the same |
| m10 | Track jacket | Male_Adult_10 | the same |
| m11 | Short-sleeved shirt and jeans | Male_Adult_11 | the same |
| m12 | Denim jacket | Male_Adult_12 | the same |
| m16 | Blue tee and jeans | Male_Adult_16 | the same |
| m17 | Windbreaker and cap | Male_Adult_17 | the same |
| m18 | Hoodie, hood up | Male_Adult_18 | the same |
| m20 | Hoodie and dark jeans | Male_Adult_20 | the same |
| m21 | Hoodie, long locs | Male_Adult_20 | Sports_Male_03 |
| m22 | Tee and jeans | Male_Adult_16 | Business_Male_05 |
| m23 | Shirt and dark jeans | Male_Adult_08 | Business_Male_02 |
| m24 | Long-sleeved top and jeans | Male_Adult_06 | Male_Adult_07 |
| m25 | Running kit | Sports_Male_04 | the same |
| m26 | Flannel shirt and beanie | Delivery_Male_01 | the same |
| m27 | Plain tee and light jeans | Male_Adult_09 | Medical_Male_01 |
| m28 | Zip jacket and jeans | Male_Adult_17 | Business_Male_01 |
| m29 | Tee and jeans | Male_Adult_16 | Business_Male_06 |
| p03 | Tweed jacket | Male_Adult_03 | the same |
| p05 | Travel vest | Male_Adult_05 | the same |
| p13 | Waistcoat and jeans | Female_Adult_13 | the same |
| p14 | Shirt and khakis | Male_Adult_14 | the same |
| p15 | Wool blazer and glasses | Business_Female_02 | the same |
| p16 | Cardigan and dark trousers | Female_Adult_09 | the same |
| p17 | Suit jacket and skirt | Business_Female_03 | the same |
| p18 | Waistcoat and shirt | Business_Male_04 | the same |
| p19 | Shirt, tie and jeans | Business_Male_07 | the same |
| p20 | White shirt, black trousers | Business_Male_06 | the same |
| p21 | Argyle jumper and jeans | Male_Adult_13 | the same |
| p22 | White coat | Medical_Female_02 | the same |
| p23 | Scrubs | Medical_Female_01 | the same |
| p24 | White coat and tie | Medical_Male_03 | the same |
| p25 | Scrubs | Medical_Male_04 | the same |
| p26 | Denim shirt and cap | Wood_Male_01 | the same |
| p27 | Blazer and dark trousers | Business_Female_02 | Female_Party_02 |
| p28 | Shirt, khakis and glasses | Male_Adult_14 | Business_Male_04 |
| p29 | Sweater and dark trousers | Male_Adult_02 | Business_Male_02 |
| p30 | Light jacket and jeans | Female_Adult_05 | Sports_Female_02 |

## What they wear in other weather and for sport

92 more sets of clothes for the same people (`f12w` is `f12` in winter; w: cold, r: rain, y: sport on a warm day, t: sport on a cool one, s: soccer kit). Each garment is made from the models named here, by `tools/characters/tailor.py`: prints, stripes, emblems and lettering taken out, another cloth painted and embossed, down quilted, sleeves, tights and gloves drawn on. The knitted caps are our own (`knitwear.py`). No maker, club or team is shown.

| Garment | What it is | Made from | Worn by |
|---|---|---|---|
| parka_f | Parka and dark trousers | Medical_Female_03 | f01w |
| parka2_f | Parka, dark jeans, boots | Medical_Female_03, Female_Adult_14 | f15w, f36w |
| parka_m | Parka and dark trousers | Medical_Male_02 | m04w, p05w |
| parka2_m | Parka and jeans | Medical_Male_02, Male_Adult_13 | m12w, m28w |
| rain_f | Rain jacket and jeans | Medical_Female_03, Female_Adult_01 | f03r, f08r, f15r, f34r, f35r, f36r, p15r |
| rain_m | Rain jacket and jeans | Medical_Male_02, Male_Adult_17 | m06r, m12r, m16r, m21r, m23r, p03r, p05r, p28r |
| rain2_f | Hooded rain jacket and boots | Female_Adult_04 | f01r, f09r, f12r, f31r, p27r |
| rain2_m | Hooded rain jacket and jeans | Male_Adult_17 | m01r, m04r, m09r, m10r, m17r, m28r |
| puffer_f | Down jacket, dark jeans, boots | Female_Adult_12, Female_Adult_14 | f12w, f35w |
| puffer2_f | Light down jacket, trousers, boots | Female_Adult_04 | f03w, f34w |
| puffer_m | Down jacket and jeans | Male_Adult_17 | m09w, m17w |
| puffer2_m | Light down jacket and jeans | Male_Adult_10, Male_Adult_13 | m01w, m10w |
| coat_f | Wool coat and dark trousers | Medical_Female_02 | f09w, p15w, p27w |
| coat_m | Wool coat, shirt and tie | Medical_Male_03 | p03w, p28w |
| coat2_m | Wool coat over a jumper | Medical_Male_03 | m23w |
| shell_f | Softshell jacket and trousers | Security_Female_01 | f08w |
| belt_f | Belted jacket, jeans, boots | Female_Adult_07 | f31w |
| field_m | Field jacket and trousers | Military_Male_05 | m06w |
| work_m | Canvas jacket and jeans | Construction_Male_05, Male_Adult_13 | m16w, m21w |
| kit_m | Soccer kit | Sports_Male_02 | m16s, m21s |
| kit2_m | Soccer kit | Sports_Male_03 | m10s, m12s |
| kitc_m | Soccer kit over a base layer | Sports_Male_02 | m16t, m21t |
| kitc2_m | Soccer kit over a base layer | Sports_Male_03 | m12t |
| tee_m | T-shirt and running shorts | Sports_Male_02, Sports_Male_04 | m04y, m06y |
| teec_m | Running shorts over tights | Sports_Male_02, Sports_Male_04 | m04t |
| track_m | Track suit | Male_Adult_10 | m06t, m10t |
| hood_m | Hoodie and track trousers | Male_Adult_20, Male_Adult_10 | m23t, m28t |
| yoga_m | T-shirt and track trousers | Sports_Male_02, Male_Adult_10 | m01y, m12y, m16y, m23y, m28y |
| kit_f | Soccer kit | Female_Adult_08, Female_Adult_12 | f08s, f12s, f31s, f35s |
| kitc_f | Soccer kit over a base layer | Female_Adult_08, Female_Adult_12 | f08t, f31t, f35t |
| tee_f | T-shirt and sport shorts | Female_Adult_17, Female_Adult_12 | f01y |
| run_f | T-shirt and leggings | Female_Adult_17, Sports_Female_02 | f03y, f08y, f09y, f12y, f15y, f31y, f34y, f35y, f36y |
| runc_f | Long-sleeved sport top and gloves | Female_Adult_17, Sports_Female_02 | f01t, f09t, f15t |
| track_f | Zip hoodie and leggings | Female_Adult_12, Female_Adult_17, Sports_Female_02 | f12t |

## Published knowledge behind our own code

* The avatars: M. Gonzalez-Franco, E. Ofek, Y. Pan, A. Antley, A. Steed, B. Spanlang, A. Maselli, D. Banakou, N. Pelechano, S. Orts-Escolano, V. Orvalho, L. Trutoiu, M. Wojcik, M. V. Sanchez-Vives, J. Bailenson, M. Slater and J. Lanier, "The Rocketbox Library and the Utility of Freely Available Rigged Avatars", Frontiers in Virtual Reality 1, 2020.
* People from an animation texture: B. Dudash, "Animated Crowd Rendering", GPU Gems 3, chapter 2, 2007.
* Highlights on hair: J. T. Kajiya and T. L. Kay, "Rendering Fur with Three Dimensional Textures", SIGGRAPH 1989.

## Tools

Models are reduced and packed with meshoptimizer by Arseny Kapoulkine, https://github.com/zeux/meshoptimizer, MIT licence.
Textures are packed with KTX-Software by the Khronos Group, https://github.com/KhronosGroup/KTX-Software, Apache License 2.0, and unpacked in the browser by Basis Universal, Binomial LLC, https://github.com/BinomialLLC/basis_universal, Apache License 2.0.
Blender, NumPy, SciPy, scikit-image, Numba, OpenCV, Pillow and sharp were used when building; none of their code is shipped.
