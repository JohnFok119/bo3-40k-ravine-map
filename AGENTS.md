# The Cut

- During authorized local mod tests, handle launching and stopping BO3 through Steam. Check game state before deploying and keep unrelated Steam processes running.
- Run BO3's map compiler from the tools `bin` directory so it finds the navigation settings. Check for a nonempty ground navmesh even on exit code zero.
- For rigid environment models, Treyarch's `LOD0` bullet collision option stores `High` in the GDT. Literal `LOD0` produced fallback models in a fastfile. Check the linked XModels and bullet report.
- The Cut is an open ravine at night. Keep the foreground near black with the flashlight off, with distant yellow-green backlight and open sky between towering cliffs. The flashlight follows player aim. Keep overhead spotlights and the broken pulley out of the map. Judge the silhouette from player height in BO3.
- Keep world fog thin and dim in every direction, with `basedist` at zero to avoid a clear ring around the player. Use directional moonlight for backlighting. Leave `sunfog` and `ENABLE_SUN_FOG` off because the angular fog effect produced a yellow disk over the cliffs. Compare foreground shadows with the march reference and verify full turns with the flashlight off and on.
- Cover the playable area with a `volume_worldfog` brush and assign the fog asset to its active lighting states. Setting `fsi` on worldspawn alone left the ravine clear in BO3.
- Use native `volume_litfog` for atmospheric light. Stacked camera-facing particles formed a glowing column down the lane. Check the view looking up and along both directions. Keep the numeric spawn flags consistent with Radiant's named switches, including bit 512 for `ENABLE_SUN_FOG` on `volume_worldfog`.
- Judge fog against silhouettes at several depths with the light off. Check the opening and the foreground separately. BO3's `sunintensityscale` is a boost in stops, and strong shafts can erase cliff detail while leaving the reverse view dark.
- For a diffuse fog test, enable probe lookup and set `volumetric` on the reflection probes. BO3 discarded `volume_litfog` with both sun and local lights off. Keep the sun channel active at −14 stops to make its contribution negligible.
