# Desert Strike Saturn

**The Signal Run** is an isometric army-builder for Sega Saturn. Three fleets follow a broken transmission across the frontier. Command a survey expedition, a fractured imperial court, or a migrating brood; buy a formation, fight for the midfield relay, and decide whether the next jump is a story operation or a side contract.

## Play

Run `play.cmd` from the repository on Windows, or run `build.cmd` and open `build/game.cue` in your Saturn emulator. The CUE describes a mixed-mode disc. Keep the ISO and the six numbered WAV tracks beside it. Opening the ISO alone omits the soundtrack.

Press **Start** at the title. **Left/Right** selects a fleet, **Up/Down** switches Campaign / Free Skirmish, **X** toggles that faction's guidance, and **C** restores the last battle checkpoint. In skirmish, shoulders choose the theater; every chassis and kit is available. In campaign, **Start** opens the navigation chart.

| Fleet and campaign | Chassis and counters |
| --- | --- |
| Meridian Union — *The Last Mile* | Survey Kites double-tap light targets. Anchor Rig plating blunts incoming volleys. Long-range Horizon Arrays add siege damage. Optional Interceptors punish shields. |
| Aurelian Court — *The Broken Diadem* | Halo Guards absorb opening fire. Vesper Harps arc through a packed line. Crown Lances charge every third volley. Optional Vanguards trade hull and firing speed for a stronger opening shield. |
| Marrow Choir — *A Voice for the Deep* | Tick Twins put two bodies in one cell. Briar Eels regenerate. Blister Pods trade themselves for a blast. Optional Rippers trade speed for extra damage against Anchor Rigs. |

On the chart, **Left/Right** scans five destinations; **Up/Down** jumps between a story branch and a side contract. **A** plots a course. **Start** skips the approach. At arrival read the objective; **C** opens field instruction while guidance is on. **A** deploys; **B** returns to orbit without starting a battle.

Each fleet starts with one chassis. Break a sentry to license the second, breach a battery to license the third, then destroy the final core. Between chapters you can hold a core for three waves or take a battery before wave five ends. The first optional contract licenses kits for the first two chassis; the second licenses the third kit. Neither is required to finish the story. Victories and guidance preferences save automatically. The first final victory silences that fleet's guidance; **X** can turn it back on.

| Midfield | Tactical effect between the two bases |
| --- | --- |
| Copper Mesa | The north berm reduces ranged unit damage. |
| The Gilded Vault | Induction coils down the middle shorten attack cooldowns. |
| Suture Fen | The southern shoals slow the second and third chassis of each faction. |

The amber transponder in each zone is neutral at the start of every wave. Hold it uncontested for a net 30 ticks to bank **2 requisition**; teal or red marks the winner. In skirmish, exhausted waves from wave 12 onward also drain both cores by 2, so even a mirror stalemate ends.

## Command bar

| Control | Action |
| --- | --- |
| D-pad | Choose a deployment cell |
| B | Cycle licensed chassis and show their ability |
| A | Recruit at the selected cell |
| C | Open the armory. Left/Right browses chassis; Up/Down switches standard/specialist. A equips for the next purchase; B leaves that selection unchanged. X immediately refits the occupied cursor cell for 2 labor plus any increase in chassis cost. |
| Z | Pick up an occupied cell; move the cursor and press Z again to drop or swap. Moving is free. |
| X | Open Base Works during deployment |
| L / R | Tap through home, midfield and enemy views, or hold to sweep to the far end |
| Start | Deploy, or pause a wave in progress |
| Y | Open the command menu, including save and load |

The portrait identifies the selected unit. The radar shows both armies, the two command cores and the current camera view. The camera follows the engagement automatically until you take control with a shoulder button. Each new wave re-enables tracking.

Each side opens with a 16-requisition budget and two pre-purchased formations. The timed breach contract adds a 12-requisition offensive reserve. A formation returns every wave. Clearing a wave pays 6 requisition plus 2 per **Requisition Relay** level. The relay costs 6, 9 and 12 to upgrade.

The **outer sentry** and **inner battery** fire independently. Surviving attackers strike the outer defense, then the inner defense, then the core. A siege strike expends that unit for the wave. Structure damage persists. Upgrading a defense increases its firepower and restores its health. Destroying a sentry pays the attacker 4, 6 or 8 requisition according to level. A battery pays 6, 8 or 10. Both cores start with 24 health.

## Checkpoints

Use **Y**, then **Save checkpoint**, during deployment or a battle. **Load checkpoint** restores the mission, locale, licenses, formation and live wave, including relay capture. Battle and pilot log each alternate between two checksummed internal backup-memory records. Loading an older battle does not rewind campaign progress. Prototype v1 raw-match checkpoints are incompatible with the new vehicle layout and are ignored; they are not deleted on boot. Back up old records before saving a new battle.

## Graphics and audio

VDP1 draws the turning ships, directional combatants, textured basin, relay beacon and particles. The Meridian machines use original orthographic models with four animated poses and packed 4-bit turning banks. VDP2 scrolls the landscape independently and composites the command display above it. The art recipes are `tools/meridian_art.py`, `tools/sector_art.py`, `tools/field_ground.py` and `tools/biome_props.py`. The cover source illustration and `tools/signal_title.py` typography/repack recipe are retained; the illustration uses locally run [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) (Apache-2.0 model). Normal builds need no Python media stack, model or network.

Short original interface, engine and weapon sounds play on SCSP voices beneath the six stereo 44.1 kHz CD audio tracks.

| Track | Cue | Arrangement |
| --- | --- | --- |
| 02 | Last Light | Title and chart, with brass, electric guitar and breakbeat drums |
| 03 | Copperline | Union theme with twang guitar, banjo and alternating bass |
| 04 | Procession | Court theme with harp, vibraphone and choir |
| 05 | The Marrow | Choir theme with clipped percussion and syncopated synth bass |
| 06 | Standard Raised | Victory fanfare |
| 07 | The Long Dark | Defeat lament |

The shipped WAVs are ready to play. The optional score generator in `tools/score.py` uses FluidSynth and S. Christian Collins's GeneralUser GS instruments for offline rendering. [GeneralUser GS](https://www.schristiancollins.com/generaluser.php)

## Build

Keep the repository in `Homebrew/Projects`, the SH-COFF compiler and SGL libraries in `Homebrew/Compiler`, and Mednafen in `Homebrew/Emulators/mednafen`. Normal builds use the checked-in art and audio. The optional packing and composition scripts are under `tools`. The SGL work-area configuration originates in the local Blank SGL sample.

`dev.cmd test` exercises faction progression, real-resource winning routes with and without the bonus contracts, terrain and relay rules, refit/swap, deterministic continuation, dense late skirmishes and 180 seeded single-wave pairings. `dev.cmd build` checks the Saturn image, program memory, packed art/VDP1 bounds and mixed-mode disc.

Without the local QA harness, use `build.cmd`. From an MSVC developer prompt in `build\`, run `cl /nologo /O2 /std:c11 ..\battle.c ..\campaign.c ..\tests\logbook.c ..\tests\match.c /Fe:match-test.exe`, then `match-test.exe`.

## Run a development goal
Open `team.cmd`, type **`/goal`**, press Enter, and enter your objective. GPT-6.2 Astra directs the game, delegates to the project team and verifies playable milestones until the goal is met or it needs a specific human decision or hardware check. To start directly from a shell, use `team.cmd --goal "your objective"`.