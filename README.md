# Sakura #86 for Assetto Corsa

The University of Washington solar car, drivable in Assetto Corsa. It was built so the team's drivers can practice before they get in the real one.

The driver is a husky. He has not passed any tests.

![Sakura in Assetto Corsa](media/screenshots/hero.jpg)

**[Watch the trailer](media/sakura_trailer.mp4)** · [vertical version](media/sakura_reel_vertical.mp4)

## What works

- **Three wheels.** Two steered wheels in front, one driven wheel at the back, with dimensions taken from the team's CAD.
- **Hub motor.** Torque and power follow the Mitsuba M2096-D3 manual, with the battery current limit from the electrical design report.
- **Regen on the clutch pedal.** Pedal up means no regen, pedal down means full regen. You can also bind a button to 50 % regen. The brake lights come on whenever regen is active.
- **Live wheel display.** Speed, pack power, battery current, regen and gear.
- **Backup camera.** The monitor beside the wheel shows what is behind you. There are no mirrors.
- **Lap energy scoring.** The Sakura Energy app shows Wh used, Wh recovered and Wh/km, and saves each lap to `Documents/Assetto Corsa/out/sakura_energy.csv`.
- **Animated driver.** Gloved paws follow the steering wheel. From the cockpit you see only the arms.

| | |
|---|---|
| ![Cockpit](media/screenshots/cockpit.jpg) | ![The driver](media/screenshots/husky.jpg) |
| ![Nordschleife](media/screenshots/nordschleife.jpg) | ![Ozarks](media/screenshots/ozarks.jpg) |

## Liveries

![All five liveries on track](media/screenshots/grid.jpg)

| | |
|---|---|
| ![2026 Release](media/screenshots/livery_2026_release.jpg) **2026 Release**, the real car | ![Husky Purple](media/screenshots/livery_purple_gold.jpg) **Husky Purple** |
| ![Gold Rush](media/screenshots/livery_gold.jpg) **Gold Rush** | ![Crimson Bloom](media/screenshots/livery_white_red.jpg) **Crimson Bloom** |
| ![Midnight Sakura](media/screenshots/livery_black.jpg) **Midnight Sakura** | |

## Install

You need Assetto Corsa on PC and [Custom Shaders Patch](https://acstuff.club/patch/). The motor, regen, display and backup camera do not work without it.

1. Download `sakura-assetto-corsa-v1.0.zip` from this repository's **Releases** page. The green **Code** button only gives you the source, not the car.
2. Close the game.
3. Open your Assetto Corsa folder. In Steam, right-click the game, then **Manage > Browse local files**.
4. Drag the `content` and `apps` folders from the zip into it. If Windows asks to merge folders, say yes.

You should now have:

```
assettocorsa/
  content/cars/uw_sakura_2026/            the car you drive
  content/cars/uw_sakura_2026_ai/         the car for computer opponents
  content/driver/uw_sakura_driver.kn5     the husky
  apps/lua/SakuraEnergy/                  energy app
```

If something is off:

| Problem | Fix |
|---|---|
| The car does not move | Shift into 1st. If it still does not move, check that Custom Shaders Patch is installed and active |
| The wheel display or backup camera is blank | Same: Custom Shaders Patch is missing or switched off |
| Nobody is in the driver's seat | `uw_sakura_driver.kn5` is not in `content/driver/` |

To uninstall, delete the four items above.

## Drive

1. Pick **UW Solar Sakura #86** and any track.
2. Shift into **1st**. There is only one forward gear; the others are neutral and reverse.
3. Go. It is a solar car, so be patient.

| Control | Does |
|---|---|
| Throttle | Motor |
| Brake | Friction brakes |
| Clutch pedal | Regen, 0 to 100 % (wheel and pedals only) |
| `Regen 50%` button | Fixed 50 % regen. Bind it in the Sakura Energy app |

On a keyboard or gamepad the clutch does nothing, so use the button for regen.

## Race other Sakuras

Choose **UW Solar Sakura #86 (AI opponent)** for the opponents and give each one a different livery. Drive the normal **UW Solar Sakura #86** yourself.

There are two cars because the game's AI judges cornering speed from the width of the axles. With the real single rear wheel it crawls around every bend at 26 km/h. The opponent version has a wider rear axle in the physics only, so it races at a sensible pace and looks the same.

## How accurate is it?

| From team data | Estimated |
|---|---|
| Body shape, wheelbase, track width, steering ratio | Spring and damper rates |
| Motor curve, battery current limit | Tyre grip and rolling resistance |
| Component masses (288 kg with driver) | Where some of the smaller parts sit |

The solar array is only visual. Sunlight does not charge the battery.

Treat it as practice for lines, regen timing and visibility, not as proof of how the real car behaves at the limit.

## Build it from source

The scripts in `build/` turn CAD into the finished car. The CAD itself is not in this repository. Python 3.14 on Windows:

```
pip install -r build/requirements.txt
```

| Script | Makes |
|---|---|
| `cad/` | Meshes from the STEP files |
| `make_model.py`, `livery.py` | Car model and livery |
| `make_liveries.py` | The four extra liveries |
| `make_driver.py` | Husky, seating pose and steering animation |
| `make_data.py` | Physics. Estimates are marked `ESTIMATE` |
| `make_sound.py` | Motor and road sounds |
| `install.py` | Copies everything into the game |
| `make_package.py` | The zip for the Releases page |
| `test_script.py`, `test_display.py` | Tests for regen, energy use and the display |

`media/tools/` holds the scripts that filmed and edited the trailer.

## Credits

Made by the UW Solar Vehicle Team. Assetto Corsa is by Kunos Simulazioni. This is an unofficial mod and is not affiliated with Kunos, Custom Shaders Patch, any track or any car maker shown.

Sponsor logos and University of Washington marks belong to their owners.

The driver model and the tyre and wind sounds are derived from files that ship with Assetto Corsa. They belong to Kunos and are not covered by any licence in this repository.

Trailer music is original. Its melody is "Sakura Sakura", a traditional Japanese song.
