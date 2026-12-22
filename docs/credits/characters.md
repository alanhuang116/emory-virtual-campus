# People: students, faculty, staff and visitors

The people in this game are invented. Nobody shown is a real member of Emory, and what they say is small talk written for the game.

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/characters/p/f*.bin.gz`, `m*.bin.gz`, `p*.bin.gz` | 38 people: bodies, clothes, hair, faces, skin and cloth textures | **Microsoft Rocketbox Avatar Library**, Mar Gonzalez-Franco, Eyal Ofek and others, © 2020 Microsoft Corporation, https://github.com/microsoft/Microsoft-Rocketbox | MIT, full text in `public/assets/characters/LICENSE-rocketbox.txt` | some heads put on other bodies; prints and brand marks painted out; textures cleaned, sharpened and made recolourable; new glasses; hair edges and eyes made anew; one mesh and one material per person, several levels of detail, a skeleton of 38 bones (`tools/characters/build_people.py`, `glasses.py`, `encode.mjs`) |
| `public/assets/characters/anim.bin.gz` | movements: walking, running, standing, talking, phoning, sitting, waving, nodding, laughing, clapping | motion capture of the same library | MIT, the same text | cut into loops, foot contacts and speeds measured, moved to our skeleton, compressed (`tools/characters/build_anim.py`, `retarget.py`) |
| the same file | jumping, landing, falling, climbing, sitting and lying on the grass, folded arms | **Mesh2Motion**, Scott Petrovic and contributors, https://github.com/Mesh2Motion/mesh2motion-app | CC0 1.0 | moved to our skeleton, cut, corrected |
| no file | riding a bicycle, throwing and catching the disc, pointing, taking a picture, feet on slopes and stairs | computed while the game runs by our own code (`src/characters/rider.ts`, `moves.ts`, `limbs.ts`, `feet.ts`) | part of this project | |
| `public/assets/characters/p/backpack.bin.gz` | backpack | **"Jansport School Backpack, Blue Streak"**, Google Scanned Objects, © 2020 Google LLC, https://fuel.gazebosim.org/1.0/GoogleResearch/models/Jansport_School_Backpack_Blue_Streak | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ | brand patches removed, recoloured in several colours, reshaped to fit the back, simplified, new straps |
| `public/assets/characters/p/kit.bin.gz` | shoulder bag, phone, umbrella | our own models, written as code in `tools/characters/build_bags.py` | part of this project | |
| `public/assets/characters/portraits/*.webp` | pictures of the people to choose from | rendered by our own code from the models above (`tools/characters/portraits.py`) | MIT, as the models | |
| `public/assets/characters/life.json` | busy places, doors, shuttle stops and the way of the campus tour | computed from footpaths, buildings and stops: © OpenStreetMap contributors, https://www.openstreetmap.org/copyright (`tools/characters/build_life.py`); how busy a place is, is our estimate | Open Database License 1.0 | |

The scan of the backpack shows the shape of a product; the maker has nothing to do with this game.
Photographs of students and of campus life were only looked at for comparison, none is shipped and none was traced.

## Published knowledge behind our own code

* The avatars: M. Gonzalez-Franco, E. Ofek, Y. Pan, A. Antley, A. Steed, B. Spanlang, A. Maselli, D. Banakou, N. Pelechano, S. Orts-Escolano, V. Orvalho, L. Trutoiu, M. Wojcik, M. V. Sanchez-Vives, J. Bailenson, M. Slater and J. Lanier, "The Rocketbox Library and the Utility of Freely Available Rigged Avatars", Frontiers in Virtual Reality 1, 2020.
* People from an animation texture: B. Dudash, "Animated Crowd Rendering", GPU Gems 3, chapter 2, 2007.
* Highlights on hair: J. T. Kajiya and T. L. Kay, "Rendering Fur with Three Dimensional Textures", SIGGRAPH 1989.

## Tools

Models are reduced and packed with meshoptimizer by Arseny Kapoulkine, https://github.com/zeux/meshoptimizer, MIT licence.
Textures are packed with KTX-Software by the Khronos Group, https://github.com/KhronosGroup/KTX-Software, Apache License 2.0, and unpacked in the browser by Basis Universal, Binomial LLC, https://github.com/BinomialLLC/basis_universal, Apache License 2.0.
Blender, NumPy and OpenCV were used when building; none of their code is shipped.
