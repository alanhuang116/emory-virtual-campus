# Emory Village: the row, the corner building and the hut

Three houses, scripts `quad_village_row.py`, `quad_village_corner.py`, `quad_village_hut.py`, shared parts in `_quad_village.py`. Signs are blank on purpose, house numbers are real. Heights are world heights (elevation - 280).

| House | OSM | Frame (x along the street front, y into the building) |
|---|---|---|
| `village-row`, 1561 to 1583 North Decatur Road, 1920s | way/51278051 | origin (-146.53, -301.61), turned 198.37 degrees; the party walls lean: x = x0 + 0.247 y |
| `village-corner`, 1593 North Decatur Road, 1920s | way/51294612 | origin (-124.2, -305.1), turned 155 degrees |
| `village-hut`, 1405 Oxford Road | way/51298368 | origin (-188.7, -260.7), turned 128 degrees |

Sources of the fronts are named at the head of every script. Roofs: laser survey of 2018, aerials of 2024 and 2025, state obliques of 2024. **[M]** measured, **[S]** seen in a picture.

## Roof and rear sides

Work of December 2026, `tools/buildings/roofs/village-row.json`, `village-corner.json`, `village-hut.json`. All three carry a **white sheet roof** in 2024 and 2025 [S]; the old models had grey ones.

### Row
- **Planes** [M]: every shop has a roof of its own that falls to a gutter at the rear (edges at -6.03 and -7.88); the wall between 1579 and the dark row is stepped; a low hump runs over the joint between 1583 and 1581.
- **Machines** [M: laser 2018, those set later from 2024 and 2025]: some fifty, placed one by one: 22 condensers, 11 fans, 7 roof units, 7 flues, two stacks at (43.42, 19.5), 3.05 m high, and (41.8, 20.0); pipe lines and a few patches between them.
- **Service masts** [S: their shadows in 2025] at x 4.35, 6.55, 20.75, 58.7 and 63.3 on the rear edge.
- **Guessed**: windows, doors, louvres and meters of the rear walls; that the low white roof in the yard is a cold room; the kind of the smallest things.
- **Not touched, outline differs**: the east wall of the addition lies 0.6 to 1.0 m farther west in the laser survey, the rear edge of the low part 1.0 to 1.4 m farther out.

### Corner building
- **Planes** [M, within 2 cm]: front block -4.318 - 0.0646 y; raised middle part flat at -4.19 (x 0.35 to 7.3, y 11.5 to the alley wall); east part -4.93 + 0.0188 x - 0.0113 y; rear part -2.474 - 0.0547 x - 0.118 y, one step of 0.23 m below the east part along the line (2.30, 23.61) to (-3.65, 27.83), seen as a dark line in 2025; west part -5.765 - 0.0183 x - 0.0069 y. No parapets toward the alley and the car park, the eave stands 0.4 m out.
- **Machines** [S: 2025, 2024]: the sheets are newer than the laser survey, so most units come from the photographs: seven on the raised part, one of 2.3 m near the glass roof, one of 1.75 m on the west part. The unit behind the street gable is in the laser survey too.
- **Awning toward the car park** [S: 2025]: tan, 2.2 m deep. **Low roof behind the rear wall** [M: -6.0 to -6.34, reaches y 33.4], drawn open on two posts; what stands under it is not known.
- **Guessed**: doors, windows, louvres, meters and masts on the alley, rear and car-park walls.
- **Not touched, outline differs**: the wall toward the car park is drawn 0.6 to 1.0 m too far out.

### Hut
- **Flat roof** [M]: -9.55 - 0.034 (y - 5) between parapets at -9.10, behind the pointed metal roof; two kitchen fans at (-0.40, 8.55), 1.15 m high, and (0.60, 10.45), 1.2 m high; small spots of 2025 at (-0.65, 13.95), (0.5, 13.0), (-0.75, 5.75).
- **Side toward the car park**: front half plain brick [S]; small windows, louvre and gas meter of the rear half, the rear wall and the door of the shed are guesses.
- **Not touched, outline differs**: the roof ends at y 16.2 to 16.35 in the laser survey, the rear wall is drawn at 15.45.
