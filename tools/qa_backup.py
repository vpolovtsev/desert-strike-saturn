#!/usr/bin/env python3
"""Inspect or prepare isolated Mednafen Saturn backup RAM for fallback QA.

Examples:
  python tools/qa_backup.py check build/qa/emulator/RUN/sav --journal match
  python tools/qa_backup.py prepare build/qa/emulator/RUN/sav build/qa/match-corrupt --journal match
  powershell -File tools/emulator.ps1 -SeedSave build/qa/match-corrupt -Scenario tools/scenarios/smoke.json

The source must be a stopped emulator's sav directory. Prepare creates a new
seed directory; it never edits the source. Repeat with --journal pilot to test
the independent pilot journal. Confirm the fallback in the resulting emulator
run; this tool only establishes the backup bytes and expected serial.
"""
import argparse
import shutil
import struct
import sys
from pathlib import Path

BLOCK = 64
IMAGE_SIZE = 32768
JOURNALS = {
    "match": (0x44530003, ("DSSTRIKE_A", "DSSTRIKE_B")),
    "pilot": (0x53470002, ("DSS_LOG_A", "DSS_LOG_B")),
}
EXTENSIONS = {".bkr", ".bcr", ".smpc"}


def fail(message):
    raise ValueError(message)


def record(image, block):
    """Read a BUP file's block table and data, retaining physical offsets."""
    start = block * BLOCK
    name = image[start + 4:start + 15].split(b"\0", 1)[0].decode("ascii")
    size = int.from_bytes(image[start + 30:start + 34], "big")
    if size < 12 or size > IMAGE_SIZE:
        fail(f"{name}: invalid BUP data size {size}")
    blocks = [block]
    used = {block}
    current = 0
    offset = 34

    def next_byte():
        nonlocal current, offset
        if offset == BLOCK:
            current += 1
            if current >= len(blocks):
                fail(f"{name}: block table or data exceeds allocated blocks")
            offset = 4
        pos = blocks[current] * BLOCK + offset
        offset += 1
        return pos

    while True:
        hi, lo = next_byte(), next_byte()
        number = (image[hi] << 8) | image[lo]
        if number == 0:
            break
        if number < 2 or number >= IMAGE_SIZE // BLOCK or number in used:
            fail(f"{name}: invalid or duplicate BUP block {number}")
        blocks.append(number)
        used.add(number)
    positions = [next_byte() for _ in range(size)]
    data = bytes(image[pos] for pos in positions)
    return name, used, positions, data


def inspect(image, journal):
    if len(image) != IMAGE_SIZE or image[:64] != b"BackUpRam Format" * 4:
        fail("not a formatted 32 KiB Mednafen Saturn .bkr image")
    version, names = JOURNALS[journal]
    entries = {}
    owners = {}
    for block in range(2, IMAGE_SIZE // BLOCK):
        start = block * BLOCK
        if image[start] & 0x80:
            name, blocks, positions, data = record(image, block)
            if name in entries:
                fail(f"ambiguous duplicate BUP filename {name}")
            for used in blocks:
                if used in owners:
                    fail(f"BUP block {used} shared by {owners[used]} and {name}")
                owners[used] = name
            entries[name] = (positions, data)
    slots = []
    for name in names:
        if name not in entries:
            fail(f"missing generation {name}")
        positions, data = entries[name]
        stored_version, serial, stored_checksum = struct.unpack_from(">III", data)
        expected_size = {"match": (3208, 3232), "pilot": (7, 7)}[journal]
        if stored_version not in (version-1, version) or len(data)-12 != expected_size[stored_version-version+1]:
            fail(f"{name}: unknown payload or version 0x{stored_version:08x}")
        checksum = 2166136261 ^ stored_version
        for byte in data[12:]:
            checksum = ((checksum ^ byte) * 16777619) & 0xffffffff
        checksum ^= serial
        if checksum != stored_checksum:
            fail(f"{name}: checksum mismatch; both generations must be valid")
        slots.append((name, serial, positions, len(data)))
    delta = (slots[0][1] - slots[1][1]) & 0xffffffff
    if delta in (0, 0x80000000):
        fail("generation serial ordering is ambiguous")
    newest = 0 if delta < 0x80000000 else 1
    return slots, newest


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("action", choices=("check", "prepare"))
    parser.add_argument("source", type=Path, help="sav directory from a stopped isolated run")
    parser.add_argument("destination", type=Path, nargs="?", help="new seed directory (prepare only)")
    parser.add_argument("--journal", choices=JOURNALS, required=True)
    args = parser.parse_args()
    if (args.action == "prepare") != (args.destination is not None):
        parser.error("prepare requires destination; check takes no destination")
    if not args.source.is_dir():
        fail(f"source is not a directory: {args.source}")
    files = [p for p in args.source.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONS]
    backups = [p for p in files if p.suffix.lower() == ".bkr"]
    if len(backups) != 1:
        fail(f"expected exactly one .bkr in source, found {len(backups)}")
    image = bytearray(backups[0].read_bytes())
    slots, newest = inspect(image, args.journal)
    for index, (name, serial, _, size) in enumerate(slots):
        print(f"{name}: serial={serial} bytes={size} checksum=valid "
              f"({'newest' if index == newest else 'fallback'})")
    if args.action == "prepare":
        destination = args.destination.resolve()
        source = args.source.resolve()
        if destination == source or source in destination.parents or destination in source.parents:
            fail("destination must be separate from the source directory")
        if destination.exists():
            fail(f"destination already exists: {destination}")
        # Corrupt a checksum byte through the BUP logical-to-physical mapping.
        position = slots[newest][2][8]
        image[position] ^= 1
        destination.mkdir(parents=True, exist_ok=False)
        for file in files:
            target = destination / file.name
            if file == backups[0]:
                target.write_bytes(image)
            else:
                shutil.copy2(file, target)
        print(f"Corrupted {slots[newest][0]} checksum at .bkr offset 0x{position:x}; "
              f"expected fallback {slots[1 - newest][0]} serial={slots[1 - newest][1]}")
        print(f"Seed directory: {destination}")


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, UnicodeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        sys.exit(1)
