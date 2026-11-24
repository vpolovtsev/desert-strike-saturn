# Desert Strike Saturn

**The Signal Run: Black Iris** is an isometric army-builder for Sega Saturn. Three fleets trace a broken transmission across eight destinations. The second act opens beyond the original command core: hold a pair of uplinks, escort a relief convoy through a siege corridor, then take a pulse flagship apart before its next broadside.

## Play

Run `play.cmd` from the repository on Windows, or extract `build/Desert-Strike-Black-Iris-Flightdeck.zip` and open **`game.cue`** in a Saturn emulator. Keep the ISO and **seven** numbered WAVs alongside it. Opening the ISO alone omits the soundtrack.

Press **Start** at the title. **Left/Right** selects a fleet, **Up/Down** switches Campaign / Free Skirmish, **X** toggles that faction's guidance, and **C** restores the last battle checkpoint. In skirmish, shoulders choose the theater; every chassis and kit is available. In campaign, **Start** opens the navigation chart.

**Z** in the fleet registry opens Flight Theatre. Every fleet can replay its carrier launch; completing its campaign adds the Black Iris escape. **Start** skips each shot independently.

| Fleet and campaign | Chassis and counters |
| --- | --- |
| Meridian Union — *The Last Mile* | Survey Kites double-tap light targets. Anchor Rigs screen the long-range Horizon Array. **Patchwing** repairs the most damaged nearby ally when it fires; **Beacon Ram** builds siege power with successive volleys. |
| Aurelian Court — *The Broken Diadem* | Halo Guards absorb the opening barrage. Vesper Harps arc into packed formations; Crown Lances charge every third volley. **Chime Warden** renews nearby shields; **Prism Fang** punishes shields and plating. |
| Marrow Choir — *A Voice for the Deep* | Tick Twins put two bodies in one cell. Briar Eels regenerate; Blister Pods trade themselves for a blast. **Nurse Moth** restores nearby wounded brood on attack; **Rift Stag** charges every third strike. |

On the chart, **Left/Right** scans eight destinations; **Up/Down** jumps across a branch. **A** plots a course. **Start** skips the approach. At arrival **C** opens field instruction while guidance is on. **A** deploys; **B** returns to orbit.

Each campaign has **five story operations and three optional contracts**. Break the sentry and battery to license your second and third chassis. Taking the Act I core opens the second sector and the support chassis. Secure two uplinks across waves, or destroy the enemy core, to license the assault chassis. In the finale the midfield grid warns before each 240-tick pulse: units of either side still inside the band take 3 damage before shields. Get fast attackers through it or line up ranged volleys outside it.

Optional contracts unlock the five specialist kits: hold for three waves (first two kits), breach a battery by wave five (third kit), or land three siege hits by wave five (support and assault kits). None is required to win. Victories and per-fleet guidance preferences save automatically. First victory over **Black Iris** mutes only that fleet; **X** can restore instruction, even after completion.

| Midfield | Tactical effect between the two bases |
| --- | --- |
| Copper Mesa | The north berm reduces ranged unit damage. |
| The Gilded Vault | Induction coils down the middle shorten attack cooldowns. |
| Suture Fen | The southern shoals slow all chassis except the first in each roster. |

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

**Hull Mesh** and **Fire Control** are fleet-wide purchases for the current operation, not permanent campaign bonuses. Each has two ranks costing 6 then 10 requisition. Mesh adds 2 hull per unit per rank. Fire Control shortens each attack cycle by 2 ticks per rank (minimum 6). The armory shows the adjusted hull and firing cycle. Spending early on a doctrine means fewer bodies at the relay.

The **outer sentry** and **inner battery** fire independently. Attackers strike the outer defense, then the inner defense, then the core. A siege strike expends that unit for the wave. Structure damage persists. Upgrading a defense increases firepower and restores health. Destroying a sentry pays 4, 6 or 8 requisition according to level; a battery pays 6, 8 or 10. Standard cores start at 24 health; the Iris flagship starts at 48.

## Checkpoints

