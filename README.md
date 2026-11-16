# Desert Strike Saturn

A single-player Sega Saturn auto-battler on one wide isometric desert battlefield. Build a persistent formation on the teal side. Each wave, vehicles turn toward the nearest enemy, close the distance across the field and fire when in range. Survivors advance on the opposing headquarters. Both headquarters start with 12 health.

## Play on Windows

Run `play.cmd` in this folder to build and launch in Mednafen. To build only, run `build.cmd`. Keep the generated `build/game.cue` and `build/game.iso` together.

The scripts expect this repository under `Homebrew/Projects`, the SH-COFF compiler and SGL libraries under `Homebrew/Compiler`, and the configured emulator at `Homebrew/Emulators/mednafen/mednafen.exe`. The SGL work-area layout comes from the adjacent Blank SGL sample.

## Formation controls

| Control | Action |
| --- | --- |
| Left / Right | Move the cursor back toward your HQ or forward toward the enemy |
| Up / Down | Move the cursor across the width of the field |
| B | Switch between Scout (2 supply) and Heavy (4 supply) |
| A | Buy a unit at the highlighted position |
| Start | Deploy, or restart after the match |

The 4-by-5 deployment grid gives you 20 starting positions. An amber cursor marks an occupied position. Units return to their chosen spots at full strength each wave. Scouts close distance quickly. Heavies are slower, tougher and have longer range. Clearing a wave earns 4 supply and lets the opponent reinforce.

## Rendering

The renderer projects the battlefield onto two diagonal screen axes. At boot it builds six transparent sprite slices for each chassis, faction and facing. VDP1 stacks the slices above a ground shadow and draws vehicles in depth order as they move and turn.
