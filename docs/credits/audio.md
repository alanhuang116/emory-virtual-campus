# Sounds

Every recording used here is in the public domain or under CC0 1.0 (https://creativecommons.org/publicdomain/zero/1.0/). All of them were cut, cleaned, levelled and mixed by our own tools in `tools/audio/`, and saved as MP3. What is marked "computed" contains no recording at all.

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/audio/birds.mp3` | calls and songs of 19 birds of the Georgia piedmont | field recordings by G. McGrane, Wikimedia Commons, listed below | public domain | single phrases cut out, rumble and hiss removed, brought to one loudness, a little echo of the wood added (`birds.py`) |
| `public/assets/audio/steps.mp3` | footsteps on 13 kinds of ground, landing, clothes | recordings of four authors on OpenGameArt, listed below | CC0 1.0 | single steps cut out, laid over each other, weight and grit computed and added (`steps.py`) |
| `public/assets/audio/rain.mp3` | rain on leaves, rain on pavement | "Rain", U.S. National Park Service, https://www.nps.gov/subjects/sound/sounds-rain.htm | public domain | spread out into long even loops; near drops, splashes and bubbles are computed (`nature.py`) |
| `public/assets/audio/thunder.mp3` | two far rolls, three nearer strokes | "Thunder", U.S. National Park Service, https://www.nps.gov/subjects/sound/sounds-thunder.htm | public domain | cut; the nearer strokes are computed, with the recorded roll beneath them (`nature.py`) |
| `public/assets/audio/night.mp3` | field crickets | "Crickets", U.S. National Park Service, https://www.nps.gov/subjects/sound/sounds-crickets.htm | public domain | made into a loop |
| the same file | katydids and tree crickets of a summer night | computed (`nature.py`) | part of this project | |
| `public/assets/audio/day.mp3` | cicadas of a summer afternoon | computed (`nature.py`) | part of this project | |
| `public/assets/audio/wind.mp3` | leaves in the wind, moving air | computed (`nature.py`) | part of this project | |
| `public/assets/audio/town.mp3` | murmur of many people | readings by volunteers of LibriVox, listed below | public domain | short phrases of 48 voices laid over each other and muffled by distance until no word can be made out (`town.py`) |
| the same file | a small creek | "Stream", U.S. National Park Service, https://www.nps.gov/subjects/sound/sounds-stream.htm | public domain | spread out into an even loop |
| the same file | far traffic | computed (`town.py`) | part of this project | |
| `public/assets/audio/things.mp3` | bark and long call of the eastern grey squirrel | recording by Nonbinary-Naturalist in Savannah, Georgia, https://www.inaturalist.org/observations/172949895 (sound 769230) | CC0 1.0 | single calls cut out, hiss removed, a little echo added (`things.py`) |
| the same file | song of the mourning dove | recording by Anne Parsons (truthseqr) in Joseph D. Grant County Park, California, https://www.inaturalist.org/observations/219983202 (sound 1073774) | CC0 1.0 | one phrase cut out, rumble and other birds filtered away, a little echo added |
| the same file | bicycle bell, rattle and stand of the bicycle, hands on a flying disc, doors of the shuttle | "100 CC0 SFX" by rubberduck, https://opengameart.org/content/100-cc0-sfx | CC0 1.0 | cut, filtered, laid over each other; thuds and hisses are computed |
| the same file | a disc that lands in the grass, small feet in dry leaves | "Different steps on wood, stone, leaves, gravel and mud" by TinyWorlds, see below | CC0 1.0 | cut, played faster, filtered |
| the same file | brakes, the throw of the disc, wings of birds that fly up | computed (`things.py`) | part of this project | |
| `public/assets/audio/drone.mp3` | the drone | "Drone #3" and "Drone #4", recordings of a small quadcopter by Joseph SARDIN, https://bigsoundbank.com/drone-3-s3547.html and https://bigsoundbank.com/drone-4-s3548.html | CC0 1.0 | two steady parts brought to one pitch and one level and joined into a loop (`drone.py`); speed, load and distance come from the flight |
| `src/audio/forge.ts` | bicycle tyres on every kind of ground, the freewheel, cars that pass, the engine of the shuttle, the drone until its recording has arrived | computed in the browser | part of this project | |
| `public/assets/audio/taps.mp3` | pages and book covers | "50 RPG sound effects" by Kenney, https://opengameart.org/content/50-rpg-sound-effects | CC0 1.0 | cut, softened (`taps.py`) |
| the same file | camera shutter | "100 CC0 SFX" by rubberduck, https://opengameart.org/content/100-cc0-sfx | CC0 1.0 | two switches laid behind each other |
| the same file | taps and chimes of the interface | computed (`taps.py`) | part of this project | |

## Birds

| Bird | Recording by G. McGrane | Where it was recorded |
|---|---|---|
| American Crow | https://commons.wikimedia.org/wiki/File:American_Crow.ogg | not stated |
| American Robin | https://commons.wikimedia.org/wiki/File:American_Robin.ogg | North Carolina |
| Blue Jay | https://commons.wikimedia.org/wiki/File:Blue_Jay.ogg | Florida and North Carolina |
| Carolina Chickadee | https://commons.wikimedia.org/wiki/File:Carolina_Chickadee.ogg | Wilkes County, North Carolina |
| Carolina Wren | https://commons.wikimedia.org/wiki/File:Carolina_Wren.ogg | Wilkes County, North Carolina |
| Chipping Sparrow | https://commons.wikimedia.org/wiki/File:Chipping_Sparrow.ogg | Wilkes County, North Carolina |
| Common Flicker | https://commons.wikimedia.org/wiki/File:Common_Flicker.ogg | Wilkes County, North Carolina |
| Common Nighthawk | https://commons.wikimedia.org/wiki/File:Common_Nighthawk.ogg | Gainesville, Florida |
| Eastern Pewee | https://commons.wikimedia.org/wiki/File:Eastern_Pewee.ogg | Wilkes County, North Carolina |
| Eastern Phoebe | https://commons.wikimedia.org/wiki/File:Eastern_Phoebe.ogg | Wilkes County, North Carolina |
| Eastern Towhee | https://commons.wikimedia.org/wiki/File:Eastern_Towhee.ogg | Gainesville, Florida, and Wilkes County, North Carolina |
| Northern Cardinal | https://commons.wikimedia.org/wiki/File:Northern_Cardinal.ogg | Gainesville, Florida, and Wilkes County, North Carolina |
| Pine Warbler | https://commons.wikimedia.org/wiki/File:Pine_Warbler.ogg | Gainesville, Florida, and Wilkes County, North Carolina |
| Red-eyed Vireo | https://commons.wikimedia.org/wiki/File:Red-eyed_Vireo.ogg | Wilkes County, North Carolina |
| Red-shouldered Hawk | https://commons.wikimedia.org/wiki/File:Red-shouldered_Hawk.ogg | Gainesville, Florida |
| Summer Tanager | https://commons.wikimedia.org/wiki/File:Summer_Tanager.ogg | not stated |
| Tufted Titmouse | https://commons.wikimedia.org/wiki/File:Tufted_Titmouse.ogg | Wilkes County, North Carolina |
| White-throated Sparrow | https://commons.wikimedia.org/wiki/File:White-throated_Sparrow.ogg | Wilkes County, North Carolina |
| Wood Thrush | https://commons.wikimedia.org/wiki/File:Wood_Thrush.ogg | Wilkes County, North Carolina |

## Footsteps

| Pack | Author | Used for |
|---|---|---|
| "50 RPG sound effects", https://opengameart.org/content/50-rpg-sound-effects | Kenney, www.kenney.nl | concrete, asphalt, brick, stone, running track, metal, clothes |
| "Fantozzi's Footsteps (Grass/Sand & Stone)", https://opengameart.org/content/fantozzis-footsteps-grasssand-stone | Fantozzi, submitted by qubodup | grass, soil, pine straw and mulch |
| "Different steps on wood, stone, leaves, gravel and mud", https://opengameart.org/content/different-steps-on-wood-stone-leaves-gravel-and-mud | TinyWorlds | wood, leaves, stone, gravel |
| "42 Snow and Gravel Footsteps", https://opengameart.org/content/42-snow-and-gravel-footsteps | Corsica_S, cut by Iwan Gabovitch (qubodup) | snow, gravel |

Splashes on wet ground, the weight of the body and loose grit under the sole are computed.

## Voices in the murmur

Public-domain readings from https://librivox.org, used only as the sound of many people talking at once.

| Language | Book | Read by | Recording |
|---|---|---|---|
| English | The Art of War, Sun Tzu | Moira Fogarty | https://archive.org/details/art_of_war_librivox |
| English | The Adventures of Tom Sawyer, Mark Twain | John Greenman | https://archive.org/details/tom_sawyer_librivox |
| English | The Adventures of Sherlock Holmes, A. Conan Doyle | LibriVox volunteers | https://archive.org/details/adventures_holmes |
| English | Moby Dick, or the Whale, Herman Melville | Stewart Wills | https://archive.org/details/moby_dick_librivox |
| English | Adventures of Huckleberry Finn, Mark Twain | Annie Coleman | https://archive.org/details/huck_finn_librivox |
| English | Pride and Prejudice, Jane Austen | LibriVox volunteers | https://archive.org/details/pride_and_prejudice_librivox |
| English | Dracula, Bram Stoker | LibriVox volunteers | https://archive.org/details/dracula_librivox |
| English | The Adventures of Sherlock Holmes, A. Conan Doyle | Mark F. Smith | https://archive.org/details/adventures_sherlockholmes_1007_librivox |
| English | The Count of Monte Cristo, Alexandre Dumas | LibriVox volunteers | https://archive.org/details/count_monte_cristo_0711_librivox |
| English | Pride and Prejudice (version 3), Jane Austen | Karen Savage | https://archive.org/details/pride_prejudice_krs_librivox |
| English | Peter Pan, J. M. Barrie | LibriVox volunteers | https://archive.org/details/peter_pan_0707_librivox |
| English | The Secret Garden, F. H. Burnett | Kara Shallenberg | https://archive.org/details/secret_garden_librivox |
| English | The Heart of a Mystery, L. T. Meade, R. Eustace | J. M. Smallheer | https://archive.org/details/heartofamystery_2005_librivox |
| Chinese | 孫子兵法 (The Art of War), Sun Tzu | Vivienne Wong | https://archive.org/details/art_of_war_chinese_1506_librivox |
| Spanish | Don Quijote, Volume 1, Miguel de Cervantes | LibriVox volunteers | https://archive.org/details/don_quijote_vol1_0706_librivox |
| Spanish | Las Fábulas de Esopo, vol. 02, Aesop | LibriVox volunteers | https://archive.org/details/fabulas_esopo_02_librivox |
| Spanish | Novelas Cortas, P. A. de Alarcón | Karen Savage | https://archive.org/details/novelas_cortas_krs_librivox |
| Korean | 금수회의록 (Geumsu hoeuirok), Assembly of Animals, Ahn Guk-seon | LibriVox volunteers | https://archive.org/details/animal_meeting_1509_librivox |
| Hindi | Do Sakhiyan, Premchand | Sonali Ekka | https://archive.org/details/dosakhiyan_2512_librivox |
| French | Le Comte de Monte Cristo, Alexandre Dumas | Jc Guan | https://archive.org/details/comte_monte_cristo_jg_librivox |
| Arabic | Kitab Adab al-Dunya w'al-Din, al-Mawardi | Youssef Safiljil | https://archive.org/details/kitab_adab_dunya_1107_librivox |
| Japanese | Oku no Hosomichi, Matsuo Basho | kaseumin | https://archive.org/details/oku_no_hosomichi_librivox |
