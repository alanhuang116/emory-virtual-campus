# Dobbs Hall (Emory building 3050)

Residence hall of the first campus period (1916 from memory, not checked), renovated. Three narrow wings in a C round a court that opens to the east, closed by a low lounge with an **arcade of five round arches**. Grey-white Georgia marble with pink marble trim, red clay tile gables with dark eaves. The only residence hall in marble.

Marks: **[S]** seen, **[M]** measured (lidar; photo 110 resected, small picture, ±0.4 m), **[I]** inferred. Heights NAVD88 (game Y = height - 280).

| Body | origin, azimuth | eaves u | eaves v (left of u) | eave | ridge |
|---|---|---|---|---|---|
| North wing | (-34.6,246.3) 72 | -17..16.8 | -8.2..5.3 | 287.35 | 290.35 at v -1.6 |
| South wing | (-23,217.6) 72 | -19.2..15.25 | -8.5..4.8 | 287.35 | 290.35 at v -1.7 |
| West wing | (-42,228.8) 162 | between the two | -4.8..4.0 | 287.35 | 289.3 at v -0.3 |
| Lounge | (-26,233.5) 162 | -13..13 | -8.7..2.5 | 283.35 | 285.2 at v -3.2 |

All [M]. Gable roofs, slope 0.46; eaves 0.65 m deep at the long sides, 0.5 m at the gables. Ground: court 278.75, narrow inner court between lounge and west wing 276.0, south 275.5-276.1, north 277.5-278.7, east 278.5-278.9, west 276.1-278.2. So **three storeys to the court, four to the south and west**.

## Walls [S 110, 015, 016]
Marble ashlar in random courses (0.2-0.35 m high), blue-grey, white and a few warm pieces, joints fine and flush; corners, window frames, arches, plinth and the cornice band in **pink-orange marble** (0.35 m corner strips, 0.12 m window frames).
- **Sash windows** 1.0 m wide, 1.45-1.65 m high, 8 over 8 (four panes wide), white, reveal 0.12 m. Heads / sills: 281.05 / 279.4, 284.1 / 282.4, 286.8 / 285.3; floor height **2.9 m**; on the low sides one more row 276.6-278.1 [I].
- South wing, court (north) side, u from the east end: windows at 12.1, 10.8 (a pair), 7.2; tall **stair window** 1.2..4.3 with a semicircular blue-green fan head (crown 286.4) and sidelights; then -1.3. North wing, court side: mirrored: single, then a pair, one dark pipe between [S 015].
- Gable ends (east): three or four rows of three windows, a **round window** 1 m wide in the gable [S historical photos]; pink corner strips; eave with short return.
- Dark brown metal half-round gutters, brown soffit boards, brown pipes, small half-round hood vents (dark, 0.8 m) in pairs near the eaves; brick chimney, stuccoed cream, 1.6 x 1.0 m, up to about 291.5 at the inner corner of the south wing.

## Arcade [S, M]
East front of the lounge, wall at v 1.8 (eave 0.7 m out), eave 283.35. Five round arches, openings 2.4 m, piers 1.1 m, spacing about 3.45 m, first jamb at u 7.9; springing 281.85, crown 283.05; plinth 0.35 m. Pink marble voussoirs flush with the wall. Behind it a porch 2.3 m deep: grey plaster ceiling 282.9 with three small pendant lamps, large windows 6 x 5 panes in white frames, dark glazed doors at both ends. Paving of the court: marble slabs in mixed whites, greys and pinks; low granite walls round two planted beds, brick walk to the east.

## Other sides
North, south and west sides: same marble and windows, about 3 m apart in pairs [I, seen only from above]; skylight-like small hoods on the inner slopes. The west wing's court side (east) shows six columns of single windows, 2.97 m apart; its two upper rows look over the lounge roof [M, oblique views of 2024]. The inner court (276.0) between them is 6 m wide and hidden from the ground.

## Roof and rear sides
Work of December 2026: `centre_dobbs.py` and `tools/buildings/roofs/dobbs.json`. Frame of the script: origin (-26,233.5), turned 108.36 degrees; x runs north along the arcade, y to the west into the house. Sources: lidar 2018, aerial of October 2025, the oblique views of June 2024 (`skyphoto.py`), `dorms/106.jpg` (December 2012, from the south-west; camera good to 0.1-0.2 m here), `studentcenter/138.jpg` (solved again on the windows of the south side, 1.2 px: x -39.36, y 110.92, height 67.73, heading 40.07, pitch -18.11, roll -1.77, field of view 38.46) and the photograph of 1962 `dobbs_979h`.
- **Corners** [M, lidar]: the wings of 1916 and the west wing meet in tiles. The slope of an old wing to the court runs on to a valley, the end slope of the west wing runs up to the old gable, and a small flat lies on top between the ridges, half red (289.68), half pale metal (289.47).
- **Hood vents** [M: 106, 138]: half round, 1.05 m wide, dark sheet with a pale edge, louvre set back, wide pale apron. Old wings: outer slope y -7.6, -2.4, 3.7, 9.3, court slope -7.6, -2.2, 6.15, 9.4, 4.8 m below the ridge; west wing five outside (7.4 m apart), three inside; two on the front slope of the lounge.
- **Chimney** [M]: top 290.97, a flat pale metal cap, no pot; dark flashing, a cricket behind it. The flat roofs beside the lounge are grey membrane [106].
- **Round vents** in the eastern gables: a black board 0.2 m behind the louvres; beside their straight ends one saw the sky through the hollow roof.
- **South side** [M: 138, 0.05 m] and **west side** [M: 106]: every window as built. **East side of the west wing** [M: views of 2024]: six columns 2.97 m apart, windows about 1.0 x 1.25 m, heads 284.06 and 281.17. **Court end of the old wings** [S: 1962]: a pair of windows on all four storeys; downpipes.
- **Guessed**: the three windows of each end of the west wing, the door in the south, the lowest row over the inner court, the north side of the north wing (mirror of the south). The single window at y 5.15 on the second storey rests on one grey dot in the view of 2024.
- **Seen, but not built**: the photograph of 1962 has a door with a fanlight and steps in the middle of the wall behind the arcade; nobody shows whether it is still there.

## Colours (sRGB)
Marble #B8C1CF in shade, #D8D9D6 in sun; pink marble #D2AC95; tiles #A8553F; eaves and pipes #3B2F2A; sashes white.
Kit: `marble_slab` / `marble_grey` with `marble_pink` trim, `roof_tile`, `bronze_dark`, `paint_white`, `step_stone` for the court.

## Notes
- Photos `dorms/` 015, 016 (looking north from the arcade), 110 (looking south-west), 018 (common room), h_105s7h4530 and h_259c59zwmn (historical, from the east-south-east), `emap/3050.jpg`. Blind: north, south, west.
- **Map check**: both outlines are the eaves line within 0.5 m but too far north (Emory 1.75 m, OSM 0.5 m); the lounge is missing in both. The building has no name in the OSM list.
- 2025 aerial: eaves lean about 4 m east.
