# Desert Strike Saturn — The Signal Run

Run `play.cmd`, or open **`build/game.cue`** with its ISO and six audio tracks alongside it. Start → choose fleet → Start opens the star chart. Up/Down in fleet selection switches to a fully unlocked skirmish. The [README](README.md) covers field controls, counters, licenses and checkpoint compatibility.

## Playable state

- Meridian survey crews, Aurelian exiles and the Marrow migration each have a three-chapter campaign and two optional contracts. The five destinations are connected by actual ship flights. The three campaigns rotate theaters and defenders independently.
- Each campaign begins with one chassis. Chapters license the next two; optional hold/breach contracts unlock three specialized kits. Refit an existing formation, move it for free or swap two cells. Faction help can be silenced or restored; the first final victory mutes that faction alone.
- The north Mesa berm protects against ranged damage, the Vault midline accelerates volleys, and Fen shoals slow heavy frames. An uncontested neutral transponder banks two requisition. The fallback skirmish drain ends late stalemates.
- VDP1 draws textured lofted ships, eight-bearing Meridian combatants, terraced ground, six biome props, particles and the relay. VDP2 carries the scrolling vista and cockpit bitmap. New cover illustration, meshes and art recipes are in `assets/` and `tools/`. The six existing CD tracks are retained; four SCSP slots play interface and combat one-shots.
- Campaign and battle state use independent two-generation backup journals. A battle restore cannot roll back the pilot log. Match v2 includes kit, mission and relay state; old v1 battle files are rejected, not silently reinterpreted or erased at boot.

## Evidence

- `build/qa/20261124-032136-406735-native-test.log`: all **24** scripted operations won across three factions, with and without side contracts. Includes dense late mirrors, deterministic continuation and terrain/economy assertions. These are legal solutions, not human win rates.
- `build/qa/emulator/20261124-031939-873/`: fresh pilot, ordinary controller inputs, all five Meridian operations. `r0-n1-specialist.png` shows the earned Bulwark. `r0-n2-w5.png`, `all-ports-cleared.png` and `postgame-guidance.png` show victory, all five clear marks and guidance off.
- `build/qa/emulator/20261124-032535-386/`: mixed-mode boot, guidance toggle, manual, locked kit, relocation, two saves, live restore, first victory and chapter-two selection. `build/qa/emulator/20261124-032706-939/`: real Choir refit in Vault skirmish, debit, cancel versus equip, all three registry hulls across the two runs.
- `build/qa/emulator/20261124-031534-090/` and `20261124-031554-275/` (same parent): separate cold boots from copies with the newer **battle** or **pilot** checksum damaged. The former restored the earlier deployment but retained chapter two; the latter selected chapter one but restored the live wave. Neither test touched player data.
- `build/qa/build.json`: final SH-2 image end `0x060AC704`, **80,124 bytes** below SGL work RAM. Twelve packed assets, nine VDP1 ranges and all six CD tracks passed. Repeat the build and native checks with `dev.cmd build` / `dev.cmd test`.
- `build/qa/emulator/20261124-033143-068/fx-correlation.json`: the shipping executable on a control disc with silent CD tracks. All eight SCSP cues matched their source waveforms (peak correlations **0.759–0.998**). This exposed a slot reuse bug: natural sample end needed an explicit key-off before retrigger.
- `build/qa/emulator/20261124-033305-872/display.mov`: the real mixed-mode CUE restored a 40-versus-40 wave-12 Choir fixture. The recording shows the fleet-to-field cut without a stale ship over the fight. `formation-cadence.json` counts 89 presentations with at least 40 changed native team-marker pixels in 2.61 emulated seconds; it is not an engine or hardware FPS benchmark.
- `build/Desert-Strike-The-Signal-Run.zip`: eight CRC-checked entries. The extracted `game.cue` booted, refitted a Briar Eel and fought in the Vault (`build/qa/emulator/20261124-033546-065/`). Its recording matched both the title and Choir CD tracks (0.972 and 0.989 correlation). `build/qa/signal-run-release.png` is the scene sheet.

## Remaining gates

Physical Saturn boot, dense-fight frame pacing, controller/CRT readability, CD looping, backup-memory low-space behavior and power-cycle retention are **not verified**. For playtest, compare an early recruitment push with early income investment; check that players can identify sides during a mirror clash and discover the first optional kit unaided. No player-balance or listening sign-off is implied by scripted wins or recorded waveforms.