Use **Y → Save checkpoint** during deployment or battle. **Load checkpoint** restores the live formation, relay, doctrines and mission counters. Battle and pilot log use separate two-generation journals: restoring a battle does not rewind campaign progress. Signal Run v2 battles and v1 pilot logs load directly; new writes use battle v3 and pilot v2. Returning five-clear pilots keep their clears, kits and guidance preference and can immediately fly Act II. The older prototype v1 *battle* layout remains incompatible and is ignored, not erased at boot.

## Graphics and audio

VDP1 draws the perspective carrier fly-through, breaking Iris rings and three faction hulls as real-time textured polygons. VDP2 supplies original orbital plates. On the ground all 15 chassis have **eight primary poses** packed to four bits per pixel; the first three Meridian machines also retain four-pose directional banks. The three shore installations are a wind survey station, an orrery and a spore nursery. The radar updates changed pixels rather than repainting the full display. The armory uses the actual combat palette and poses, not separate illustrations.

The registry shows each flagship turning in its home berth: the Union's industrial drydock, the Court's stained-glass observatory and the Choir's luminous seed vault. Hulls use native VDP1 Gouraud lighting and textured bevels. The launch camera banks past inspection galleries and lit deck rails; the Iris breaks into engraved, independently turning segments. Atmospheric sprites drift at different speeds behind the battlefield even when the camera is stationary.

The interface follows the commanded fleet, not the theater. Survey brass, Court gilt and Choir shellwork frame the same controls. Original proportional mixed-case text, separate display capitals and right-aligned tabular figures replace the fixed character grid.

Art recipes live under `tools/`: `portrait_ports.py`, `sky_objects.py`, `shipyard_materials.py`, `wing_art.py`, `second_signal_models.py`, `meridian_art.py`, `landmarks.py`, `orbital_art.py`, `sector_art.py`, `field_ground.py` and `biome_props.py`. `plate_codec.py` and `installation_spans.py` pack the native images losslessly. The cover illustration and `tools/signal_title.py` typography recipe are retained; the illustration uses locally run [Z-Image-Turbo](https://huggingface.co/Tongyi-MAI/Z-Image-Turbo) (Apache-2.0 model). Normal builds use checked-in media and require no models or network.

Original interface and weapon sounds play on SCSP voices beneath seven stereo 44.1 kHz CD tracks.

| Track | Cue | Arrangement |
| --- | --- | --- |
| 02 | Last Light | Title and chart, with brass, electric guitar and breakbeat drums |
| 03 | Copperline | Union theme with twang guitar, banjo and alternating bass |
| 04 | Procession | Court theme with harp, vibraphone and choir |
| 05 | The Marrow | Choir theme with clipped percussion and syncopated synth bass |
| 06 | Standard Raised | Victory fanfare |
| 07 | The Long Dark | Defeat lament |
| 08 | Event Horizon | Black Iris flagship: a 16-bar D Phrygian loop for pulse bass, glass bells and synthesized voices |

The first six cues were composed with `tools/score.py`, FluidSynth and S. Christian Collins's [GeneralUser GS](https://www.schristiancollins.com/generaluser.php) instruments. `tools/iris_score.py` renders the new track from oscillators without external samples.

## Build

Keep the repository in `Homebrew/Projects`, the SH-COFF compiler and SGL libraries in `Homebrew/Compiler`, and Mednafen in `Homebrew/Emulators/mednafen`. Normal builds use the checked-in art and audio. The optional packing and composition scripts are under `tools`. The SGL work-area configuration originates in the local Blank SGL sample.

`dev.cmd test` exercises faction progression, real-resource winning routes with and without the bonus contracts, terrain and relay rules, refit/swap, deterministic continuation, dense late skirmishes and 180 seeded single-wave pairings. `dev.cmd build` checks the Saturn image, program memory, packed art/VDP1 bounds and mixed-mode disc.

Without the local QA harness, use `build.cmd`. From an MSVC developer prompt in `build\`, run `cl /nologo /O2 /std:c11 ..\battle.c ..\campaign.c ..\tests\logbook.c ..\tests\match.c /Fe:match-test.exe`, then `match-test.exe`.

## Run a development goal
Open `team.cmd`, type **`/goal`**, press Enter, and enter your objective. GPT-6.2 Astra directs the game, delegates to the project team and verifies playable milestones until the goal is met or it needs a specific human decision or hardware check. To start directly from a shell, use `team.cmd --goal "your objective"`.