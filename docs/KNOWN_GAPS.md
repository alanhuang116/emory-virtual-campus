# What is measured, what is estimated, what is missing

The virtual campus is meant for people who want to visit Emory. This page says how far it can be trusted.

## Measured or taken from a named source

| What | Source | Accuracy |
|---|---|---|
| Shape of the ground | USGS 3DEP lidar, flown in the winter of 2018, 1 m grid | about 0.1 to 0.2 m |
| Building outlines | OpenStreetMap (December 2026), moved onto the lidar | about 0.5 to 1 m |
| Building heights and roof shapes | the same lidar; for newer buildings aerial photographs | about 0.15 to 0.5 m |
| Landmark facades | photographs, scaled with the lidar and with each other | about 0.15 m on the main lines |
| Position, height and crown base of trees | lidar 2018, checked against the USDA aerial photo of October 2025: felled trees removed, new ones added | about 0.5 to 1 m |
| Paths, stairs, roads, bicycle stands, benches, stops, emergency phones, outdoor art | OpenStreetMap, corrected with the aerial photo | about 1 m |
| Sun, moon and stars | computed for Atlanta, date and hour | exact for the eye |
| Texts about places | sources listed with each place and in `docs/SOURCES.md` | as dated there |

## Estimated

* **Kinds of trees.** The survey gives position, height and shape, not the species. Species are chosen from those that grow on campus, by height, shape and evergreen or not. A given tree may be a different kind in reality.
* **Trees planted since 2018**: height is derived from the width of the crown in the photo of 2025.
* **Backs and courtyards** of buildings that no public photograph shows follow the visible sides.
* **Bridges from below.** Line, width, height and parapets of every bridge are measured in the lidar. What carries them (arches, beams, posts) is certain only where a photograph shows it, as for the footbridge at the old depot; for Cox Bridge and the Mizell Drive bridge it follows pictures of their sister bridges of about 1920, for the others common practice.
* **Ordinary buildings** (offices, clinics, parking decks, houses) that are not modelled one by one get walls, windows and doors from rules: number of floors, use, year and the colours seen from the air. Their main entrances are where the map, a photograph or the footpaths show them.
* **Colours** come from photographs taken in different light, compared with each other.
* **Small things** such as bins, parked cars, bicycles, signs without position data and people stand where such things usually stand.
* **Sculptures** are simplified; they show where a work stands and roughly what it looks like. The works belong to their artists.

## Invented

* All people, their names and what they say about themselves. No real person is shown.
* The weather you choose, and how full the campus is. The rhythm of the day follows class hours in general, not a timetable.

## Missing

* The inside of buildings.
* Beyond the detailed area (about 1.4 by 1.4 km around the Quad) there is only scenery: ground, trees and simple buildings. The Clairmont campus, Lullwater House and Oxford College are not included.
* Building sites and changes after October 2025.
* Step-free routes use what OpenStreetMap knows. For a visit that depends on it, please ask Emory's accessibility office.

## Computers

Built for ordinary laptops with integrated graphics and tested on a fast computer with the workload limited to what such laptops can do. The numbers for real laptops are estimates until more people have tried it.
The site lowers its own picture quality when the frame rate drops.

Mistakes are best reported as an issue in this repository, with the name of the place and, if possible, a photograph.
