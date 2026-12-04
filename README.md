# SAN FRANCISCO Shoreline

One shoreline, three eras, and the water that connects them.

SAN FRANCISCO Shoreline is a world built in NVIDIA Omniverse that visits the same stretch of San Francisco's waterfront three times: as a natural shoreline before anyone measured the water, as the waterfront we know today, and as an imagined future where the city has been rebuilt to live with a rising sea. In the Present and Future scenes the height of the water comes from real data, so the data does not just sit on a screen. It moves the world.

Final project for DSC 553: Designing Digital Worlds, December 2026. Designed and built by Anwesha Das.

## The three eras

**Past: a living shoreline.** Water moves around rocks and a vegetated island. Swans sit in the foreground, birds cross the sky, and a slow, wide bank of fog drifts along the distant mountains under a warm sunrise. There are no buildings and no instruments, because this is the time before measurement. The San Francisco Peninsula is the ancestral homeland of the Ramaytush Ohlone; this scene is an artistic interpretation of a natural shoreline, not a reconstruction of their communities.

**Present: a city beside the water.** The Golden Gate Bridge, the skyline, a promenade with people, and a sailboat crossing the bay. A floating monitor and a digital glass wall show the 2026 water level month by month, and the bay rises and falls with the same numbers.

**Future: a waterfront designed for change.** The water is higher and the waterfront has been rebuilt around it. A Sea Level Lab sits on raised platforms where researchers, a humanoid robot and drones track the sea. As the years count up from 2030 to 2100, the water climbs and the platforms lift with it.

## How the data drives the scenes

**Present**
- Data: monthly mean water level for San Francisco, January to November 2026 (NOAA Tides and Currents, station 9414290)
- File: `SanFranciscoShorelinr_FinalUSDSubmission_DasAnwesha/SanFrancisco_Present/data/San_Francisco_water_levels_2026_monthly.csv`
- A Python script reads the CSV and sets the water height for each month, 1 cm of data to 1 cm in the scene. The monitor graph follows the same values.

**Future**
- Data: projected sea level rise for San Francisco by decade, Intermediate-High scenario (California Coastal Commission, 2024 Sea Level Rise Policy Guidance)
- File: `SanFranciscoShorelinr_FinalUSDSubmission_DasAnwesha/Scene3_SanFrancisco_Shoreline_Future/data/san_francisco_future_sea_level_scenarios.csv`
- Each decade is converted to rise since 2030 and plays over 160 frames. The water climbs about 134 cm by 2100, the year counter and gauge count up, and the platforms lift with the water.

Both scenes are visual interpretations of the data. They are not tide simulations or flood forecasts.

## The idea behind it

The project takes its starting point from Jean Baudrillard's Simulacra and Simulation and his idea that the map can come before the territory. In the Present, the display follows the water: the bay was measured and the monitor reports it. In the Future, the water follows the display. Nobody has measured 2100, yet the water rises because a scenario says it will, and the platforms are built around that number. The model stops describing the sea and starts moving it.

## Behaviors

- Moving water in every era, with data-driven height in the Present and Future
- Future platforms that lift with the projected water level
- PhysX on the sailboat
- Fog made with Omniverse Flow, kept slow and wide along the far shore
- Animated swans, gulls, people, a research robot and drones

## Repository contents

```
README.md
.gitignore
.gitattributes
SanFranciscoShorelinr_FinalUSDSubmission_DasAnwesha/
    SanFrancisco_Past/
        SanFrancisco_Past.usd            Past scene
        animations/  assets/  layer/  plugins/
        scripts/                         Python scripts for water, fog, sky, swans and birds

    SanFrancisco_Present/
        SanFrancisco_Present.usd         Present scene
        data/                            2026 monthly NOAA water level CSV
        animations/  assets/  layers/  plugins/
        scripts/                         Python scripts for the waterfront, boat, gulls, people,
                                         fog and the data-driven water and monitor

    Scene3_SanFrancisco_Shoreline_Future/
        SanFrancisco_FutureWaterFront_2030_2100.usd    Future scene (stored with Git LFS)
        data/                            Sea level rise scenario CSV
        animations/  assets/  layers/  plugins/
        scripts/                         Python scripts for the lab, platforms, robot, drones,
                                         displays and the data-driven water
```

The rendered image sequences and the final 1-minute video (1920x1080) are not in this repository because they are too large for GitHub.

## Opening the project

1. Install NVIDIA Omniverse USD Composer (or another Kit-based Omniverse app).
2. Download or clone the whole repository (install Git LFS first if you clone from the command line, so the Future scene downloads in full). Keep each era's folder together, since the scenes reference their own assets, layers and animations by relative path.
3. Open the `.usd` file for the era you want to see, give the assets a moment to load, and press Play on the timeline to run the animation and data-driven behaviors.

The scenes are large, so allow some time for the download and for the first load in Omniverse.

## Credits

Concept, story, scene layout, cameras, animation, lighting, rendering and video by Anwesha Das. The Golden Gate Bridge, city skyline, sailboat, seagulls, Sea Level Lab, humanoid robot, drones, displays and the data-to-scene scripts were built by Anwesha Das with Python scripts written with Codex.

Other models (terrain, rocks, vegetation, paving, city buildings and lifts): Sketchfab.

Data: NOAA Tides and Currents, station 9414290; California Coastal Commission, 2024 Sea Level Rise Policy Guidance.

Tools: NVIDIA Omniverse USD Composer, PhysX, Omniverse Flow, Python and OpenUSD, Adobe Premiere Pro. Writing and coding assistance from ChatGPT.

Inspiration: Jean Baudrillard, Simulacra and Simulation; San Francisco Waterfront Resilience Program.
