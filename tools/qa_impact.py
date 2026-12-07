#!/usr/bin/env python3
"""Create isolated v4 skirmish checkpoints for impact-scar visual QA.

    python tools/qa_impact.py SEED_SAV_DIRECTORY TARGET_SAV_DIRECTORY OUTPUT_DIRECTORY

Stop both emulator runs first. The seed must have two valid match journals;
the newest must be v4. The target supplies the .bkr filename for the disc.
This creates only meridian/, court/, and choir/ under a new output
directory, each containing one internal backup image. Neither input is changed.

Run tools/scenarios/aftershock.json with each seed. It restores the encounter,
captures the gun line before impact, then pans away and recenters with Z.
The three matches use their corresponding theater pigments. These staged
checkpoints demonstrate presentation, not match outcomes or balance.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import qa_acting


def fixture_source(fleet: int) -> str:
    # Roster footprints do not overlap; Choir uses Eels rather than Twins or
    # sacrificial Pods. The first vehicle is the default selected unit.
    kinds = ((1, 2), (2, 2), (1, 1))[fleet]
    variants = ((1, 0), (0, 0), (1, 1))[fleet]
    hull = ((24, 12), (21, 21), (9, 9))[fleet]
    # The Vault induction strip advances weapon cooldown twice as fast.
    allied_cooldown = 270 if fleet == 1 else 135
    enemy_cooldown = 360 if fleet == 1 else 180
    return f'''#include "battle.h"
__attribute__((section(".data")))
const struct {{ unsigned int body_bytes; Match state; }} impact_fixture = {{ sizeof(Match), {{
    .race = {{{fleet}, 0}}, .credits = {{16, 16}}, .base = {{24, 24}},
    .wave = 3, .fighting = 1, .mission = -1, .locale = {fleet},
    .kinds = KINDS, .kits = 31, .relayOwner = -1,
    .slots = {{2, 3}}, .count = {{2, 3}}, .tech = {{{{2, 0}}, {{0, 0}}}},
    .fort = {{{{{{11, 1}}, {{15, 1}}}}, {{{{11, 1}}, {{15, 1}}}}}},
    .roster = {{{{{{0, 0, {kinds[0]}, {variants[0]}}}, {{2, 0, {kinds[1]}, {variants[1]}}}}},
               {{{{0, 0, 2, 0}}, {{2, 0, 2, 0}}, {{4, 0, 2, 0}}}}}},
    .field = {{{{
        {{.position = {{270, 80}}, .aim = {{270, 80}}, .kind = {kinds[0]}, .variant = {variants[0]}, .hp = {hull[0]}, .cooldown = {allied_cooldown}}},
        {{.position = {{290, 104}}, .aim = {{290, 104}}, .kind = {kinds[1]}, .variant = {variants[1]}, .hp = {hull[1]}, .cooldown = {allied_cooldown}}}
    }}, {{
        {{.position = {{313, 74}}, .aim = {{313, 74}}, .kind = 2, .hp = 2, .facing = 4, .cooldown = {enemy_cooldown}}},
        {{.position = {{314, 115}}, .aim = {{314, 115}}, .kind = 2, .hp = 2, .facing = 4, .cooldown = {enemy_cooldown}}},
        {{.position = {{324, 94}}, .aim = {{324, 94}}, .kind = 2, .hp = 2, .facing = 4, .cooldown = {enemy_cooldown}}}
    }}}},
    .orderU = {{271, 291}}, .orderV = {{80, 104}}
}} }};
'''


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("seed_sav_directory", type=Path)
    parser.add_argument("target_sav_directory", type=Path)
    parser.add_argument("output_directory", type=Path)
    args = parser.parse_args()
    recipes = [fixture_source(i) for i in range(3)]
    reports = qa_acting.seed(args.seed_sav_directory.resolve(), args.output_directory.resolve(),
                             args.target_sav_directory.resolve(), recipes)
    print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()

