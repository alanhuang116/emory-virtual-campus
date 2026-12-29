# Sources

This file lists every page that the visitor content in `data/content/` rests on, and what was taken from it.
Each entry gives the day on which the page was read. On December 22, 2026 all links of the texts were opened once more, and every
one answered. The ids (S001, S002, ...) are the ones used in `places.json` and `visit.json`; the same list is available to the program as
`data/content/sources.json` (`id`, `title`, `publisher`, `url`, `accessed`). The one-page version for visitors, shown in the game, is
[docs/credits/content.md](credits/content.md).

This project is not an official Emory University product. Texts are written for this project in our own words. The few
short quotations are inscriptions that can be read on site, and they stand in quotation marks.

Contents: [About the files](#about-the-files) · [Things that will change](#things-that-will-change) ·
[Name and status changes since OpenStreetMap](#name-and-status-changes-since-openstreetmap) ·
[Could not confirm](#could-not-confirm) · [Where sources disagree](#where-sources-disagree) · [Source list](#source-list)

## About the files

* `places.json`: 55 places in the core box. `x`, `y` are campus metres (east, north). `importance` is 1 for a must-see,
  2 for worth a stop, 3 for good to know. **1 is the highest**, so sort ascending. Besides the fields of the first version:
  * `looks`: what the place looks like, worded so that it works after "Look for" and after 找, without a full stop. Our own description,
    from published photographs and the aerial of October 2025, not a quotation.
  * `door`: `text` says what is behind the door, in two sentences at most; `open` is `public` (anybody, in opening hours), `guest` (with a
    ticket, a service, an appointment or as somebody's guest), `card` (EmoryCard only) or `home` (people live there). Only places with
    something worth saying have one. `x`, `y` stand in for places that `public/assets/buildings/doors.json` does not know.
  * `access`: where the accessible entrance is, from Emory's access map of March 6, 2026 and the pages named with the place. That map marks none
    for Candler Library, Bowden Hall, White Hall, Callaway Center, Administration Building, Cannon Chapel, Alabama Hall, the WoodPEC, Glenn Memorial,
    the Depot, Winship and Pitts Theology Library, so these have no text. No text means "not known", not "no access".
* `visit.json`: 12 topics for somebody who plans a real visit. Prices, hours and timetables are left out on purpose; each topic links to the
  official page that has the current ones. `checkedOn` is the day on which the linked pages were opened.
* `routes.json`: five suggested walks as ordered place ids. No distances or times: the program works them out. What the walk `environment` tells rests on
  [S251](#s251) to [S269](#s269), and for the wells, the bicycle workshop and the WaterHub also on [S123](#s123), [S219](#s219) and [S182](#s182).
* `art.json`: 14 outdoor works of art with artist, year, material, position and what to look for. The positions are those of the models in the game
  (`data/geo/props.json`): from the lidar survey or the aerial of October 2025 where a work can be seen there, otherwise from OpenStreetMap.
* `dialogue.json`: 548 lines for the people on campus, and after them sixteen students with a first name and nine lines each. All of them and their small talk
  are invented, the majors are real; what they say about Emory rests on the sources of the place that the line belongs to, or on [S221](#s221) to [S230](#s230).
  `src/play/talk.ts` reads the tags:
  * What a line is for, one tag at most: `greeting`, `farewell`, `what` ("What is this building?", said in the order of the file), `like` ("What do you
    like here?"). Lines without such a tag answer "Any stories about this place?" when they have a `place:` tag, "What is it like to study here?"
    (or teach, work here, or "What brings you here?") when they are about studies or life and name who speaks, and "How is your day going?" otherwise.
    `thing:<kind>` is not said by anybody: it is the text of a blue-light phone, a shuttle shelter or a repair stand.
  * Conditions, all of which must be true at that moment: time (`morning`, `noon`, `afternoon`, `evening`, `night`), `day` (it is light),
    weather (`clear`, `partly`, `overcast`, `rain`, `storm`, `fog`, `snow`), season (`spring`, `summer`, `autumn`, `winter`),
    who speaks (`student`, `faculty`, `staff`, `visitor`) and what they are doing (`walk`, `run`, `sit`, `lawn`, `phone`, `group`).
    Lines without a speaker are also said by visitors.
  * `place:<id>`: only near that place. A bare place id: may be said anywhere, but is preferred there.
  * `do:<gesture>` goes with the line. All other tags name what it is about, so that two lines on the same subject do not follow each other.
  * A student with a name is a record without `en`: `figure` is the face they always have (the beginning of the id in `src/characters/people.ts`), `cast` and `pitch` the
    recorded voice, `lines` what only they say. Two more tags are used there: `major` answers "What do you study?", and a line with `more` waits until the one without it has been heard
    ("you again", "What is your major like?").
* The campus asks nothing of its visitors, so there are no tasks and no passport any more. `tasks.json` and `trail.json` are gone; what they told
  is now said by the people on the spot, and in the texts of the places.
* Chinese names of buildings: Emory has no official Chinese names for most of them. The forms used here are translations or
  common transliterations, chosen so that a visitor can match them with the English sign.

## Things that will change

Check these texts again on or after the date given.

| When | What changes | Where it is mentioned | Source |
|---|---|---|---|
| January 6, 2027 | Carlos Museum: free admission and new opening days begin | `carlos-museum`; visit: `museums` | [S028](#s028) |
| January 11, 2027 | Woodruff Library and the Health Sciences Library: EmoryCard needed at all outside doors | `woodruff-library` (tip and door); visit: `museums` | [S020](#s020) |
| Mid-January 2027 | Free tickets for the exhibition in Convocation Hall become available | `convocation-hall` (tip and door); visit: `museums` | [S036](#s036) |
| May 15, 2027 | Last day of that exhibition: remove the mentions afterwards | `convocation-hall` (tip and door); visit: `museums` | [S036](#s036) |
| May 2027 | Commencement: the hotel's reservations for 2027 are open, drop the year afterwards | visit: `staying` | [S207](#s207) |
| Summer 2027 | The Ridge, second phase, is planned to open | `the-ridge` | [S198](#s198) |
| Not announced | Demolition of the former Egleston hospital, then an open space | `former-egleston-hospital` | [S197](#s197) |
| Every year | Gate Crossing in August, Homecoming in the fall, Dooley's Week in spring, Commencement in May | several places, dialogue | [S069](#s069), [S119](#s119), [S004](#s004) |
| Every year | A newer year than 2023 for the electricity of the solar projects | walk: `environment`, stop 4 | [S257](#s257) |

## Name and status changes since OpenStreetMap

Coordinates are campus metres. "Show" is the name to use on signs and on the map. Bold rows matter most.

| Where (x, y) | OpenStreetMap | Show | Basis |
|---|---|---|---|
| **(407, 383), (455, 322)** | Two unnamed hospital buildings (`way/51313248`, `way/122487428`), the children's hospital "Egleston" | **Closed since September 2024, owned by Emory since November 2025, to be demolished.** Do not show it as a working children's hospital. The June 2026 map legend still lists it | [S197](#s197), [S161](#s161) |
| **(700, 158), (768, 124)** | "Emory Graduate Housing" (`way/1268449468`, `way/1268449467`) | **The Ridge**, Building B (700, 158) and Building A (768, 124). Opened in July 2024 | [S189](#s189), [S161](#s161), [S198](#s198) |
| **about x 600 to 690, y 170 to 290** | Nothing | **The Ridge, second phase: under construction**, an L-shaped building of 383 beds around two sides of the parking deck, planned for summer 2027 | [S198](#s198), [S161](#s161) |
| **(-100, -244)** | Nothing. The gate is missing | **Haygood-Hopkins Gate**, the main entrance: two marble pillars at about (-103, -241) and (-97, -247), iron arch and lantern between them over Dowman Drive, curved marble wall | [S066](#s066), [S189](#s189) |
| **(104, 693)** | R. Randall Rollins Building (`way/1118927410`) | Name correct. **Ten floors, finished in 2022.** The lidar was flown before it was complete, so the measured roof is far too low | [S172](#s172) |
| (111, 434) | "Longstreet-Means Parking Deck" (`way/167777685`) | Underground, below the lawn of Wagner Quadrangle: show no building. Leave the name out. The hall was renamed Eagle Hall in June 2021 and the June 2026 legend says "Eagle Residence Hall"; the map index of March 2026 and the shuttle stop list still print the old name | [S156](#s156), [S161](#s161), [S189](#s189), [S184](#s184) |
| (375, 58) | "Emory University Hospital Tower" (`way/293658372`) | Emory University Hospital, J-Wing | [S161](#s161) |
| (190, 51) | "Hospital Annex" (`relation/1583249`) | Emory University Hospital, Education Annex | [S161](#s161) |
| (149, 812) | "The Emory Clinic" (`way/98280771`) | 1525 Clifton Road Building (Student Health Services and a primary care clinic) | [S161](#s161), [S065](#s065) |
| (557, -24) | "Emory Police Department" (node at the North Decatur Building) | Headquarters is now at 1547 Clifton Road, `way/98284098`, (116, 838) | [S210](#s210) |
| (-528, 705) | "Spanish House" (`way/51287234`) | CASA Emory, as in the June 2026 legend (the March 2026 index still has the old name) | [S161](#s161), [S189](#s189) |
| (-217, 500) | "Sorority Complex" (`way/51312708`) | Sorority Village, 11 Eagle Row, a row of houses A to J | [S157](#s157), [S189](#s189) |
| (-258, 332) | "Black Student Alliance House" (`way/51286262`) | Eagle Row House 22, as on the official map | [S161](#s161) |
| (196, -86) | "Goizueta Foundation Building" (`way/65956875`) | Goizueta Foundation Center | [S098](#s098) |
| (385, -73) | "Macmillan - Gambrell Hall" (`way/51300212`) | Two buildings in one: Gambrell Hall (law school) and the Hugh F. MacMillan Law Library | [S161](#s161) |
| (93, 627) | "O. Wayne Rollins Research Building" (`way/42562695`) | O. Wayne Rollins Research Center | [S161](#s161) |
| (464, 187) | "Physician's Parking Deck" (`way/112921498`) | Physicians' Parking Deck | [S161](#s161) |
| (614, 206) | Unnamed parking building (`way/1268449469`) | Ridgewood Parking Deck | [S189](#s189) |
| (-341, 154), (-368, 290) | "Peavine Surface Lot" and "Peavine Parking Deck" | Visitors use the lot. The two decks north of it are for Emory permit holders | [S065](#s065), [S189](#s189) |
| (326, 796) | A building without a name (`way/210769474`) | Most likely the Marcus Hillel Center: the official map prints that name about 17 m from the middle of this building | [S189](#s189) |
| (-18, 144) | "Quadrangle Energy Plant" (`way/171973383`, below ground) | Not a building to look at but Tull Plaza, the paved deck where the Whisper Chair stands. In the 2018 lidar it is flat, about 760 square metres, at 275.6 m; the bare-ground grid runs about 4 m lower there | [S220](#s220), [S017](#s017) |
| (497, -40) | "Gambrell Parking Deck" (`way/41169864`) | Correct. It was called Lowergate South until recently, and some signs and lists may still say so | [S065](#s065), [S161](#s161) |
| (-83, 12) | "Convocation Hall" (`way/41109070`) | Correct. The official legend still says "Old Theology Building (construction site)"; the work ended in 2019 | [S034](#s034), [S161](#s161) |
| (263, -279) | "SunTrust" (`way/41108833`) | Truist | [S073](#s073) |
| (-236, -219) | "Zoës Kitchen" (node) | Cava, 1385 Oxford Road | [S073](#s073) |
| Emory Village | Supercuts (-148, -305), "Tutor" (-155, -307), Lucky's Burger & Brew (-181, -315), rise-n-dine (-190, -318), Yogli Mogli (-203, -248), Romeo's NY (-209, -242), Doc Chey's Dragon Bowl (-215, -292) | Leave these signs out: none of them is in the list of the Emory Village Alliance | [S073](#s073) |
| Eagle Row | Greek letters on ten houses | Show street numbers only. The official map does the same, because chapters move | [S161](#s161) |
| Many | `WPT...` points, names of single laboratories, valet parking lots | Survey points and private names: do not show | [S220](#s220) |

Named in `buildings.json` but missing from `named_places.tsv`: Alumni Memorial University Center (`relation/7249634`, (116, 313)), Dobbs Hall
(`relation/1629347`, (-29, 232)), Rich Memorial Building (`relation/1629348`, (112, -130), "Rich Building" in OpenStreetMap), and Woodruff Memorial Research
Building (`relation/1629346`, (163, 238)).

Public art missing from OpenStreetMap: Resting Figure, a bronze beyond the northeast corner of Callaway Center ([S017](#s017)), about 3.7 m tall,
at about (56, 110); and the white trolley-rail sculpture in a fountain in the Emory Village plaza ([S071](#s071)).

## Could not confirm

These points are left out of the texts, or worded so that they claim nothing.

1. How far the demolition of the former Egleston hospital has come. No news page of 2026 mentions it.
2. How visitors will enter Woodruff Library after January 11, 2027. The announcement speaks only of students, faculty and staff, while the
   visitor page still welcomes the public with photo ID. The texts tell readers to ask first.
3. Whether the information booth on Dowman Drive (-124, -157) is staffed, and when.
4. The exact spots of two works of art. The trolley-rail sculpture stands most likely in the curved white fountain wall at about (-154, -261), west of the
   roundabout, and Resting Figure at about (56, 110). For the bench by Harold Rittenberry, our sources differ by about 10 m.
5. Which fraternity or sorority lives in which house this year.
6. All the rules of Lullwater Preserve, for example on dogs. The texts say only: daylight, on foot, leave the house in peace.
7. Whether admission tours are given in languages other than English.
8. Whether a single guest can pay at the door of the Dobbs Common Table. Group vouchers are confirmed.
9. Whether SafeRide takes visitors. Its page does not say who may ride.
10. Which Egyptian mummies are on view on a given day. The texts speak of the collection, not of a display.
11. A rule for casual snapshots on campus. The published rule concerns planned photography and filming.
12. The present state of the memorials to enslaved laborers that Emory has announced for its campuses. Not mentioned.
13. The architect of the Woodruff Library tower, the opening year of the Oxford Road Building and the green rating of the Math and Science Center. Not mentioned.
14. The shop list of Emory Village is as good as the Emory Village Alliance keeps it; shops change quickly, so the texts name none.
15. Whether the doors of the Student Center, the AMUC and the Depot need a card in the daytime. The texts do not say.
16. Whether the motor that once turned Construction #200 still runs. The text does not promise that it moves.
17. The complete list of outdoor art. The page of Emory's Public Art Committee could not be opened, so `art.json` rests on the walking tour [S216](#s216), Emory News [S017](#s017)
   and pages about the artists. The tour marks two works as temporarily deinstalled, The Wave by James Clover and an untitled piece by Dorothy Berge; they are left out.
18. The bicycle repair stands. Their places come from OpenStreetMap alone; the free student workshop, the Fixie, is confirmed ([S219](#s219)).
19. How much English ivy grows in Baker Woodland today. The model spreads it over the floor of all woods. The walk `environment` tells how much was pulled out in 2000 ([S254](#s254))
   and that helpers were called in again in April 2024 ([S256](#s256)), not how much is left.
20. How the plants on the roof of the Math and Science Center are doing. No green can be made out there in the aerial of October 2025, so the walk tells the story only up to 2017 ([S251](#s251)).

## Where sources disagree

* **Candler Library, renovation:** 2003 in the Emory News feature of December 2026 ([S009](#s009)); 2004 on the historian's page ([S012](#s012)). Used: 2003.
* **Winship Cancer Institute, founding gift:** 1937 on Emory's health sciences timeline ([S018](#s018)); 1939 on the historian's page ([S170](#s170)). Used: 1937.
* **Grace Crum Rollins Building:** 1993 in the campus master plan ([S137](#s137)); 1994 on the film locations page ([S173](#s173)) and on the historian's page ([S174](#s174));
  dedicated on February 9, 1995, says the school itself ([S172](#s172)). Used: dedicated in 1995.
* **Dobbs Hall:** construction in 1916 on the historian's page ([S140](#s140)); "built in 1917" on the conference housing page ([S141](#s141)). Used: begun in 1916.
* **Front building of Woodruff Library:** Emory pages say 1995 ([S015](#s015), [S016](#s016)). The text says "in the 1990s".
* **Outdoor art, year of the work and year on campus:** the two are often mixed up. Tower One is dated 2003 in the walking tour ([S216](#s216)) and was
  installed in 2004 according to Emory News ([S017](#s017)). `year` in `art.json` is the year given by the tour, and the texts say when a work came to campus.
* **Planted roof of the Math and Science Center:** renewed in the spring of 2017 says the news of that summer ([S251](#s251)), in 2016 the interactive map ([S262](#s262)). Used: 2017.
  The map calls it the first green roof on campus, but the WoodPEC had one in 1983 ([S261](#s261)). The walk does not call it the first.
* **Goizueta Business School, LEED Gold for existing buildings:** the first building "on a university campus" in the report of 2005 ([S258](#s258)), the first in the country on the interactive map ([S262](#s262)).
  Used: the narrower claim.


## Source list

Each entry: title, publisher, address, date opened, then the claims that rest on it.

1. <a id="s001"></a>**S001** Campus master plan: history (the refounding in Atlanta). Emory University, Campus Planning. <https://fm.emory.edu/PLAN/refounding2.html>. Accessed 21 December 2026.
   * `quadrangle`: Hornbostel, 1915, hills that reminded him of Tuscany, marble scraps set as formwork for concrete
2. <a id="s002"></a>**S002** Emory University Quadrangle. Society of Architectural Historians, SAH Archipedia. <https://sah-archipedia.org/buildings/GA-01-089-0052>. Accessed 21 December 2026.
   * `quadrangle`: layout, stone and building dates around the lawn
   * `carlos-museum`: Michael Graves, gray and peach marble, temple plans on the floors and the link with Hornbostel
   * `carlos-hall`: Hornbostel, pink and gray marble, terra-cotta arches, hexagonal window frames, scales and tablets, Graves interior
   * `convocation-hall`: Hornbostel
   * `bowden-hall`: Ivey and Crook
   * `white-hall`: architects
   * `callaway-center`: chemistry building of 1917 with floors added in 1927
   * `administration-building`: Ivey and Crook, 1954 to 1955, the closing of the southwest end
3. <a id="s003"></a>**S003** Georgia marble continues to be a mainstay on college campus. Stone World. <https://www.stoneworld.com/articles/85075-georgia-marble-continues-to-be-a-mainstay-on-college-campus>. Accessed 21 December 2026.
   * `quadrangle`: pink marble from Tate, Georgia
   * `school-of-medicine`: completed in July 2007, Anatomy and Physiology of 1917, calico pattern and its cost, new white, gray and pink marble
4. <a id="s004"></a>**S004** Atlanta Campus Tour: The Quadrangle. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/the-quadrangle-quad>. Accessed 21 December 2026.
   * `quadrangle`: student life on the lawn, 14,000 chairs in May, Into the Wild at the 2006 Commencement
   * `convocation-hall`: cross and crown of thorns under the eaves, chairs in front for Commencement
   * `bowden-hall`: dates, namesake, court case, departments
   * `white-hall`: lecture halls, median class of 25, discussion groups
   * `administration-building`: offices in the building
5. <a id="s005"></a>**S005** Place names: Michael C. Carlos Museum. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20211207133136/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/carlos-museum.html>. Accessed 21 December 2026.
   * `quadrangle`: museum building of 1993, the last side of the rectangle
   * `carlos-museum`: building of 1993, named for its principal patron
6. <a id="s006"></a>**S006** Emory University District (NRIS 75002071). U.S. National Park Service, National Register of Historic Places. <https://npgallery.nps.gov/AssetDetail/NRIS/75002071>. Accessed 22 December 2026.
   * `quadrangle`: National Register listing, 1975
7. <a id="s007"></a>**S007** Framing Our Future (December 2026). Emory News Center. <https://news.emory.edu/features/2026/12/framing-our-future-main>. Accessed 21 December 2026.
   * `quadrangle`: tape and signs taken off the lawn, fire pits around the Quad (December 2026)
8. <a id="s008"></a>**S008** Enhanced Facility Access Safety Requirements. Emory Police Department. <https://police.emory.edu/badge-access.html>. Accessed 21 December 2026.
   * `quadrangle`: EmoryCard needed at building doors, museum exempt during opening hours
   * `candler-library`: EmoryCard needed at the doors; outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `carlos-museum`: no EmoryCard needed during opening hours
   * `carlos-hall`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `convocation-hall`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `bowden-hall`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `white-hall`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `callaway-center`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `candler-school-of-theology`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `oxford-road-building`: bookstore open without an EmoryCard in business hours
   * `math-and-science-center`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `atwood-chemistry-center`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `pais`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `goizueta-business-school`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `rich-memorial-building`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `gambrell-hall`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `cox-hall`: market open without an EmoryCard in business hours
   * `school-of-medicine`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `rollins-school-of-public-health`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `school-of-nursing`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `health-sciences-research-buildings`: outside doors of academic and office buildings open only with an EmoryCard (since January 21, 2026)
   * `visit: safety`: EmoryCards at outside doors since January 21, 2026
9. <a id="s009"></a>**S009** 100 years of Candler Library in photos (December 2026). Emory News Center. <https://news.emory.edu/features/2026/12/100-years-candler-library-in-photos>. Accessed 21 December 2026.
   * `candler-library`: gift and groundbreaking of 1925, architects, 1926 opening, 1955 division of the reading room, 2003 renovation, frieze found in 1998
10. <a id="s010"></a>**S010** Atlanta Campus Tour: Candler Library. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/candler-library>. Accessed 21 December 2026.
   * `candler-library`: departments, quietest study room, bridge to Woodruff Library; Matheson Reading Room, classrooms, departments
11. <a id="s011"></a>**S011** Film locations: Candler Library. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_candlerlib.html>. Accessed 21 December 2026.
   * `candler-library`: restored stair, lobby and reading room
12. <a id="s012"></a>**S012** Place names: Asa Griggs Candler Library. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202002229/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/candler-asa-library.html>. Accessed 21 December 2026.
   * `candler-library`: Asa Candler as founder of The Coca-Cola Company and donor
13. <a id="s013"></a>**S013** 2026 Access Control Measures. EmoryCard Office. <https://www.onecard.emory.edu/emorycard/welcometoyouremorycard/access-faq.html>. Accessed 21 December 2026.
   * `candler-library`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `carlos-museum`: no card needed during opening hours
   * `carlos-hall`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `convocation-hall`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `bowden-hall`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `white-hall`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `callaway-center`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `candler-school-of-theology`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `oxford-road-building`: bookstore open without a card in business hours
   * `math-and-science-center`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `atwood-chemistry-center`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `pais`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `goizueta-business-school`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `rich-memorial-building`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `gambrell-hall`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `cox-hall`: Cox Hall Market open without a card in business hours
   * `school-of-medicine`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `rollins-school-of-public-health`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `school-of-nursing`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `health-sciences-research-buildings`: EmoryCard for all outside doors; bookstore, Cox Hall Market and Carlos Museum exempt in business hours
   * `visit: food`: Cox Hall Market open without an EmoryCard in business hours
   * `visit: safety`: bookstore, Cox Hall Market and Carlos Museum open without a card, request not to hold doors
14. <a id="s014"></a>**S014** Atlanta Campus Tour: Robert W. Woodruff Library. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/robert-w-woodruff-library>. Accessed 21 December 2026.
   * `woodruff-library`: 1969 opening, ten stories, what is on each floor, three million volumes, the statue and the 1979 gift
   * `rose-library`: floors nine and ten, views over campus and city
15. <a id="s015"></a>**S015** Film locations: Robert W. Woodruff Library. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_woodrufflib.html>. Accessed 21 December 2026.
   * `woodruff-library`: tower of 1969, four-story front of the 1990s
16. <a id="s016"></a>**S016** Place names: Robert W. Woodruff Library. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202044344/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/woodruff-robert-library.html>. Accessed 21 December 2026.
   * `woodruff-library`: tower and front building, namesake
17. <a id="s017"></a>**S017** See these public art pieces with a walk around campus (August 2024). Emory News Center. <https://news.emory.edu/stories/2024/08/see-these-public-art-pieces-walk-around-campus>. Accessed 21 December 2026.
   * `woodruff-library`: statue by William J. Thompson, earlier at the High Museum, moved in 2000
   * `white-hall`: Tower One beside the building
   * `callaway-center`: Resting Figure by Amy Pleasant
   * `baker-woodland`: Source Route by George Trakas
   * `rich-memorial-building`: Emory Bench by Horace Farlowe
   * `schwartz-center`: Construction #200 by José de Rivera
   * `dooley-statue`: title, sculptor, materials, Homecoming 2008
   * `tower-one`: donor, choice from the series of 2002, site chosen with the artist, 2004, third LeWitt in Atlanta
   * `whisper-chair`: Emory Chairs Project of 2003 with 37 works, Whisper Chair at Tull Plaza, Gallucci, the other chairs
   * `woodruff-pe-center`: An American Dream by Wayne Southwick
   * `alabama-hall`: Stone Grove by Richard Nonas, granite, class of 2000, beside Cox Hall
   * `art: dooley-goes-on-forever`: artist, year, material, place and what to look for
   * `art: an-american-dream`: artist, year, material, place and what to look for
   * `art: tower-one`: artist, year, material, place and what to look for
   * `art: directors-chair`: artist, year, material, place and what to look for
   * `art: rittenberry-installation`: artist, year, material, place and what to look for
   * `art: construction-200`: artist, year, material, place and what to look for
   * `art: robert-w-woodruff-statue`: artist, year, material, place and what to look for
   * `art: emory-bench`: artist, year, material, place and what to look for
   * `art: whisper-chair`: artist, year, material, place and what to look for
   * `art: stone-grove`: artist, year, material, place and what to look for
   * `art: source-route`: artist, year, material, place and what to look for
   * `map names`: Resting Figure near the northeast corner of Callaway Center
18. <a id="s018"></a>**S018** Historical Timeline. Woodruff Health Sciences Center. <https://whsc.emory.edu/about/history/timeline.html>. Accessed 21 December 2026.
   * `woodruff-library`: the 1979 gift of $105 million by Robert and George Woodruff
   * `clifton-road-halls`: Harris Hall as residence for nurses
   * `school-of-medicine`: origins in 1854, part of Emory since 1915
   * `emory-university-hospital`: tower of 2017 with a pedestrian bridge, four Ebola patients in 2014
   * `winship-cancer-institute`: gift of $50,000 in 1937, new building of 2003, comprehensive cancer center in 2017
   * `rollins-school-of-public-health`: school founded in 1990, building of 2010
   * `school-of-nursing`: school of the university since 1944
   * `health-sciences-research-buildings`: first building of 2013 and its bridge
   * `former-egleston-hospital`: move of the children’s hospital to campus in 1959
19. <a id="s019"></a>**S019** Visitor Information for Woodruff Library. Emory Libraries. <https://libraries.emory.edu/woodruff/about/visitor-information>. Accessed 21 December 2026.
   * `woodruff-library`: sign-in with photo ID, visitor hours, exam periods; visitors sign in with photo ID
   * `visit: museums`: visitor hours, photo ID, reading and exam periods
20. <a id="s020"></a>**S020** Atlanta campus libraries all transition to EmoryCard access in January (December 17, 2026). Emory News Center. <https://news.emory.edu/stories/2026/12/atlanta-campus-libraries-emorycard-access>. Accessed 21 December 2026.
   * `woodruff-library`: EmoryCard needed from January 11, 2027; EmoryCard at the outside doors from January 11, 2027
   * `visit: museums`: EmoryCard at the outside doors from January 11, 2027
21. <a id="s021"></a>**S021** Atlanta Campus Access Map. Emory University, Campus Maps. <https://map.emory.edu/mappdf/gis_map/Atlanta%20Campus%20Access%20Map.pdf>. Accessed 21 December 2026.
   * `woodruff-library`: position of the accessible entrances
   * `carlos-museum`: position of the accessible entrances
   * `carlos-hall`: position of the accessible entrances
   * `convocation-hall`: position of the accessible entrances
   * `candler-school-of-theology`: position of the accessible entrances
   * `math-and-science-center`: position of the accessible entrances
   * `atwood-chemistry-center`: position of the accessible entrances
   * `pais`: position of the accessible entrances
   * `goizueta-business-school`: position of the accessible entrances
   * `rich-memorial-building`: position of the accessible entrances
   * `gambrell-hall`: position of the accessible entrances
   * `cox-hall`: position of the accessible entrances
   * `emory-student-center`: position of the accessible entrances
   * `dobbs-hall`: position of the accessible entrances
   * `clifton-road-halls`: position of the accessible entrances
   * `school-of-medicine`: position of the accessible entrances
   * `emory-university-hospital`: position of the accessible entrances
   * `rollins-school-of-public-health`: position of the accessible entrances
   * `school-of-nursing`: position of the accessible entrances
   * `health-sciences-research-buildings`: position of the accessible entrances
   * `visit: accessibility`: barrier-free entrances and routes
22. <a id="s022"></a>**S022** Stuart A. Rose Manuscript, Archives, and Rare Book Library. Emory Libraries. <https://libraries.emory.edu/rose>. Accessed 21 December 2026.
   * `rose-library`: manuscripts, archives and rare books, appointments, researchers from outside Emory
   * `visit: museums`: reading room by appointment
23. <a id="s023"></a>**S023** Highlights of the Rose. Emory Libraries. <https://libraries.emory.edu/rose/about/about-us/highlights-rose>. Accessed 21 December 2026.
   * `rose-library`: rare volume count, thirteenth century, Heaney, Walker, Rushdie, Danowski, Wheatley, civil rights records
24. <a id="s024"></a>**S024** Choose your own adventure at the Rose Library’s Oct. 21 open house (October 2026). Emory News Center. <https://news.emory.edu/stories/2026/10/choose-your-own-adventure-rose-librarys-oct-21-open-house>. Accessed 21 December 2026.
   * `rose-library`: public open house
25. <a id="s025"></a>**S025** Rose Library: Visitor Information. Emory Libraries. <https://libraries.emory.edu/rose/using-rose-library/visitor-information>. Accessed 22 December 2026.
   * `rose-library`: location and access
   * `woodruff-circle`: shuttles accessible to persons with mobility impairments
   * `fishburne-parking-deck`: closest visitor parking to Woodruff Library; ride from the deck for guests with limited mobility
   * `visit: shuttles`: shuttles accessible to persons with mobility impairments
   * `visit: staying`: 15 minutes on foot from the library, shuttle stop, hotels along the CCTMA route in Decatur
   * `visit: accessibility`: ride from the Fishburne Deck to the library building
26. <a id="s026"></a>**S026** About the Carlos Museum. Michael C. Carlos Museum. <https://carlos.emory.edu/about-carlos-museum>. Accessed 21 December 2026.
   * `carlos-museum`: history since 1876, collections
27. <a id="s027"></a>**S027** Beneath the Wrappings. Michael C. Carlos Museum. <https://carlos.emory.edu/beneath-wrappings>. Accessed 21 December 2026.
   * `carlos-museum`: the Old Kingdom mummy, more than 4,000 years old
28. <a id="s028"></a>**S028** Carlos Museum to offer free admission and membership beginning in January (December 16, 2026). Emory News Center. <https://news.emory.edu/stories/2026/12/carlos-museum-offer-free-admission-and-membership-beginning-january>. Accessed 22 December 2026.
   * `carlos-museum`: free admission and new days from January 6, 2027; 30,000 objects
   * `visit: museums`: free admission and new opening days from January 6, 2027
29. <a id="s029"></a>**S029** Hours and Admission. Michael C. Carlos Museum. <https://carlos.emory.edu/visit>. Accessed 22 December 2026.
   * `carlos-museum`: address, bags to be checked; open to the public
   * `visit: museums`: bags, desk on Level One, family packs
   * `visit: accessibility`: sensory inclusive museum
30. <a id="s030"></a>**S030** FAQ for Visitors. Michael C. Carlos Museum. <https://carlos.emory.edu/faq-visitors>. Accessed 21 December 2026.
   * `carlos-museum`: photography rules
   * `depot`: the Depot recommended to museum visitors for coffee
   * `visit: photography`: photography rules of the museum
31. <a id="s031"></a>**S031** Directions and Parking. Michael C. Carlos Museum. <https://carlos.emory.edu/parking>. Accessed 22 December 2026.
   * `carlos-museum`: rear entrance as drop-off and accessible entrance
   * `oxford-road-building`: elevator from the Oxford Road deck to the plaza level
   * `oxford-road-parking-deck`: accessible spaces and elevator
   * `visit: parking`: route for coaches, drop-off zone on Fishburne Drive, bus parking
   * `visit: accessibility`: rear entrance on the Plaza Level, drop-off, elevator from the Oxford Road deck, markers
32. <a id="s032"></a>**S032** Place names: Michael C. Carlos Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202003339/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/carlos-hall.html>. Accessed 21 December 2026.
   * `carlos-hall`: dates 1916 and 1985, law school until 1972, namesake, art history
   * `gambrell-hall`: law school on the Quad until 1972
33. <a id="s033"></a>**S033** Film locations: Carlos Hall. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_carloshall.html>. Accessed 21 December 2026.
   * `carlos-hall`: law school, art history, link to the museum
34. <a id="s034"></a>**S034** Convocation Hall opens on Emory’s main quadrangle (January 2019). Emory News Center. <https://news.emory.edu/stories/2019/01/convocation-hall-opens-emorys-main-quadrangle>. Accessed 21 December 2026.
   * `carlos-hall`: the twin building across the lawn
   * `convocation-hall`: restoration completed in 2019, mezzanines removed, marble walls, former library, post office and museum
35. <a id="s035"></a>**S035** Atlanta Campus Tour: Convocation Hall. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/convocation-hall>. Accessed 21 December 2026.
   * `convocation-hall`: first building to open on the Quad, 1916, past uses, office of the president
36. <a id="s036"></a>**S036** Declaration of Independence, other founding documents to be exhibited at Emory (December 17, 2026). Emory News Center. <https://news.emory.edu/stories/2026/12/declaration-independence-other-founding-documents-be-exhibited-emory>. Accessed 22 December 2026.
   * `convocation-hall`: exhibition from February 3 to May 15, 2027; free public exhibition with tickets, February 3 to May 15, 2027
   * `visit: museums`: exhibition, dates, 26 surviving copies, free tickets from mid-January
37. <a id="s037"></a>**S037** Place names: Henry L. Bowden Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202000906/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/bowden-hall.html>. Accessed 21 December 2026.
   * `bowden-hall`: 1951, renamed 1991, board chair 1957 to 1979
38. <a id="s038"></a>**S038** Place names: Goodrich C. White Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202041121/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/white-hall.html>. Accessed 21 December 2026.
   * `white-hall`: 1977, career of Goodrich C. White
39. <a id="s039"></a>**S039** Film locations: White Hall. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_whitehall.html>. Accessed 21 December 2026.
   * `white-hall`: concrete, lecture halls, split-level lobby
40. <a id="s040"></a>**S040** Place names: Callaway Memorial Center. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202001841/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/callaway-center.html>. Accessed 21 December 2026.
   * `callaway-center`: 1919, renovated and joined in 1993, namesakes
41. <a id="s041"></a>**S041** Atlanta Campus Tour: Callaway Center. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/callaway-center>. Accessed 21 December 2026.
   * `callaway-center`: opened 1919 as Physics, departments, Writing Center
42. <a id="s042"></a>**S042** Film locations: Callaway Memorial Center. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_callaway.html>. Accessed 21 December 2026.
   * `callaway-center`: southern and northern sections
43. <a id="s043"></a>**S043** Place names: Dowman Drive. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202003950/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/dowman-drive.html>. Accessed 21 December 2026.
   * `administration-building`: Charles E. Dowman, 1898 to 1902
44. <a id="s044"></a>**S044** Visit Emory. Emory University. <https://www.emory.edu/visit>. Accessed 22 December 2026.
   * `administration-building`: postal address of the university
   * `visit: tours`: links to the visits of the graduate and professional schools
   * `visit: staying`: the hotel named among the visitor resources
45. <a id="s045"></a>**S045** Atlanta Campus Tour: Cannon Chapel. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/cannon-chapel>. Accessed 21 December 2026.
   * `cannon-chapel`: groups that share the space, no permanent symbols, movable seats, mandala garden
46. <a id="s046"></a>**S046** Place names: William R. Cannon Chapel. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202003305/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/cannon-chapel.html>. Accessed 21 December 2026.
   * `cannon-chapel`: William R. Cannon, groundbreaking of August 1979 with President Carter
47. <a id="s047"></a>**S047** Film locations: Cannon Chapel. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_cannonchapel.html>. Accessed 21 December 2026.
   * `cannon-chapel`: Paul Rudolph, son of an early graduate; opened 1981
48. <a id="s048"></a>**S048** 1975.03 Cannon Chapel. Paul Rudolph Institute for Modern Architecture. <https://www.paulrudolph.institute/197503-cannon-chapel>. Accessed 21 December 2026.
   * `cannon-chapel`: consecration in September 1981, tile roofs and concrete, the film Spaces
49. <a id="s049"></a>**S049** Place names: Rudolph Courtyard. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202031742/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/rudolph-courtyard.html>. Accessed 21 December 2026.
   * `cannon-chapel`: brick paving given by Rudolph; his father, class of 1915
50. <a id="s050"></a>**S050** Sacred Spaces on Campus. Emory Office of Spiritual and Religious Life. <https://religiouslife.emory.edu/sacred-spaces/index.html>. Accessed 22 December 2026.
   * `cannon-chapel`: rooms of the chapel, telephone number
51. <a id="s051"></a>**S051** Worship and Spiritual Formation. Candler School of Theology. <https://candler.emory.edu/student-life/worship-spiritual-formation/>. Accessed 22 December 2026.
   * `cannon-chapel`: services of the theology school in term
52. <a id="s052"></a>**S052** Candler History. Candler School of Theology. <https://candler.emory.edu/about-candler/candler-history/>. Accessed 21 December 2026.
   * `candler-school-of-theology`: school opened in 1914, moves of 2008 and 2014
   * `pitts-theology-library`: move of 2014
53. <a id="s053"></a>**S053** Film locations: Candler School of Theology. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_candlertheo.html>. Accessed 21 December 2026.
   * `candler-school-of-theology`: 2008 building, marble, stucco, tile roof, Center for Ethics, atrium, LEED Silver
54. <a id="s054"></a>**S054** Place names: Rita Anne Rollins Building. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202031520/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/rollins-rita-anne-building.html>. Accessed 21 December 2026.
   * `candler-school-of-theology`: named in 2013 for Rita Anne Rollins, who died at 17
55. <a id="s055"></a>**S055** Place names: Pitts Theology Library. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202022111/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/pitts-theology-library.html>. Accessed 21 December 2026.
   * `candler-school-of-theology`: library in the old building from 1916 to 2014
   * `pitts-theology-library`: namesakes; old building until 2014
56. <a id="s056"></a>**S056** About Pitts. Pitts Theology Library. <https://pitts.emory.edu/about/about-pitts/>. Accessed 21 December 2026.
   * `pitts-theology-library`: beginnings, Hartford purchase, Reformation collection, Bibles, Wesley manuscripts, exhibitions; collections and gallery
   * `visit: museums`: exhibition gallery
57. <a id="s057"></a>**S057** Library Hours. Pitts Theology Library. <https://pitts.emory.edu/visit/library-hours/>. Accessed 21 December 2026.
   * `pitts-theology-library`: visitors without an EmoryCard; card access; visitors call ahead
   * `visit: museums`: call ahead because of card access
58. <a id="s058"></a>**S058** Atlanta Campus Tour: Oxford Road Building. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/oxford-road-building-admission-office>. Accessed 21 December 2026.
   * `oxford-road-building`: admission office, bookstore on three floors, coffee shop, patio
   * `oxford-road-parking-deck`: patio beside the building
59. <a id="s059"></a>**S059** Frequently Asked Questions. Emory Undergraduate Admission. <https://apply.emory.edu/apply/faqs>. Accessed 21 December 2026.
   * `oxford-road-building`: admission office on the third floor, meeting point for tours, parking; tours start on the third floor
   * `oxford-road-parking-deck`: parking for tours, no validation
   * `visit: tours`: start on the third floor, 60 to 75 minutes, self-guided tour, printed maps, no residence hall rooms
   * `visit: getting-here`: location, driving times from the city and the airport, no train station on campus
   * `visit: parking`: charge on weekdays, no validation
   * `visit: shuttles`: free shuttle to Oxford College, visitors if space allows
   * `visit: accessibility`: tour terrain, accommodation box, 10 days, 7 business days, staff cannot assist with wheelchairs, service animals
   * `visit: weather`: some hills on campus
   * `visit: languages`: interpreter requests at least 10 days ahead
60. <a id="s060"></a>**S060** Place names: Anne Register Jones Courtyard. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202012858/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/jones-anne-courtyard.html>. Accessed 21 December 2026.
   * `oxford-road-building`: Anne Register Jones Courtyard, 2010
61. <a id="s061"></a>**S061** Place names: Boisfeuillet Jones Center. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202013017/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/jones-boisfeuillet-center.html>. Accessed 21 December 2026.
   * `oxford-road-building`: Boisfeuillet Jones Center, 1985
62. <a id="s062"></a>**S062** Atlanta Campus Tour: B. Jones Center. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/-b-jones-center>. Accessed 21 December 2026.
   * `oxford-road-building`: registrar, financial aid, careers
63. <a id="s063"></a>**S063** Pathways Center opens the door to a new chapter (April 2026). Emory News Center. <https://news.emory.edu/stories/2026/04/pathways-center-opens-door-new-chapter>. Accessed 21 December 2026.
   * `oxford-road-building`: Pathways Center in the B. Jones Center since January 2026
64. <a id="s064"></a>**S064** Place names: Berta Radford Laney gardens. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202013912/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/laney-gardens.html>. Accessed 21 December 2026.
   * `oxford-road-building`: Berta Radford Laney Garden for Peace
65. <a id="s065"></a>**S065** Visitor Parking. Emory Transportation and Parking Services. <https://transportation.emory.edu/visitor-parking>. Accessed 22 December 2026.
   * `oxford-road-building`: visitor deck and its address
   * `oxford-road-parking-deck`: address, visitor decks, weekday charges
   * `fishburne-parking-deck`: visitor deck, entrance, nearest destinations
   * `peavine-parking-lot`: visitor parking, address, nearest destinations
   * `visit: getting-here`: address of the Oxford Road deck
   * `visit: parking`: visitor decks, addresses, what is nearby, charges on weekdays, former name Lowergate South
   * `map names`: deck names, former name of the Gambrell Deck
66. <a id="s066"></a>**S066** Landmarks: Haygood-Hopkins Gate. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220201134725/https://emoryhistory.emory.edu/facts-figures/places/landmarks/gate.html>. Accessed 21 December 2026.
   * `haygood-hopkins-gate`: dedication date, inscriptions, truck accidents of 1947 and 1971, closed to traffic, wall of 2009
   * `map names`: the gate and its wall
67. <a id="s067"></a>**S067** Place names: Haygood-Hopkins Gate. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202011257/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/haygood-hopkins-gate.html>. Accessed 21 December 2026.
   * `haygood-hopkins-gate`: gift of Linton B. Robeson; Haygood and Hopkins as presidents of Emory College; Hopkins and Georgia Tech
68. <a id="s068"></a>**S068** Atlanta Campus Tour: Haygood-Hopkins Gate. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/haygood-hopkins-gate>. Accessed 21 December 2026.
   * `haygood-hopkins-gate`: main entrance, 1937, Gate Crossing
69. <a id="s069"></a>**S069** 8 things to know for Emory’s new academic year (August 2026). Emory News Center. <https://news.emory.edu/stories/2026/08/8-things-know-emorys-new-academic-year>. Accessed 21 December 2026.
   * `haygood-hopkins-gate`: Gate Crossing in August
70. <a id="s070"></a>**S070** The Stores: how Emory Village came about. Emory Village Alliance. <https://www.emoryvillage.org/thestoreshistory>. Accessed 21 December 2026.
   * `emory-village`: The Stores, streetcar, second row of 1937
71. <a id="s071"></a>**S071** Hidden Emory Part Two (2023). Emory News Center. <https://news.emory.edu/features/2023/02/hidden-emory-part-two>. Accessed 21 December 2026.
   * `emory-village`: trolley rails, Charles Calhoun, size and color of the sculpture
   * `pais`: Lindo Ancient DNA Laboratory
   * `map names`: trolley-rail sculpture in Emory Village
72. <a id="s072"></a>**S072** Projects. Emory Village Alliance. <https://www.emoryvillage.org/projects>. Accessed 21 December 2026.
   * `emory-village`: street rebuilding, plaza and fountain
73. <a id="s073"></a>**S073** Businesses. Emory Village Alliance. <https://www.emoryvillage.org/businesses-U5juj>. Accessed 21 December 2026.
   * `emory-village`: kinds of businesses
   * `visit: food`: restaurants, shops and pharmacy in Emory Village
   * `map names`: businesses in Emory Village today
74. <a id="s074"></a>**S074** Emory Village Alliance (home page). Emory Village Alliance. <https://www.emoryvillage.org/>. Accessed 21 December 2026.
   * `emory-village`: Emory Village Alliance
75. <a id="s075"></a>**S075** Who We Are. Glenn Memorial United Methodist Church. <https://www.glennumc.org/who-we-are>. Accessed 21 December 2026.
   * `glenn-memorial`: congregation of 1920, first service on October 4, 1931
76. <a id="s076"></a>**S076** Film locations: Glenn Memorial Church. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_glennmemorial.html>. Accessed 21 December 2026.
   * `glenn-memorial`: Philip Shutze, Wren tradition, ceiling of 40 feet, 1,200 seats, church and auditorium
77. <a id="s077"></a>**S077** Place names: Glenn Memorial. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202004339/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/glenn-memorial.html>. Accessed 21 December 2026.
   * `glenn-memorial`: Wilbur Fisk Glenn, donors
78. <a id="s078"></a>**S078** Heritage plaques to mark historic buildings across Emory campus (February 2007). Emory News Center (Emory Report archive). <https://news.emory.edu/emory-report-archive/erarchive/2007/February/February%2026/HeritagePlaques.htm>. Accessed 21 December 2026.
   * `glenn-memorial`: amphitheater and the televised commencement of 1949 with Alben Barkley
79. <a id="s079"></a>**S079** Worship Services. Glenn Memorial United Methodist Church. <https://www.glennumc.org/worship>. Accessed 22 December 2026.
   * `glenn-memorial`: all are welcome at worship
80. <a id="s080"></a>**S080** Posts of January 2018 (Wesley holly; Antoinette Gardens). Emory Historian’s Blog. <https://emoryhistorian.org/2018/01/>. Accessed 21 December 2026.
   * `baker-woodland`: Antoinette Gardens, outdoor theater, commencements of the 1920s, left wild after 1926
81. <a id="s081"></a>**S081** Place names: Woolford B. Baker Woodland. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20210801161935/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/baker-woodland.html>. Accessed 21 December 2026.
   * `baker-woodland`: Woolford B. Baker
82. <a id="s082"></a>**S082** Green Space (Autumn 2011). Emory Magazine. <https://magazine.emory.edu/issues/2011/autumn/of-note/green-space/index.html>. Accessed 21 December 2026.
   * `baker-woodland`: ravine kept as woodland, Baker and the fight against building
83. <a id="s083"></a>**S083** Place names: Antoinette Candler Creek. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202002124/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/candler-creek.html>. Accessed 21 December 2026.
   * `baker-woodland`: creek named in 2004, garden returned to the wild
84. <a id="s084"></a>**S084** Emory, its environment and sustainability history: early history 1836 to 1998. Emory University Libraries, research guide. <https://guides.libraries.emory.edu/main/sustainability/earlyhistory>. Accessed 21 December 2026.
   * `baker-woodland`: history of the woodland
85. <a id="s085"></a>**S085** Place names: Mizell Bridge. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202021614/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/mizell-bridge.html>. Accessed 21 December 2026.
   * `baker-woodland`: Mizell Bridge over the ravine
   * `fishburne-parking-deck`: Mizell Bridge and Robert C. Mizell
86. <a id="s086"></a>**S086** Atlanta Campus Tour: Math and Science Center. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/math-and-science-center>. Accessed 21 December 2026.
   * `math-and-science-center`: 2002, floors, planetarium, telescope, public observation nights
87. <a id="s087"></a>**S087** Landmarks: Gravity Monument. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220201233503/https://emoryhistory.emory.edu/facts-figures/places/landmarks/gravity.html>. Accessed 21 December 2026.
   * `gravity-monument`: Babson, foundation of 1948, gift of 1962 with a grant, size and marble, storage in 1999 and return
   * `art: gravity-monument`: artist, year, material, place and what to look for
88. <a id="s088"></a>**S088** Node 9880132750: inscription of the gravity monument. OpenStreetMap contributors. <https://www.openstreetmap.org/node/9880132750>. Accessed 22 December 2026.
   * `gravity-monument`: wording of the inscription
   * `art: gravity-monument`: artist, year, material, place and what to look for
89. <a id="s089"></a>**S089** Atwood Chemistry Center. Society of Architectural Historians, SAH Archipedia. <https://sah-archipedia.org/buildings/GA-01-121-0086>. Accessed 21 December 2026.
   * `atwood-chemistry-center`: fortress, moat and bridge, the bunker, Cooper Carry atrium, sale of the drug rights in 2005
90. <a id="s090"></a>**S090** Atlanta Campus Tour: Atwood Chemistry Center. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/atwood-chemistry-center>. Accessed 21 December 2026.
   * `atwood-chemistry-center`: four-story atrium with skylight, Emtriva and the Liotta laboratory
91. <a id="s091"></a>**S091** Film locations: Atwood Chemistry Building. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_atwood.html>. Accessed 21 December 2026.
   * `atwood-chemistry-center`: 1974 and 2015 parts
92. <a id="s092"></a>**S092** Place names: Sanford S. Atwood Chemistry Center. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220201235807/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/atwood-center.html>. Accessed 21 December 2026.
   * `atwood-chemistry-center`: Sanford S. Atwood, sixteenth president, renamed 1991
93. <a id="s093"></a>**S093** Film locations: Psychology and Interdisciplinary Science. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_pais.html>. Accessed 21 December 2026.
   * `pais`: May 2009, size, fMRI suite
94. <a id="s094"></a>**S094** Atlanta Campus Tour: Psychology and Interdisciplinary Sciences Building (PAIS). Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/psychology-and-interdisciplinary-sciences-building-pais>. Accessed 21 December 2026.
   * `pais`: research equipment, Ant-Man and the Wasp
95. <a id="s095"></a>**S095** Place names: Gilbert and Thomson Halls Garden. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202004316/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/gilbert-thompson-garden.html>. Accessed 21 December 2026.
   * `pais`: iron arches of Gilbert and Thomson halls, built in 1947, razed in 2007
96. <a id="s096"></a>**S096** Atlanta Campus Tour: Goizueta Business School. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/goizueta-business-school>. Accessed 21 December 2026.
   * `goizueta-business-school`: 16 years at Coca-Cola, inscription, Patterson Green, Jenkins Student Commons, Trading Post No. 7
97. <a id="s097"></a>**S097** Place names: Goizueta Business School. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202004753/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/goizueta-business-school.html>. Accessed 21 December 2026.
   * `goizueta-business-school`: dedications of October 1997 and 2005
98. <a id="s098"></a>**S098** Film locations: Goizueta Business School and Goizueta Foundation Center. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_gbs.html>. Accessed 21 December 2026.
   * `goizueta-business-school`: two buildings, amphitheater, water features
   * `map names`: official name of the Goizueta Foundation Center
99. <a id="s099"></a>**S099** Place names: Patterson Green. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202021836/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/patterson-green.html>. Accessed 21 December 2026.
   * `goizueta-business-school`: Patterson Green
100. <a id="s100"></a>**S100** Visit. Emory Undergraduate Admission. <https://apply.emory.edu/why-emory/visit>. Accessed 22 December 2026.
   * `goizueta-business-school`: separate visits for business; information sessions and tours of the business school and the nursing school
   * `school-of-nursing`: separate visits for nursing; information sessions and tours of the business school and the nursing school
   * `visit: tours`: information sessions, student-led tours, group visits, business and nursing visits, virtual tour, chat, suggested questions
101. <a id="s101"></a>**S101** Place names: Rich Memorial Building. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202023626/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/rich-memorial.html>. Accessed 21 December 2026.
   * `rich-memorial-building`: Rich Foundation, 1947, business school until 1998, economics
102. <a id="s102"></a>**S102** Film locations: Rich Memorial Building. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_richmem.html>. Accessed 21 December 2026.
   * `rich-memorial-building`: classrooms, offices, dance studios
103. <a id="s103"></a>**S103** Atlanta Campus Tour: Schwartz Center for Performing Arts. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/donna-and-marvin-schwartz-center-for-performing-arts->. Accessed 21 December 2026.
   * `schwartz-center`: opening date, donors, concert hall, 3,605 pipes, students with professionals
104. <a id="s104"></a>**S104** About the Schwartz Center. Schwartz Center for Performing Arts. <https://schwartz.emory.edu/explore/about.html>. Accessed 21 December 2026.
   * `schwartz-center`: architect, spaces, setting beside the Hornbostel buildings
105. <a id="s105"></a>**S105** Cherry Logan Emerson Concert Hall and its organ. Schwartz Center for Performing Arts. <https://schwartz.emory.edu/explore/venues/concert-hall-organ.html>. Accessed 21 December 2026.
   * `schwartz-center`: organ by Daniel Jaeckel, height, weight, installed 2005, seats; the hall and its organ
106. <a id="s106"></a>**S106** Place names: Schwartz Center for Performing Arts. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202031906/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/schwartz-center.html>. Accessed 21 December 2026.
   * `schwartz-center`: Donna Schwartz, class of 1962
107. <a id="s107"></a>**S107** Schwartz Center for Performing Arts (home page). Schwartz Center for Performing Arts. <https://schwartz.emory.edu/>. Accessed 21 December 2026.
   * `schwartz-center`: event calendar and box office; calendar with free and ticketed performances
108. <a id="s108"></a>**S108** Accessibility. Schwartz Center for Performing Arts. <https://schwartz.emory.edu/explore/visit/accessibility.html>. Accessed 21 December 2026.
   * `schwartz-center`: drop-off, seats 24 hours ahead, telephone number
   * `visit: accessibility`: seating requests 24 hours ahead, listening devices
109. <a id="s109"></a>**S109** Place names: Gambrell Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202004248/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/gambrell-hall.html>. Accessed 21 December 2026.
   * `gambrell-hall`: E. Smythe Gambrell, 1972, lead gift
110. <a id="s110"></a>**S110** Film locations: School of Law. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_sol.html>. Accessed 21 December 2026.
   * `gambrell-hall`: two buildings, student commons, 325-seat auditorium
111. <a id="s111"></a>**S111** Place names: Hugh F. MacMillan Law Library. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202021321/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/macmillan-law-library.html>. Accessed 21 December 2026.
   * `gambrell-hall`: law library of 1995
112. <a id="s112"></a>**S112** Place names: Bacardi Plaza. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220201235855/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/bacardi-plaza.html>. Accessed 21 December 2026.
   * `gambrell-hall`: Bacardi Plaza
113. <a id="s113"></a>**S113** Place names: Cox Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202003705/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/cox-hall.html>. Accessed 21 December 2026.
   * `cox-hall`: Harvey W. Cox, 1960
114. <a id="s114"></a>**S114** Place names: Robinson Tower. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202023809/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/robinson-tower.html>. Accessed 21 December 2026.
   * `cox-hall`: clock tower of the mid-1990s, carillon of 2001
115. <a id="s115"></a>**S115** New Cox Hall Food Market, other campus dining enhancements (August 2025). Emory News Center. <https://news.emory.edu/stories/2025/08/new-cox-hall-food-market-other-campus-dining-enhancements-await-emory-community>. Accessed 21 December 2026.
   * `cox-hall`: Food Market reopened in 2025, stalls
   * `visit: food`: Cox Hall Food Market
116. <a id="s116"></a>**S116** Atlanta Campus Tour: Cox Hall. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/cox-hall>. Accessed 21 December 2026.
   * `cox-hall`: Cox Bridge, computing center with 3D printers, cash and cards
117. <a id="s117"></a>**S117** Film locations: Cox Hall. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_coxhall.html>. Accessed 21 December 2026.
   * `cox-hall`: floors and ballroom
118. <a id="s118"></a>**S118** Cox Hall. Emory Student Centers. <https://studentcenter.emory.edu/centers/cox-hall.html>. Accessed 22 December 2026.
   * `cox-hall`: food market, computing center, ballroom
119. <a id="s119"></a>**S119** Atlanta Campus Tour: Dooley Statue. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/dooley-statue>. Accessed 21 December 2026.
   * `dooley-statue`: legend of Dooley, 1899, bodyguards, Dooley’s Week, clothes on the statue
   * `art: dooley-goes-on-forever`: artist, year, material, place and what to look for
120. <a id="s120"></a>**S120** Place names: Asbury Circle. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220201235735/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/asbury-circle.html>. Accessed 21 December 2026.
   * `dooley-statue`: Francis Asbury, the street that is no longer a circle
121. <a id="s121"></a>**S121** Atlanta Campus Tour: Asbury Circle. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/asbury-circle>. Accessed 21 December 2026.
   * `dooley-statue`: Wonderful Wednesday, no Wednesday classes from 1967 to 1982
   * `mcdonough-field`: Tuesday farmers market on McDonough Plaza
122. <a id="s122"></a>**S122** Magic of Midweek: The Evolution of Wonderful Wednesday (March 2025). Emory News Center. <https://news.emory.edu/features/2025/03/magic-midweek-evolution-wonderful-wednesday>. Accessed 21 December 2026.
   * `dooley-statue`: history of Wonderful Wednesday
123. <a id="s123"></a>**S123** Case study: Emory Student Center. Duda|Paine Architects. <https://www.dudapaine.com/our-firm/knowledge/case/emory-student-center/>. Accessed 21 December 2026.
   * `emory-student-center`: half underground, pavilions, trellis, wells of 400 feet, solar hot water, LEED Platinum
   * `mcdonough-field`: geothermal wells under the field
   * `walk: environment, stop 8`: geothermal wells under McDonough Field
124. <a id="s124"></a>**S124** Atlanta Campus Tour: Emory Student Center. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/emory-student-center>. Accessed 21 December 2026.
   * `emory-student-center`: May 2019, first LEED Platinum building, Dobbs Common Table, recreation lounge
   * `alumni-memorial-university-center`: club offices, Harland Cinema, Mary Gray Munroe Theater
   * `visit: food`: peanut, tree nut and shellfish-free hall; areas for special diets
125. <a id="s125"></a>**S125** Film locations: Student Center. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_studentctr.html>. Accessed 21 December 2026.
   * `emory-student-center`: skywalk, ballroom for 1,400
126. <a id="s126"></a>**S126** Place names: Dobbs University Center. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202003816/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/dobbs-university-center.html>. Accessed 21 December 2026.
   * `emory-student-center`: Dobbs University Center of 1985, the earlier center on this site
   * `alumni-memorial-university-center`: dining hall of 1927, addition of 1950, Portman wing of 1985
127. <a id="s127"></a>**S127** Emory Student Center. Emory Student Centers. <https://studentcenter.emory.edu/centers/emory-student-center.html>. Accessed 22 December 2026.
   * `emory-student-center`: Welcome Desk on the second floor, campus maps, rooms
   * `visit: tours`: Welcome Desk with campus maps on the second floor
128. <a id="s128"></a>**S128** Film locations: Alumni Memorial University Center. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_amuc.html>. Accessed 21 December 2026.
   * `alumni-memorial-university-center`: built 1950 in memory of those lost at war, enclosed in 1985, standing on its own again
129. <a id="s129"></a>**S129** Alumni Memorial University Center. Emory Student Centers. <https://studentcenter.emory.edu/centers/alumni-memorial-university-center.html>. Accessed 22 December 2026.
   * `alumni-memorial-university-center`: offices, Community Fridge and Pantry on the first floor; entrance with a ramp
130. <a id="s130"></a>**S130** Place names: McDonough Field. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202021415/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/mcdonough-field.html>. Accessed 21 December 2026.
   * `mcdonough-field`: 1920s, named in 1985, Thomas McDonough 1942 to 1966, intramurals
131. <a id="s131"></a>**S131** Atlanta Campus Tour: McDonough Field. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/mcdonough-field>. Accessed 21 December 2026.
   * `mcdonough-field`: stage, concerts and performers
132. <a id="s132"></a>**S132** Film locations: McDonough Field. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_mcdonoughfield.html>. Accessed 21 December 2026.
   * `mcdonough-field`: stage and fields
133. <a id="s133"></a>**S133** Place names: George W. Woodruff Physical Education Center. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202043835/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/woodruff-george-physical-education-center.html>. Accessed 21 December 2026.
   * `woodruff-pe-center`: 1983, George W. Woodruff
134. <a id="s134"></a>**S134** Film locations: Woodruff Physical Education Center. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_woodpec.html>. Accessed 21 December 2026.
   * `woodruff-pe-center`: 1983, facilities
135. <a id="s135"></a>**S135** Atlanta Campus Tour: Woodruff P. E. Center. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/woodruff-p-e-center>. Accessed 21 December 2026.
   * `woodruff-pe-center`: four stories, six basketball courts, climbing wall, Division III, Songfest
136. <a id="s136"></a>**S136** Songfest celebrates 40th anniversary as beloved Emory tradition (September 2024). Emory News Center. <https://news.emory.edu/stories/2024/09/songfest-celebrates-40th-anniversary-beloved-emory-tradition>. Accessed 21 December 2026.
   * `woodruff-pe-center`: Songfest since 1984
137. <a id="s137"></a>**S137** Campus master plan: history (to the present). Emory University, Campus Planning. <https://fm.emory.edu/PLAN/present.html>. Accessed 21 December 2026.
   * `woodruff-pe-center`: John Portman as architect
138. <a id="s138"></a>**S138** Woodruff PE Center. Emory Recreation and Wellness. <https://recwell.emory.edu/facilities/wpec.html>. Accessed 22 December 2026.
   * `woodruff-pe-center`: ID at the entrance; pool, courts, track, climbing wall
139. <a id="s139"></a>**S139** Guests. Emory Recreation and Wellness. <https://recwell.emory.edu/member_services/guest.html>. Accessed 22 December 2026.
   * `woodruff-pe-center`: only students and members may bring guests
140. <a id="s140"></a>**S140** Place names: Dobbs Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202003747/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/dobbs-hall.html>. Accessed 21 December 2026.
   * `dobbs-hall`: first residence hall, 1916, Samuel Candler Dobbs
141. <a id="s141"></a>**S141** Residence halls for summer groups. Emory Conferences. <https://conferences.emory.edu/housing/halls.html>. Accessed 21 December 2026.
   * `dobbs-hall`: parlor with vaulted ceiling, restored windows, patio
142. <a id="s142"></a>**S142** Residence halls. Emory Residence Life and Housing Operations. <https://housing.emory.edu/housing-options/residence-halls/index.html>. Accessed 21 December 2026.
   * `dobbs-hall`: first-year residence hall
   * `alabama-hall`: first-year residence hall
   * `clifton-road-halls`: who lives in each hall today
   * `wagner-quadrangle`: current names and who lives where
143. <a id="s143"></a>**S143** Place names: Alabama Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220131154852/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/alabama-hall.html>. Accessed 21 December 2026.
   * `alabama-hall`: namesake and money raised, 1919
144. <a id="s144"></a>**S144** Place names: Harris Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202005223/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/harris-hall.html>. Accessed 21 December 2026.
   * `clifton-road-halls`: 1929, Florence Candler Harris, nine nieces and nephews
145. <a id="s145"></a>**S145** Our History. Nell Hodgson Woodruff School of Nursing. <https://www.nursing.emory.edu/about/our-history>. Accessed 21 December 2026.
   * `clifton-road-halls`: home for nursing students
   * `school-of-nursing`: 1905, mansion downtown, Bellamy and Saxon, Nell Hodgson Woodruff
146. <a id="s146"></a>**S146** Place names: Hopkins Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202012632/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/hopkins-hall.html>. Accessed 21 December 2026.
   * `clifton-road-halls`: 1958, Isaac Stiles Hopkins, Georgia Tech
147. <a id="s147"></a>**S147** Place names: Smith Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202031939/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/smith-hall.html>. Accessed 21 December 2026.
   * `clifton-road-halls`: Smith Hall, 1958
148. <a id="s148"></a>**S148** Place names: Thomas Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202032925/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/thomas-hall.html>. Accessed 21 December 2026.
   * `clifton-road-halls`: Thomas Hall, 1958
149. <a id="s149"></a>**S149** Place names: Turman Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202033943/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/turman-hall.html>. Accessed 21 December 2026.
   * `wagner-quadrangle`: Turman Hall, 2007
150. <a id="s150"></a>**S150** Place names: Few Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202004133/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/few-hall.html>. Accessed 21 December 2026.
   * `wagner-quadrangle`: Few Hall, 2008
151. <a id="s151"></a>**S151** Place names: Evans Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202004109/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/evans-hall.html>. Accessed 21 December 2026.
   * `wagner-quadrangle`: Evans Hall, 2008, first woman trustee
152. <a id="s152"></a>**S152** Place names: Hamilton Holmes Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202011853/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/holmes-hall.html>. Accessed 21 December 2026.
   * `wagner-quadrangle`: Hamilton Holmes Hall, 2012, first African American graduate of the medical school
153. <a id="s153"></a>**S153** Place names: Raoul Hall. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202022254/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/raoul-hall.html>. Accessed 21 December 2026.
   * `wagner-quadrangle`: Raoul Hall, 2014, first woman enrolled for a degree
154. <a id="s154"></a>**S154** Place names: James W. Wagner Quadrangle. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202040902/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/wagner-quadrangle.html>. Accessed 21 December 2026.
   * `wagner-quadrangle`: quadrangle named in 2016
155. <a id="s155"></a>**S155** Atlanta Campus Tour: First-Year Quad and Residence Halls. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/first-year-quad-and-residence-halls>. Accessed 21 December 2026.
   * `wagner-quadrangle`: two years on campus required
156. <a id="s156"></a>**S156** Emory to rename campus spaces and professorships honoring Robert Yerkes and L.Q.C. Lamar (April 2022). Emory News Center. <https://news.emory.edu/stories/2022/04/emory-rename-campus-spaces-and-professorships-honoring-robert-yerkes-and-lqc-lamar>. Accessed 21 December 2026.
   * `wagner-quadrangle`: new name Eagle Hall in place of Longstreet-Means Hall
   * `map names`: Longstreet-Means Hall renamed Eagle Hall in June 2021; Yerkes center renamed
157. <a id="s157"></a>**S157** Film locations: Eagle Row. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_frat.html>. Accessed 21 December 2026.
   * `eagle-row`: numbers and sizes of the houses
   * `map names`: Sorority Village and the fraternity houses
158. <a id="s158"></a>**S158** Behind the Beak: The Story of Swoop (June 2026). Emory News Center. <https://news.emory.edu/features/2026/06/behind-beak-story-swoop>. Accessed 21 December 2026.
   * `eagle-row`: Swoop, 1984, first costume, new costume of 2025
159. <a id="s159"></a>**S159** Landmarks: The Depot. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220201233428/https://emoryhistory.emory.edu/facts-figures/places/landmarks/depot.html>. Accessed 21 December 2026.
   * `depot`: 1916, name until 1947, Silver Comet, Tom the cat, passenger service until 1969, later uses
160. <a id="s160"></a>**S160** Film locations: The Depot. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_depot.html>. Accessed 21 December 2026.
   * `depot`: station of 1916, coffee shop today, tracks beside it
161. <a id="s161"></a>**S161** Emory map legend (June 2026). Emory University, Campus Maps. <https://map.emory.edu/mappdf/gis_map/EmoryMap_Legend.pdf>. Accessed 21 December 2026.
   * `depot`: the CSX railroad on the current campus map
   * `visit: shuttles`: most shuttles stop at Woodruff Circle
   * `map names`: current official building names and numbers (June 2026)
162. <a id="s162"></a>**S162** Film locations: School of Medicine. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_som.html>. Accessed 21 December 2026.
   * `school-of-medicine`: simulation and teaching labs, 2007
163. <a id="s163"></a>**S163** Place names: James B. Williams Medical Education Building. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202042254/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/williams-james-medical-education-building.html>. Accessed 21 December 2026.
   * `school-of-medicine`: namesake
164. <a id="s164"></a>**S164** Place names: Lawley Fountain. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202015213/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/lawley-fountain.html>. Accessed 21 December 2026.
   * `school-of-medicine`: Lawley Fountain, 2008
165. <a id="s165"></a>**S165** Place names: Robert W. Woodruff Health Sciences Center Administration Building. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202044152/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/woodruff-robert-whscab.html>. Accessed 21 December 2026.
   * `school-of-medicine`: administration building of 1976
166. <a id="s166"></a>**S166** About Emory University Hospital. Emory Healthcare. <https://www.emoryhealthcare.org/locations/hospitals/emory-university-hospital/about>. Accessed 21 December 2026.
   * `emory-university-hospital`: 1904, 50 beds, November 1922, 275 beds, gift of $1.25 million, name of the 1930s
167. <a id="s167"></a>**S167** Atlanta Campus Tour: Emory University Hospital. Emory Undergraduate Admission (campus tour platform). <https://visitour.io/emory-university/atlanta-campus-tour/emory-university-hospital>. Accessed 21 December 2026.
   * `emory-university-hospital`: teaching hospital on campus
168. <a id="s168"></a>**S168** Visitor Policy. Emory Healthcare. <https://www.emoryhealthcare.org/patients-visitors/visitor-resources/visitor-policy>. Accessed 21 December 2026.
   * `emory-university-hospital`: photography rule; rules for visitors of patients
   * `winship-cancer-institute`: rules for visitors of patients
   * `visit: photography`: no photos, videos or voice recordings of others in the hospital
169. <a id="s169"></a>**S169** Visitor Resources. Emory Healthcare. <https://www.emoryhealthcare.org/patients-visitors/visitor-resources>. Accessed 21 December 2026.
   * `emory-university-hospital`: photo ID and name tag for visitors
   * `visit: staying`: guest services desk, telephone number, lodging and long-term parking
170. <a id="s170"></a>**S170** Place names: Winship Cancer Institute. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202042213/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/winship-cancer-institute.html>. Accessed 21 December 2026.
   * `winship-cancer-institute`: Robert Winship, maternal grandfather; Woodruff’s mother; building of 2003
171. <a id="s171"></a>**S171** Place names: Vaughn-Jordan Healing Garden. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202040821/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/vaughn-jordan-garden.html>. Accessed 21 December 2026.
   * `winship-cancer-institute`: Vaughn-Jordan Healing Garden, 2006
172. <a id="s172"></a>**S172** R. Randall Rollins Building dedication (November 2022). Rollins School of Public Health. <https://sph.emory.edu/news/r-randall-rollins-dedication>. Accessed 21 December 2026.
   * `rollins-school-of-public-health`: naming of 1994, building of 1995, ten floors, gift of $65 million, dedication of November 2022
   * `map names`: ten floors of the R. Randall Rollins Building
173. <a id="s173"></a>**S173** Film locations: Rollins School of Public Health. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_rsph.html>. Accessed 21 December 2026.
   * `rollins-school-of-public-health`: opening of the Claudia Nance Rollins Building in 2010
174. <a id="s174"></a>**S174** Place names: Grace Crum Rollins Building. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202030509/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/rollins-grace-crum-building.html>. Accessed 21 December 2026.
   * `rollins-school-of-public-health`: Grace Crum Rollins
175. <a id="s175"></a>**S175** Place names: Claudia Nance Rollins Building. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202030347/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/rollins-claudia-nance-building.html>. Accessed 21 December 2026.
   * `rollins-school-of-public-health`: Claudia Nance Rollins
176. <a id="s176"></a>**S176** FAQs. Emory Dining. <https://dining.emory.edu/about/faqs.html>. Accessed 22 December 2026.
   * `rollins-school-of-public-health`: Rollins Café in the Grace Crum Rollins Building
177. <a id="s177"></a>**S177** Place names: Nell Hodgson Woodruff School of Nursing. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202043940/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/woodruff-nursing-school.html>. Accessed 21 December 2026.
   * `school-of-nursing`: Red Cross in both wars, naming of 1967, building of 2001
178. <a id="s178"></a>**S178** Film locations: Nell Hodgson Woodruff School of Nursing. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_son.html>. Accessed 21 December 2026.
   * `school-of-nursing`: teaching pavilion, clinical skills lab
179. <a id="s179"></a>**S179** Place names: Brumley Bridge. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202000937/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/brumley-bridge.html>. Accessed 21 December 2026.
   * `health-sciences-research-buildings`: Brumley Bridge over Haygood Drive
180. <a id="s180"></a>**S180** Emory unveils Georgia’s largest health sciences research building (March 2023). Emory News Center. <https://news.emory.edu/stories/2023/03/emory-unveils-georgias-largest-health-sciences-research-building>. Accessed 21 December 2026.
   * `health-sciences-research-buildings`: size, floors, architect, Crick Institute, green wall, researchers, Portuguese marble, March 2023
181. <a id="s181"></a>**S181** Film locations: Health Sciences Research Building I. Emory University, Film Management. <https://filming.emory.edu/film-locations/mc_hsrb.html>. Accessed 21 December 2026.
   * `health-sciences-research-buildings`: first building and its bridge to the Children’s Center
182. <a id="s182"></a>**S182** How Emory works: The WaterHub (July 2023). Emory News Center. <https://news.emory.edu/stories/2023/07/how-emory-works-waterhub>. Accessed 21 December 2026.
   * `waterhub`: since 2015, greenhouse, wetlands, 400,000 gallons, trimming the plants, blue dye
   * `walk: environment, stop 11`: greenhouse, microbes, purple pipes, water for heating, cooling and toilets, not for drinking
183. <a id="s183"></a>**S183** H2O Innovation acquires the Emory WaterHub (November 2026). Water Online. <https://www.wateronline.com/doc/h-2-o-innovation-acquires-the-emory-waterhub-expanding-its-model-for-owning-and-operating-water-wastewater-infrastructure-0001>. Accessed 21 December 2026.
   * `waterhub`: sale of November 2026, nearly 40 percent, more than 500 million gallons
184. <a id="s184"></a>**S184** Shuttles. Emory Transportation and Parking Services. <https://transportation.emory.edu/shuttles>. Accessed 21 December 2026.
   * `woodruff-circle`: free shuttles, routes
   * `visit: shuttles`: list of routes and stops
   * `visit: staying`: stop at the hotel
   * `dialogue: thing-shelter`: routes and seasons
   * `map names`: stop names, some of them old
185. <a id="s185"></a>**S185** Campus transit map 2026. Emory Transportation and Parking Services. <https://transportation.emory.edu/uploads/route_maps/2026campustransitfinal.pdf>. Accessed 21 December 2026.
   * `woodruff-circle`: hub, routes to Decatur station and Midtown, no ID needed
186. <a id="s186"></a>**S186** Emory Launches TripShot for Shuttle Tracking (September 2026). Emory Transportation and Parking Services. <https://transportation.emory.edu/article/emory-launches-tripshot-for-shuttle-tracking>. Accessed 21 December 2026.
   * `woodruff-circle`: live tracking on TripShot
   * `visit: shuttles`: TripShot since September 21, 2026
   * `dialogue: thing-shelter`: live tracking
187. <a id="s187"></a>**S187** MARTA Service Changes (2026). Emory Transportation and Parking Services. <https://transportation.emory.edu/article/marta-service-changes>. Accessed 21 December 2026.
   * `woodruff-circle`: city bus on Clifton Road
   * `visit: getting-here`: routes 11, 15 and 17 since April 18, 2026; routes 6 and 36 retired
188. <a id="s188"></a>**S188** Place names: Woodruff Circle. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202044048/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/woodruff-circle.html>. Accessed 21 December 2026.
   * `woodruff-circle`: 2012, central shuttle hub
189. <a id="s189"></a>**S189** Main campus map with building names (revised March 11, 2026). Emory University, Campus Maps. <https://map.emory.edu/mappdf/gis_map/MainCampus_Name.pdf>. Accessed 21 December 2026.
   * `peavine-parking-lot`: lot marked for visitors, the two decks for permit holders
   * `visit: parking`: positions of the visitor parking areas
   * `map names`: positions of buildings on the official map (March 2026)
190. <a id="s190"></a>**S190** Place names: Hornbostel Creek. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202012717/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/hornbostel-creek.html>. Accessed 21 December 2026.
   * `peavine-parking-lot`: Henry Hornbostel Creek, named in 2004, piped underground from Cox Hall to the deck
191. <a id="s191"></a>**S191** Landmarks: overview (Quad, gate, Lullwater House and Preserve). Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220131215353/https://emoryhistory.emory.edu/facts-figures/places/landmarks/index.html>. Accessed 21 December 2026.
   * `lullwater-entrance`: 154 acres, house of 1925, purchase of 1958, presidents since 1963
192. <a id="s192"></a>**S192** Place names: Ernest Richardson Creek. Emory University, History and Traditions (Internet Archive copy). <https://web.archive.org/web/20220202023716/https://emoryhistory.emory.edu/facts-figures/places/names/atlanta/richardson-creek.html>. Accessed 21 December 2026.
   * `lullwater-entrance`: Ernest Richardson Creek along the entrance drive, 2004
193. <a id="s193"></a>**S193** Things to do around Emory in June (May 2024). Emory News Center. <https://news.emory.edu/stories/2024/05/things-do-around-emory-june>. Accessed 21 December 2026.
   * `lullwater-entrance`: daylight hours, 154 acres, Candler Lake
194. <a id="s194"></a>**S194** Atlanta Hiking Guide. Emory Climate Hub. <https://climatehub.emory.edu/blog/atlanta-hiking-guide>. Accessed 21 December 2026.
   * `lullwater-entrance`: trails, turtles, no parking on site
195. <a id="s195"></a>**S195** Birdfest at the Carlos. Michael C. Carlos Museum. <https://carlos.emory.edu/birdfest>. Accessed 21 December 2026.
   * `lullwater-entrance`: no restrooms, no motor vehicles
196. <a id="s196"></a>**S196** Posts on the Rose Library, page 4 (campus bridges). Emory Historian’s Blog. <https://emoryhistorian.org/category/rose-library/page/4/>. Accessed 21 December 2026.
   * `lullwater-entrance`: Candler, Lullwater House and the creek
197. <a id="s197"></a>**S197** Emory purchases former Egleston Hospital (November 2025). Emory News Center. <https://news.emory.edu/stories/2025/11/emory-purchases-former-egleston-hospital>. Accessed 21 December 2026.
   * `former-egleston-hospital`: purchase, buildings of 1968 and 2005, 7.5 acres, demolition of 12 to 18 months, open space, 840 parking spaces, move of September 2024
   * `map names`: closure, sale and planned demolition of the former Egleston hospital
198. <a id="s198"></a>**S198** Emory’s graduate student housing expansion slated to open in summer 2027 (October 2025). Emory News Center. <https://news.emory.edu/stories/2025/10/emorys-graduate-student-housing-expansion-slated-open-summer-2027>. Accessed 21 December 2026.
   * `the-ridge`: dates, beds, LEED Gold, walking time, second phase
   * `map names`: second phase of The Ridge and where it is being built
199. <a id="s199"></a>**S199** Traffic alert: Haygood Drive closure Aug. 28-30 (August 2026). Emory News Center. <https://news.emory.edu/stories/2026/08/traffic-alert-haygood-drive-closure-aug-28-30>. Accessed 21 December 2026.
   * `the-ridge`: construction on Haygood Drive in 2026
200. <a id="s200"></a>**S200** From Hartsfield-Jackson Atlanta International Airport to the main campus. Emory Transportation and Parking Services. <https://help.transportation.emory.edu/hc/en-us/articles/37108368992788-Atlanta-Hartsfield-Jackson-International-Airport-Emory-University-Main-Campus>. Accessed 21 December 2026.
   * `visit: getting-here`: rail, bus and shuttle connections from the airport
   * `visit: shuttles`: shuttles free, no Emory ID needed, not all routes run at all times
   * `visit: staying`: free CCTMA shuttle, not at all hours
   * `dialogue: thing-shelter`: free, no Emory ID needed
201. <a id="s201"></a>**S201** Traffic alert: Healthgate Drive closure (August 2026). Emory News Center. <https://news.emory.edu/stories/2026/08/traffic-alert-healthgate-drive-closure>. Accessed 21 December 2026.
   * `visit: getting-here`: inbound lane of Healthgate Drive closed for good, way round by Clifton Road and Gambrell Drive
202. <a id="s202"></a>**S202** About and contact. Emory Transportation and Parking Services. <https://transportation.emory.edu/about>. Accessed 22 December 2026.
   * `visit: parking`: telephone number of the parking office
203. <a id="s203"></a>**S203** SafeRide. Emory Transportation and Parking Services. <https://transportation.emory.edu/saferide>. Accessed 22 December 2026.
   * `visit: shuttles`: free night-time service, telephone number
204. <a id="s204"></a>**S204** Locations. Emory Dining. <https://dining.emory.edu/locations/index.html>. Accessed 21 December 2026.
   * `visit: food`: dining halls and cafés, places open only in the academic year
205. <a id="s205"></a>**S205** Group Visits. Emory Dining. <https://dining.emory.edu/programs-and-events/group-visits.html>. Accessed 22 December 2026.
   * `visit: food`: groups at Cox Hall and the Dobbs Common Table, vouchers
206. <a id="s206"></a>**S206** Farmer’s Market. Emory Dining. <https://dining.emory.edu/programs-and-events/farmers-market.html>. Accessed 22 December 2026.
   * `visit: food`: market on McDonough Plaza and what it sells
207. <a id="s207"></a>**S207** Emory Conference Center Hotel. Emory Conference Center Hotel. <https://www.emoryconferencecenter.com/>. Accessed 22 December 2026.
   * `visit: staying`: address; reservations for Commencement 2027
208. <a id="s208"></a>**S208** Department of Accessibility Services. Emory Department of Accessibility Services. <https://accessibility.emory.edu/>. Accessed 22 December 2026.
   * `visit: accessibility`: telephone number
209. <a id="s209"></a>**S209** Get Help. Emory Police Department. <https://police.emory.edu/services/help.html>. Accessed 21 December 2026.
   * `visit: safety`: Emory Police number, 24 hours, police escort, Emory Safe app
   * `dialogue: thing-phone`: telephone numbers
210. <a id="s210"></a>**S210** Contact Us. Emory Police Department. <https://police.emory.edu/about/contact-us.html>. Accessed 21 December 2026.
   * `visit: safety`: emergency number
   * `map names`: police headquarters at 1547 Clifton Road
211. <a id="s211"></a>**S211** A guide to Emory’s recent campus safety enhancements (January 2026). Emory News Center. <https://news.emory.edu/stories/2026/01/guide-emorys-recent-campus-safety-enhancements>. Accessed 21 December 2026.
   * `visit: safety`: blue-light phones connect to the police
   * `dialogue: thing-phone`: one press of the button connects to the campus police
   * `dialogue: night-02`: blue-light phones connect to the campus police
212. <a id="s212"></a>**S212** Frequently asked questions about filming and photography on campus. Emory University, Film Management. <https://filming.emory.edu/procedures/faq.html>. Accessed 21 December 2026.
   * `visit: photography`: private property; still photography and scouting need arrangements
213. <a id="s213"></a>**S213** Climate normals 1991 to 2020, Hartsfield-Jackson Atlanta International Airport. U.S. National Oceanic and Atmospheric Administration (NCEI). <https://www.ncei.noaa.gov/access/services/data/v1?dataset=normals-monthly-1991-2020&stations=USW00013874&format=json&dataTypes=MLY-TMAX-NORMAL,MLY-TMIN-NORMAL,MLY-PRCP-NORMAL,MLY-SNOW-NORMAL&units=standard>. Accessed 22 December 2026.
   * `visit: weather`: monthly average highs, lows, rain and snow, 1991 to 2020
214. <a id="s214"></a>**S214** Medical Interpretation and Translation Services. Emory Healthcare. <https://www.emoryhealthcare.org/patients-visitors/patient-resources/interpretation>. Accessed 21 December 2026.
   * `visit: languages`: free interpretation, more than 200 languages, phone and video
215. <a id="s215"></a>**S215** International Student and Scholar Services. Emory International Student and Scholar Services. <https://isss.emory.edu/>. Accessed 21 December 2026.
   * `visit: languages`: services for international students and scholars
216. <a id="s216"></a>**S216** Campus Public Art (walking tour with map). Emory University, Public Art Committee. <https://campus-tours.opentour.site/campus-public-art>. Accessed 22 December 2026.
   * `art: dooley-goes-on-forever`: artist, year, material, place and what to look for
   * `art: an-american-dream`: artist, year, material, place and what to look for
   * `art: tower-one`: artist, year, material, place and what to look for
   * `art: directors-chair`: artist, year, material, place and what to look for
   * `art: rittenberry-installation`: artist, year, material, place and what to look for
   * `art: construction-200`: artist, year, material, place and what to look for
   * `art: robert-w-woodruff-statue`: artist, year, material, place and what to look for
   * `art: emory-bench`: artist, year, material, place and what to look for
   * `art: whisper-chair`: artist, year, material, place and what to look for
   * `art: stone-grove`: artist, year, material, place and what to look for
   * `art: source-route`: artist, year, material, place and what to look for
   * `art: resting-figure`: artist, year, material, place and what to look for
   * `art: untitled-chair-dillehay`: artist, year, material, place and what to look for
217. <a id="s217"></a>**S217** Dedication of COVID-19 sculpture honors Emory Healthcare and university personnel (June 2023). Emory News Center. <https://news.emory.edu/stories/2023/06/dedication-covid-19-sculpture-honors-emory-healthcare-and-university-personnel>. Accessed 22 December 2026.
   * `art: resting-figure`: artist, year, material, place and what to look for
218. <a id="s218"></a>**S218** Torso 11 (model for Resting Figure). Emory Libraries, online exhibition The Power of Objects. <https://exhibits.libraries.emory.edu/the-power-of-objects/torso-11%ef%bf%bc/>. Accessed 22 December 2026.
   * `art: resting-figure`: artist, year, material, place and what to look for
219. <a id="s219"></a>**S219** Biking. Emory Transportation and Parking Services. <https://transportation.emory.edu/biking>. Accessed 22 December 2026.
   * `dialogue: thing-repair`: the Fixie, a free do-it-yourself workshop run by students, across from the Depot
   * `walk: environment, stop 10`: the Fixie: student volunteers, tools and advice free of charge, in the garage across from the Depot
220. <a id="s220"></a>**S220** Map data for the Emory campus. OpenStreetMap contributors. <https://www.openstreetmap.org/#map=16/33.7920/-84.3235>. Accessed 21 December 2026.
   * `map names`: names, addresses and footprints compared with the current Emory pages (state of the project data)
221. <a id="s221"></a>**S221** 20 ways Emory is building a greener future (April 2026). Emory News Center. <https://news.emory.edu/features/2026/04/20-ways-emory-building-greener-future>. Accessed 29 December 2026.
   * `dialogue: green-01, green-03`: the WaterHub is a greenhouse in which plants clean waste water
   * `dialogue: green-07`: battery-powered shuttles since 2025
   * `dialogue: green-10`: a collection of what students leave behind when they move out, every spring
   * `dialogue: green-11`: the farmers market, on Tuesdays in the academic year
   * `dialogue: green-15`: green roofs on several buildings
   * `dialogue: tree-09`: the educational gardens: who helps may take home what is ripe
222. <a id="s222"></a>**S222** Biodiversity and Landscape. Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/initiatives/grounds/>. Accessed 29 December 2026.
   * `dialogue: tree-01`: no net loss of forest canopy: for trees that are removed new ones are planted
   * `dialogue: tree-10`: fallen leaves are composted and come back to the flower beds
   * `dialogue: green-13`: the garden at Cox Bridge is part of the Rosalynn Carter Pollinator Trail
   * `dialogue: mateo-5`: at least 175 species of wildlife in Lullwater
223. <a id="s223"></a>**S223** Zero Landfill Waste. Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/programs/zero-landfill-waste/>. Accessed 29 December 2026.
   * `dialogue: green-05, green-06`: five sorting bins in the large buildings; napkins and food go into the compost
224. <a id="s224"></a>**S224** We Got Game (Emory Magazine, July 2026). Emory News Center. <https://news.emory.edu/features/2026/07/emag-we-got-game>. Accessed 29 December 2026.
   * `dialogue: club-04`: twelve national titles of the women in swimming and diving
225. <a id="s225"></a>**S225** Time on the clock (Winter 2019). Emory Magazine. <https://magazine.emory.edu/issues/2019/winter/emory-everywhere/time-on-the-clock/index.html>. Accessed 29 December 2026.
   * `dialogue: club-03`: there is no football team, and a shirt in the bookstore says that it is undefeated
226. <a id="s226"></a>**S226** Emory Experience. Emory University, Undergraduate Admission. <https://apply.emory.edu/community/index.html>. Accessed 29 December 2026.
   * `dialogue: club-01`: more than 400 student organizations, Atlanta and Oxford together
227. <a id="s227"></a>**S227** Incentives Fund Awards. Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/incentives-fund-awards/>. Accessed 29 December 2026.
   * `dialogue: tree-12`: native plants for bees, butterflies and hummingbirds at the entrance of the Woodruff Library
228. <a id="s228"></a>**S228** Replanting follows tree removal in campus construction projects (September 2012). Emory News Center. <https://news.emory.edu/stories/2012/09/er_planned_tree_removal_replanting/campus.html>. Accessed 29 December 2026.
   * `dialogue: tree-02, tree-07`: tulip trees and beeches are among the trees of the campus
229. <a id="s229"></a>**S229** The Trees in the Forest (Emory Magazine, November 2019). Emory News Center. <https://news.emory.edu/features/2019/11/emag-trees-in-the-forest/>. Accessed 29 December 2026.
   * `dialogue: tree-03`: loblolly pines all over the campus
   * `dialogue: tree-04`: the old white magnolias at Baker Woodland
230. <a id="s230"></a>**S230** Majors and Minors. Oxford College of Emory University. <https://oxford.emory.edu/academics/major-minor/index.html>. Accessed 29 December 2026.
   * `dialogue: the sixteen students with a name`: the names of their majors
251. <a id="s251"></a>**S251** Green Roofs Take Root at Emory (August 2017). Emory News Center. <https://news.emory.edu/stories/2017/08/er_green_roofs_emory/campus.html>. Accessed 29 December 2026.
   * `walk: environment, stop 1`: the planted patch on the roof: students in 2008, drought, more than 500 new plants in 2017 through a senior of the department
   * `walk: environment, stop 9`: the quadrangle is a planted roof; soil and plants slow the rain
252. <a id="s252"></a>**S252** About Environmental Sciences. Emory University, Department of Environmental Sciences. <https://envs.emory.edu/about/index.html>. Accessed 29 December 2026.
   * `walk: environment, stop 1`: the department on the fifth floor, the top one
253. <a id="s253"></a>**S253** Benefits of Trees and Vegetation (May 2026). U.S. Environmental Protection Agency. <https://www.epa.gov/heatislands/benefits-trees-and-vegetation>. Accessed 29 December 2026.
   * `walk: environment, stop 2`: shade; leaves give off water, and its evaporation takes heat out of the air
254. <a id="s254"></a>**S254** Emory Profile: Building community, the green way (April 2000). Emory Report. <https://news.emory.edu/emory-report-archive/erarchive/2000/April/erapril.10/4_10_00profile.html>. Accessed 29 December 2026.
   * `walk: environment, stop 3`: February 2000, more than 80 volunteers, ten truckloads of ivy
255. <a id="s255"></a>**S255** Greenspace at Emory: Finding the Balance, by Orli Hendler (April 2017). Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/wp-content/uploads/2018/12/HistGreenspaceHendler5-18-17.pdf>. Accessed 29 December 2026.
   * `walk: environment, stop 3`: ivy takes light and nutrients from other plants; the wildflowers came back
256. <a id="s256"></a>**S256** Earth Day Forest Restoration (April 2024). Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/event/earth-day-forest-restoration>. Accessed 29 December 2026.
   * `walk: environment, stop 3`: volunteers called to Baker Woodland to remove invasive plants
257. <a id="s257"></a>**S257** Energy. Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/initiatives/energy/>. Accessed 29 December 2026.
   * `walk: environment, stop 4`: solar panels on the Fishburne deck since June 2021; electricity for 337 homes in 2023
   * `walk: environment, stop 8`: wells under McDonough Field heat and cool the Student Center
258. <a id="s258"></a>**S258** Goizueta renovation earns Emory’s first LEED gold rating (March 2005). Emory Report. <https://news.emory.edu/emory-report-archive/erarchive/2005/March/March%2021/goizueta.htm>. Accessed 29 December 2026.
   * `walk: environment, stop 5`: mechanical systems renovated; first building on a university campus with LEED Gold for existing buildings
259. <a id="s259"></a>**S259** Woodruff Circle realignment project to improve access, safety and aesthetics (May 2012). Emory News Center. <https://news.emory.edu/stories/2012/05/er_woodruff_circle_realignment/campus.html>. Accessed 29 December 2026.
   * `walk: environment, stop 6`: the plan: trees, and a rain garden that holds storm water and lets it sink into the ground
260. <a id="s260"></a>**S260** New places and spaces transform campus landscape (January 2013). Emory News Center. <https://news.emory.edu/stories/2013/01/new-places-and-spaces-transform-campus-landscape>. Accessed 29 December 2026.
   * `walk: environment, stop 6`: the circle as finished, with new trees and shrubs
261. <a id="s261"></a>**S261** Stormwater Management and Water Conservation at Emory University, by Kelly Endres (April 2017). Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/wp-content/uploads/2018/12/HistWaterEndres5-19-17.pdf>. Accessed 29 December 2026.
   * `walk: environment, stop 6`: the planted hollow for rain water in the middle of the circle
   * `walk: environment, stop 9`: planted roof at the quadrangle of the first-year halls
262. <a id="s262"></a>**S262** Interactive Map. Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/impact/interactive-map/>. Accessed 29 December 2026.
   * `walk: environment, stop 6`: the hollow for rain water in Woodruff Circle
   * `walk: environment, stop 9`: the quadrangle is a planted roof over the parking deck below
263. <a id="s263"></a>**S263** Four Emory streams nameless no more (May 2004). Emory Report. <https://news.emory.edu/emory-report-archive/erarchive/2004/May/er%20may%2010/5_10_04streams.html>. Accessed 29 December 2026.
   * `walk: environment, stop 6`: storm water runs off the campus into its creeks and wears them down
264. <a id="s264"></a>**S264** Urbanization - Hydrology (January 2026). U.S. Environmental Protection Agency. <https://www.epa.gov/caddis/urbanization-hydrology>. Accessed 29 December 2026.
   * `walk: environment, stop 6`: drains carry storm water fast to the streams
265. <a id="s265"></a>**S265** Waste. Emory Office of Sustainability Initiatives. <https://sustainability.emory.edu/initiatives/waste/>. Accessed 29 December 2026.
   * `walk: environment, stop 7`: no containers for landfill waste outdoors, only for compost and recycling
266. <a id="s266"></a>**S266** Cox Hall sustainability audit reveals need for education on composting v. recycling (June 2014). Emory News Center. <https://news.emory.edu/stories/2014/06/er_cox_hall_waste_audit/campus.html>. Accessed 29 December 2026.
   * `walk: environment, stop 7`: the trial outside Cox Hall in January 2014; some of the compost back in the planting beds after 90 days
267. <a id="s267"></a>**S267** Geothermal Heat Pumps (July 2026). U.S. Department of Energy. <https://www.energy.gov/eere/geothermal/geothermal-heat-pumps>. Accessed 29 December 2026.
   * `walk: environment, stop 8`: heat put into the ground in summer and taken out in winter; steady temperature from about 30 feet down
268. <a id="s268"></a>**S268** Using Green Roofs to Reduce Heat Islands (September 2026). U.S. Environmental Protection Agency. <https://www.epa.gov/heatislands/using-green-roofs-reduce-heat-islands>. Accessed 29 December 2026.
   * `walk: environment, stop 9`: planted roofs hold back rain and stay far cooler than ordinary roofs
269. <a id="s269"></a>**S269** Smarter Water: Emory’s WaterHub (Emory Magazine, April 2020). Emory News Center. <https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub>. Accessed 29 December 2026.
   * `walk: environment, stop 11`: microbes on the roots of the plants digest the waste
