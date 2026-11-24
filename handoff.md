# Desert Strike Saturn handoff

**Playable baseline:** `ec66fd7` on `main`, verified 2026-11-16. The local branch matched the private GitHub remote and the working tree was clean before this handoff. The Saturn build and native combat tests both passed again during handoff preparation. [Baseline commit](https://github.com/vpolovtsev/desert-strike-saturn/commit/ec66fd742eaeccb0b96d330944f4d9e4bc659e97)

## Start here

For development, open `team.cmd` and enter `/goal`. The terminal's objective box and project roster were checked; in a read-only setup goal Astra dispatched `saturn-worker` to Luna, verified its disc-track count against `build/game.cue`, and completed the goal. No game or hardware acceptance changed. [AGENTS.md](AGENTS.md) is the current director contract; dated routing notes are historical.

Keep project code in `F:\Sega Saturn\Homebrew\Projects\Desert Strike Saturn` and shared tools under `F:\Sega Saturn\Homebrew`. From the repo root, run `play.cmd` to rebuild and launch Mednafen. For a build alone, run `build.cmd`. Open **build/game.cue** and keep the ISO and six numbered WAVs alongside it. The CUE supplies the audio track layout. The [README](README.md) covers controls, unit abilities and upgrade prices.

**Current design direction.** The user approved the single wide isometric battlefield and asked for stronger silhouettes, animation, a classic RTS toolbar and CD audio. The current build uses individual illustrated sprites and recorded stereo tracks. Older commits and local test discs contain the earlier stacked-sprite prototype. The level selector currently offers three standalone theaters, each with a fixed defender and a freely chosen player faction.

## What works and where to change it

| System | Current implementation | Start in |
| --- | --- | --- |
| Match flow | Press-Start splash, locale and faction selection, deployment, scrolling combat, pause, base upgrades and results. Shoulder buttons take over from the tracking camera. | `main.c` |
| Armies and economy | Nine faction-specific units, permanent purchases on a 4-by-5 grid, cross-field pursuit, wave income and a purchasable income relay. Both sides have a core behind two independently firing, upgradeable defenses. Destroyed defenses pay the attacker. | `battle.h` defines `Match`. `battle.c` contains unit stats, combat resolution and enemy purchasing. |
| Factions and maps | Copper Mesa features the Sundown Union's riders and machinery. The Gilded Vault features the Aurelian Court's expensive shield and arc units. Suture Fen features the Marrow Choir's cheap broods and biological attacks. | Faction definitions in `battle.c`, packed art in `assets/` |
| Graphics and UI | VDP1 draws four poses per unit, faction buildings, textured ground and scaled combat effects. VDP2 displays the locale on NBG1 and the custom font, portrait, radar and command keys on NBG0. | `display.c`, `effects.c`, `console.c`, `assets.s` |
| Music | CD tracks 02 through 07 contain the menu theme, three faction themes, victory and defeat. The four themes loop. The two jingles play once. | `music.c`, `assets/music/`, `tools/disc_audio.ps1` |
| Checkpoints | Internal backup memory holds two alternating, checksummed copies of the simulation. Loading restores a live wave, including positions, damage and cooldowns. | `save.c`, `battle.h` |

## Verification so far

- **Mednafen.** Previous sessions exercised the title and chart, recruitment, base works, combat and the command display. A mid-wave checkpoint survived an emulator restart and continued advancing. All six music cues were matched against the emulator's recorded output.
- **Simulation.** The native suite covers recruitment, wave income, defense bounties for either attacker, core destruction and deterministic continuation from a copied match. It also runs 60 seeded, equal-budget skirmishes per cross-faction pairing. The latest first-side / second-side / tied wave counts were Union-Court **27/32/1**, Union-Choir **32/25/3**, and Court-Choir **28/32/0**. Those figures describe single waves scored by structure damage. Full-match win rates remain unmeasured.
- **Repeat the native checks.** From a Visual Studio Developer Command Prompt at the repo root, run the following after `build.cmd`. The ignored `build/` directory also contains older local experiments. The maintained test source is [tests/match.c](tests/match.c).

```bat
pushd build
cl /nologo /O2 /std:c11 ..\battle.c ..\tests\match.c /Fe:match-test.exe
match-test.exe
popd
```

## Open work

1. **Physical Saturn verification is outstanding.** Boot the mixed-mode disc, confirm controller and shoulder-button behavior, listen through a track transition and loop, and reload a mid-wave checkpoint after a power cycle. Check toolbar readability and edge clipping on the intended display.
2. **Presentation awaits player feedback.** The animated sprites, new toolbar, particles and CD soundtrack are implemented. The user's earlier criticism concerned the previous art and sound. Get feedback on this build before committing to another art or audio redesign. Useful playtest moments include a crowded melee, distinguishing teams in a mirror match, and following a breach from midfield to the core.
3. **Balance and performance need full-match playtests.** Exercise all three factions through late waves, including a full brood roster. Observe frame pacing, unit overlap, defense upgrade payback, and whether investing in income produces meaningful alternatives to early recruitment.
4. **Save failure cases remain unverified on hardware.** Check low free space and fallback to the older record using disposable test saves. The current format stores the raw `Match` layout and checks its byte size and version. A field reorder can change its meaning even when the size stays the same. Plan compatibility explicitly when changing that structure.

## Notes for the next implementation pass

- Normal builds use checked-in packed art and WAVs. Asset generation is optional. The packers under `tools/` take source images as input. The layered editing sources and original high-resolution atlases are absent from Git. On the development machine, the generated PNGs from this session were saved under `C:\Users\Vlad\.codex\generated_images\01a1e263-35b2-7cc1-ade5-bec04c8a4eaa`. The optional score renderer expects FluidSynth, GeneralUser GS and its Python dependencies under `Homebrew\Audio Tools`.
- VDP1 texture offsets are fixed in `display.c` and `effects.c`. When enlarging art, check the end of each range against the next allocation. Also check the linked program's `__bend` against the SGL work area at `0x060C0000` in `common.h`.
- For combat changes, keep simultaneous damage resolution and run the native suite first. For rendering, audio, controller or backup-memory changes, also test the built CUE in Mednafen. Emulator checkpoints and disc captures under `build/` are local QA artifacts.
