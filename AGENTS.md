# The Cut

- During authorized local mod tests, handle launching and stopping BO3 through Steam. Check game state before deploying and keep unrelated Steam processes running.
- Run BO3's map compiler from the tools `bin` directory so it finds the navigation settings. Check for a nonempty ground navmesh even on exit code zero.
- For rigid environment models, Treyarch's `LOD0` bullet collision option stores `High` in the GDT. Literal `LOD0` produced fallback models in a fastfile. Check the linked XModels and bullet report.
- The Cut is an open ravine at night. Keep the foreground near black with the flashlight off, with distant yellow-green backlight and open sky between towering cliffs. The flashlight follows player aim. Keep overhead spotlights and the broken pulley out of the map. Judge the silhouette from player height in BO3.
- Keep fog `basedist` at zero to avoid a clear ring around the player. Keep the nearby haze thin and dim in every direction. Concentrate the yellow-green glow in the distance. Compare foreground shadows with the march reference and verify full turns with the flashlight off and on.
- Cover the playable area with a `volume_worldfog` brush and assign the fog asset to its active lighting states. Setting `fsi` on worldspawn alone left the ravine clear in BO3.
