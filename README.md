# Desert Strike Saturn

A single-player Sega Saturn auto-battler. Reinforce three desert lanes between waves. Vehicles advance and fight automatically. A vehicle that reaches the opposite end deals damage to the enemy HQ. Both headquarters start with 12 health.

## Play on Windows

Run `play.cmd` in this folder to build and launch in Mednafen. To build only, run `build.cmd`. The disc image is `build/game.cue` with its companion `game.iso`. Keep both files together.

The scripts expect this repository under `Homebrew/Projects`, the SH-COFF compiler and SGL libraries under `Homebrew/Compiler`, and the configured emulator at `Homebrew/Emulators/mednafen/mednafen.exe`. The SGL work-area layout comes from the adjacent Blank SGL sample. The shared compiler, boot binary, firmware and emulator are external to the repository.

## Saturn controller

| Control | Action |
| --- | --- |
| Up / Down | Select a lane (bright marker on the left) |
| Left / Right | Switch between Scout and Heavy |
| A | Buy a permanent slot in the selected lane |
| Start | Deploy the wave, or restart after the match |

Scouts cost 2 supply and move quickly. Heavies cost 4, have thicker armor, and fire farther. Each lane holds four vehicles per side. Your roster returns at full strength each wave. You earn 4 supply after a wave and the opponent reinforces one lane. The teal vehicles are yours.

## Rendering

The renderer builds four transparent RGB sprite slices for each chassis and faction at boot. VDP1 draws the treads, lower hull, upper hull and turret with a two-pixel vertical offset per layer. Each opposing vehicle mirrors the same slice geometry.
