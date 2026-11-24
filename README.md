# Desert Strike Saturn

A single-lane isometric auto-battler for the Sega Saturn. Assemble a formation, invest in your frontier base, and break through the opposing sentry and battery to destroy the command core.

## Play

Run `play.cmd` from the repository on Windows, or run `build.cmd` and open `build/game.cue` in your Saturn emulator. The CUE describes a mixed-mode disc. Keep the ISO and the six numbered WAV tracks beside it. Opening the ISO alone omits the soundtrack.

Press **Start** at the title. On the operation chart, **Up/Down** selects the theater or your faction, **Left/Right** changes the selection, and **Start** enters the theater. **C** resumes a checkpoint.

| Theater | Defender | Forces |
| --- | --- | --- |
| Copper Mesa | Sundown Union | Mounted Spur Riders fire paired shots, Tin Mules absorb damage, and Rail Hounds deliver long-range siege fire. |
| The Gilded Vault | Aurelian Court | Halo Guards enter with shields, Vesper Harps arc through clustered enemies, and Crown Lances overcharge every third volley. |
| Suture Fen | Marrow Choir | Tick Twins hatch two bodies per cell, Briar Eels regenerate, and Blister Pods sacrifice themselves in an area burst. |

You can command any faction in any theater. Teal ground marks identify allies and red marks identify enemies, including in mirror matches.

## Command bar

| Control | Action |
| --- | --- |
| D-pad | Choose a deployment cell |
| B | Cycle the three unit types and inspect their abilities |
| A | Recruit at the selected cell |
| X | Open Base Works during deployment |
| L / R | Tap through home, midfield and enemy views, or hold to sweep to the far end |
| Start | Deploy, or pause a wave in progress |
| Y | Open the command menu, including save and load |

The portrait identifies the selected unit. The radar shows both armies, the two command cores and the current camera view. The camera follows the engagement automatically until you take control with a shoulder button. Each new wave re-enables tracking.

Each faction starts with a 16-requisition budget and two pre-purchased formations. A formation returns every wave. Clearing a wave pays 6 requisition plus 2 per **Requisition Relay** level. The relay costs 6, 9 and 12 to upgrade.

The **outer sentry** and **inner battery** fire independently. Surviving attackers strike the outer defense, then the inner defense, then the core. A siege strike expends that unit for the wave. Structure damage persists. Upgrading a defense increases its firepower and restores its health. Destroying a sentry pays the attacker 4, 6 or 8 requisition according to level. A battery pays 6, 8 or 10. Both cores start with 24 health.

## Checkpoints

Use **Y**, then **Save checkpoint**, during deployment or a battle. **Load checkpoint** restores the locale, factions, formation, live units, positions, attack timers, defenses and treasury. The game uses the Saturn's internal backup memory and alternates two checksummed records. If a newer record fails verification, the game can still load the previous valid one.

## Graphics and audio

VDP1 renders the nine combatants as individual illustrated sprites. Each has a ready pose, two movement frames and an attack frame. VDP1 also draws the faction buildings, textured battlefield, weapon beams, impact flashes, growing explosions, debris and smoke. VDP2 composites the landscape with a separate command display containing the custom pixel alphabet, portrait, radar and command keys.

The original score plays from stereo 44.1 kHz CD audio tracks.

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

The portable simulation checks in `tests/match.c` link directly with `battle.c`. They exercise recruitment, income, both defense tiers, attacker bounties, HQ destruction and deterministic mid-wave continuation, then compare 180 seeded equal-budget skirmishes.

## Run a development goal
Open `team.cmd`, type **`/goal`**, press Enter, and enter your objective. GPT-6.2 Astra directs the game, delegates to the project team and verifies playable milestones until the goal is met or it needs a specific human decision or hardware check. To start directly from a shell, use `team.cmd --goal "your objective"`.