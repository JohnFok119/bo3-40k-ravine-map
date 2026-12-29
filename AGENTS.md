# The Cut

- During authorized local mod tests, handle launching and stopping BO3 through Steam. Check game state before deploying and keep unrelated Steam processes running.
- Run BO3's map compiler from the tools `bin` directory so it finds the navigation settings. Check for a nonempty ground navmesh even on exit code zero.
- For rigid environment models, Treyarch's `LOD0` bullet collision option stores `High` in the GDT. Literal `LOD0` produced fallback models in a fastfile. Check the linked XModels and bullet report.
- The Cut is an open ravine at night. Treat “needs a flashlight” as a darkness target only. Any future flashlight should follow the player. Keep the foreground near black, with distant yellow-green backlight and open sky between towering cliffs. Avoid overhead spotlights. Keep the broken pulley out of the map. Judge the silhouette from player height in BO3.
- Cover the playable area with a `volume_worldfog` brush and assign the fog asset to its active lighting states. Setting `fsi` on worldspawn alone left the ravine clear in BO3.
