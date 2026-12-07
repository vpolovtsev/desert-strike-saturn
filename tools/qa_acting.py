#!/usr/bin/env python3
"""Create three isolated, live-combat acting checkpoints from a stopped run.

The source must contain two valid current-version match journal generations;
create/save a real match twice and exit Mednafen first. No player save is edited.
The target-key run must also be stopped. It is a disposable run of the *final*
CUE with exactly one .bkr in sav; its filename identifies that disc to Mednafen.
For example (PowerShell, after making those two stopped runs):

  python tools/qa_acting.py build/qa/emulator/SOURCE/sav build/qa/acting-seeds --target-sav build/qa/emulator/FINAL/sav
  powershell -File tools/emulator.ps1 -Cue build/game.cue -SeedSave build/qa/acting-seeds/meridian -Scenario tools/scenarios/acting.json -VideoCapture

Repeat the second command with court and choir. If the final CUE changes, obtain
its actual key with another disposable stopped run and regenerate the seeds at a
new destination. Do not infer the key from the CUE name or a data hash: Mednafen
may identify the disc by its TOC. A seed is copied by emulator.ps1 into each new
run; its report, labelled PNGs, display.mov and audio.wav are under that run in
build/qa/emulator. Inspect the restore message, captures and movie; neither the
fixture nor wall-clock scenario delays prove a frame rate or physical behavior.
Each fixture has ten roster cells per side, every chassis and both kits, with
two Twin slots expanded to four bodies where applicable. Hull is the ordinary
rank-two doctrine value, and Court opening shields are normal deployment values.
Both sides are alive, unstunned and on real battle ticks; Marrow Pods still
sacrifice themselves. Positions are staged, not a recorded campaign history.
Use --mirror for matching fleets. This preserves each chassis's legal hull,
shield and Twin count, but exercises the opposing force's field uniforms.
Restore starts at midfield with the game's ordinary front-follow camera. The
scenario waits 14 seconds for boot, presses Start then C, and captures over
roughly six seconds thereafter; key and screenshot operations add their own
delays. Timing varies with emulator performance. The movie begins at boot and
includes the whole unpaused approach and engagement; images are sampling points,
not guarantees that a particular shot is present.

"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import struct
import subprocess
import tempfile

import qa_backup
import qa_crowd

ROOT = Path(__file__).resolve().parents[1]
FLEETS = ("meridian", "court", "choir")
# Base hulls and specialist deltas from battle.c. Rank-two hull doctrine adds 4.
HULL = ((7, 15, 8, 9, 17), (10, 10, 17, 10, 13), (3, 7, 5, 8, 12))
DELTA = ((-2, 5, 0, 0, -4), (-2, 0, -5, -3, 0), (0, -2, 0, 0, -3))


def image_in(directory: Path) -> Path:
    qa_crowd.require(directory.is_dir(), f"stopped-run sav directory not found: {directory}")
    images = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() == ".bkr")
    qa_crowd.require(len(images) == 1, f"expected exactly one .bkr image in {directory}")
    return images[0]


def fixture_source(fleet: int, mirror: bool = False) -> str:
    races = (fleet, fleet if mirror else (fleet + 1) % 3)
    rosters, fields = [], []
    for side, race in enumerate(races):
        slots, vehicles = [], []
        for row in range(5):
            for column in range(2):
                kind = (row + column * 2) % 5
                variant = column
                slots.append(f"{{{column*2},{row*2},{kind},{variant}}}")
                u = 184 + column * 72 + (row-2)*4 + (row%2)*16
                if side:
                    u = 600 - u
                v = 8 + row * 16
                copies = 2 if race == 2 and kind == 0 else 1
                hp = HULL[race][kind] + variant * DELTA[race][kind] + 4
                shield = (8 if variant else 4) if race == 1 and kind == 0 else 0
                for twin in range(copies):
                    lane = v + (3 if twin else -3) if copies == 2 else v
                    vehicles.append(
                        f"{{.position={{{u},{lane}}},.aim={{{u},{lane}}},"
                        f".kind={kind},.variant={variant},.hp={hp},"
                        f".facing={side * 4},.shield={shield}}}"
                    )
        rosters.append("{" + ",".join(slots) + "}")
        fields.append("{" + ",".join(vehicles) + "}")
    counts = [12 if race == 2 else 10 for race in races]
    return f'''#include "battle.h"
__attribute__((section(".data")))
const struct {{ unsigned int body_bytes; Match state; }} acting_fixture = {{ sizeof(Match), {{
    .race = {{{races[0]},{races[1]}}}, .base = {{24,24}},
    .wave = 3, .fighting = 1, .mission = -1, .locale = {fleet},
    .kinds = KINDS, .kits = (1<<KINDS)-1, .relayOwner = -1,
    .slots = {{10,10}}, .count = {{{counts[0]},{counts[1]}}},
    .tech = {{{{2,0}},{{2,0}}}}, .fort = {{{{{{11,1}},{{15,1}}}},{{{{11,1}},{{15,1}}}}}},
    .roster = {{{','.join(rosters)}}}, .field = {{{','.join(fields)}}}
}} }};
'''


def compile_source(directory: Path, source_text: str) -> bytes:
    config = json.loads((ROOT / "saturn-dev.json").read_text(encoding="utf-8"))
    kit = (ROOT / config["kit"]).resolve()
    compiler = kit / "SH_COFF/sh-coff/bin/sh-coff-gcc.exe"
    objcopy = kit / "SH_COFF/sh-coff/bin/sh-coff-objcopy.exe"
    qa_crowd.require(compiler.is_file() and objcopy.is_file(), f"SH-COFF compiler/objcopy not found under {kit}")
    source, obj, binary = (directory / name for name in ("fixture.c", "fixture.o", "fixture.bin"))
    source.write_text(source_text, encoding="ascii")
    subprocess.run([str(compiler), "-m2", "-Os", "-std=gnu99", "-fno-builtin",
                    "-I../..", "-c", source.name, "-o", obj.name], check=True, cwd=directory,
                   env={**os.environ, "PATH": str(compiler.parent) + os.pathsep + os.environ["PATH"]})
    subprocess.run([str(objcopy), "-O", "binary", "-j", ".data", obj.name, binary.name], check=True, cwd=directory)
    section = binary.read_bytes()
    qa_crowd.require(len(section) >= 4, "fixture section is too short")
    length = struct.unpack_from(">I", section)[0]
    qa_crowd.require(4 + length <= len(section) < 4 + length + 16, "unexpected fixture section layout")
    return section[4:4 + length]


def seed(source: Path, destination: Path, target: Path, recipes: list[str]) -> list[dict]:
    image_path, target_image = image_in(source), image_in(target)
    qa_crowd.require(not destination.exists(), f"destination already exists: {destination}")
    qa_crowd.require(source not in destination.parents and target not in destination.parents,
                     "destination cannot be inside either stopped-run sav directory")
    original = image_path.read_bytes()
    slots, newest = qa_backup.inspect(original, "match")
    version = qa_backup.JOURNALS["match"][0]
    name, serial, positions, size = slots[newest]
    next_serial = (serial + 1) & 0xffffffff
    # Compile all fixtures and validate all records before creating any seed.
    prepared = []
    with tempfile.TemporaryDirectory(prefix="combat-fixture-", dir=ROOT / "build") as temp:
        for source_text in recipes:
            fixture = compile_source(Path(temp), source_text)
            qa_crowd.require(len(fixture) == size - 12,
                             f"compiled Match is {len(fixture)} bytes; newest real save body is {size - 12} bytes (save twice with the current game)")
            checksum = 2166136261 ^ version
            for byte in fixture:
                checksum = ((checksum ^ byte) * 16777619) & 0xffffffff
            checksum ^= next_serial
            record = struct.pack(">III", version, next_serial, checksum) + fixture
            changed = bytearray(original)
            for pos, byte in zip(positions, record):
                changed[pos] = byte
            verified, selected = qa_backup.inspect(bytes(changed), "match")
            qa_crowd.require(selected == newest and verified[newest][1] == next_serial,
                             "replacement did not retain valid generation ordering")
            prepared.append((fixture, bytes(changed), checksum))
    destination.mkdir(parents=True)
    reports = []
    for fleet, (fixture, changed, checksum) in enumerate(prepared):
        out = destination / FLEETS[fleet]
        out.mkdir()
        # The journals live in internal backup RAM. Leave accessory and
        # SMPC files out; they can carry the source disc's unrelated key.
        (out / target_image.name).write_bytes(changed)
        race, opponent = struct.unpack_from(">ii", fixture)
        reports.append({"fleet": FLEETS[race], "opponent": FLEETS[opponent],
                        "seed": str(out), "image": target_image.name,
                        "replaced_generation": name, "preserved_generation": slots[1 - newest][0],
                        "serial": next_serial, "match_bytes": len(fixture),
                        "fixture_sha256": hashlib.sha256(fixture).hexdigest(),
                        "record_checksum": f"0x{checksum:08x}"})
    return reports


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sav_dir", type=Path, help="stopped run with two valid real match generations")
    parser.add_argument("destination", type=Path, help="new parent for three isolated seeds")
    parser.add_argument("--target-sav", type=Path, required=True, help="stopped disposable final-CUE run's sav directory, for its actual .bkr key")
    parser.add_argument("--mirror", action="store_true", help="use the same fleet for both formations")
    args = parser.parse_args()
    try:
        recipes = [fixture_source(i, args.mirror) for i in range(3)]
        reports = seed(args.sav_dir.resolve(), args.destination.resolve(), args.target_sav.resolve(), recipes)
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))
    print(json.dumps(reports, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
