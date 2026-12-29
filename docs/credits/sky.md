# Sky, light and weather

## Shipped data

| File | What | Source | Licence |
|---|---|---|---|
| `public/assets/sky/stars.bin` | position, brightness and colour of 3249 stars down to magnitude 5.6 | Yale Bright Star Catalogue, 5th revised edition, D. Hoffleit and W. H. Warren Jr., 1991, http://tdc-www.harvard.edu/catalogs/BSC5; converted by `tools/sky/build_stars.mjs` | public domain |
| `public/assets/sky/noise.bin.gz`, `noise-small.bin.gz` | noise volumes and weather map for the clouds, fine and coarse | computed by our own code (`tools/sky/noise_gen.ts`, `tools/sky/bake_noise.mjs`) | part of this project |
| `public/assets/sky/light.bin.gz` | light of the sky for every weather, height of the sun and haze | measured from our own sky (`dev/sky-light.ts`, `tools/sky/bake_light.mjs`) | part of this project |

Read by the visitor's browser, and only while the visitor has switched it on in the settings; nothing of it is stored or shipped: observations of the airports KPDK, KATL and KFTY, US National Weather Service (https://api.weather.gov), public domain.

No photographs, textures or models by others are used in the sky. Photographs of real weather were only looked at for comparison.

## Published methods behind our own code

* Atmosphere: S. Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique", Computer Graphics Forum, 2020.
* Sun and moon: J. Meeus, "Astronomical Algorithms", 2nd edition, 1998 (shortened series).
* Film curve: H. Uchimura, "HDR Theory and Practice", CEDEC 2017.
* Spectra used to fit a few constants (`tools/sky/spectral_reference.py`): solar spectrum ASTM G173; ozone absorption, A. Serdyuchenko et al., Atmospheric Measurement Techniques 7, 2014; colour matching functions, C. Wyman, P.-P. Sloan and P. Shirley, Journal of Computer Graphics Techniques 2 (2), 2013.
* Image filters: J. Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014 (bloom pyramid, gradient noise).
* Random numbers in shaders: M. Jarzynski and M. Olano, "Hash Functions for GPU Rendering", Journal of Computer Graphics Techniques 9 (3), 2020.
