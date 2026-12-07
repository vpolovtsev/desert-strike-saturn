#!/usr/bin/env python3
"""Audit Long Signal pilot-journal recovery evidence without launching an emulator."""
import argparse
import json
import struct
import sys
from pathlib import Path

import flight_probe
import qa_backup

PILOT_VERSION = 0x53470003
PILOT_V1 = 0x53470001
PILOT_V2 = 0x53470002
SLOT_NAMES = ("DSS_LOG_A", "DSS_LOG_B")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def bup_entries(image):
    """Yield manually decoded backup records, including invalid journal checksums."""
    if len(image) != qa_backup.IMAGE_SIZE or image[:64] != b"BackUpRam Format" * 4:
        raise ValueError("not a formatted 32 KiB Mednafen backup image")
    for block in range(2, len(image) // qa_backup.BLOCK):
        if image[block * qa_backup.BLOCK] & 0x80:
            name, _, positions, data = qa_backup.record(image, block)
            yield name, positions, data


def checksum(version, serial, payload):
    value = 2166136261 ^ version
    for byte in payload:
        value = ((value ^ byte) * 16777619) & 0xffffffff
    return (value ^ serial) & 0xffffffff


def pilot_slots(directory):
    images = list(Path(directory).glob("*.bkr"))
    require(len(images) == 1, f"{directory}: expected one .bkr image, found {len(images)}")
    found = {}
    for name, positions, data in bup_entries(images[0].read_bytes()):
        if name in SLOT_NAMES:
            require(name not in found, f"{directory}: duplicate pilot slot {name}")
            require(len(data) >= 12, f"{name}: truncated pilot header")
            version, serial, stored = struct.unpack_from(">III", data)
            payload = data[12:]
            size = {PILOT_VERSION: 10, PILOT_V2: 7, PILOT_V1: 7}.get(version)
            valid = size == len(payload) and stored == checksum(version, serial, payload)
            found[name] = {"name": name, "version": version, "serial": serial,
                           "checksum_valid": valid, "payload": payload,
                           "positions": positions}
    valid = [slot for slot in found.values() if slot["checksum_valid"]]
    require(valid, f"{directory}: no checksum-valid pilot slot")
    # Firmware compares serial numbers as signed modular differences.
    newest = valid[0]
    for candidate in valid[1:]:
        delta = (candidate["serial"] - newest["serial"]) & 0xffffffff
        require(delta not in (0, 0x80000000), f"{directory}: ambiguous valid serial ordering")
        if delta < 0x80000000:
            newest = candidate
    return found, newest


def migrate(slot):
    version, payload = slot["version"], slot["payload"]
    require(slot["checksum_valid"], "cannot migrate a checksum-invalid pilot")
    require(version in (PILOT_V1, PILOT_V2, PILOT_VERSION),
            f"unsupported pilot source version 0x{version:08x}")
    book = bytearray(10)
    book[:len(payload)] = payload
    # loadLog resets sortie ranks for all pre-v3 formats; v1 also remaps port 5.
    if version != PILOT_VERSION:
        book[7:10] = b"\0\0\0"
    if version == PILOT_V1:
        book[3:6] = bytes(8 if port == 5 else port for port in book[3:6])
    return bytes(book)


def read_logbook(state, symbols):
    return bytes(flight_probe.region(flight_probe.ram_words(state),symbols["logbook"],10))


def read_run(summary_path, qa):
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    run = Path(summary["run"])
    if not run.is_absolute():
        run = qa / run
    require(run.is_dir(), f"{summary_path}: missing emulator run {run}")
    require(summary.get("scenario") and "flight-journal.json" in summary["scenario"],
            f"{summary_path}: not the flight-journal scenario")
    return summary, run


def restored_match(seed, state, symbols, expect_match):
    image = next(seed.glob("*.bkr")).read_bytes()
    records = []
    for name, _, data in bup_entries(image):
        if name not in ("DSSTRIKE_A","DSSTRIKE_B"): continue
        version, serial, stored = struct.unpack_from(">III",data)
        payload = data[12:]
        require(len(payload) == {0x44530002:3208,0x44530003:3232,0x44530004:3392}.get(version), "invalid donor Match size")
        if stored == checksum(version,serial,payload): records.append((serial,version,payload))
    require(bool(records) == expect_match, f"{seed}: wrong presence of a battle journal")
    if not records: return None
    serial,version,payload = max(records, key=lambda r:r[0])
    ram = flight_probe.region(flight_probe.ram_words(state),symbols["game"],3232)
    # Race, matchup, wave, mission and theater don't advance during these captures.
    for pos, length in ((0,8),(32,4),(40,8)):
        require(ram[pos:pos+length] == payload[pos:pos+length], f"{state}: wrong saved battle (offset {pos})")
    if version == 0x44530002: require(ram[3208:] == bytes(24), f"{state}: legacy tech or seals not zero")
    return {"serial":serial,"version":hex(version),"fleet":ram[3],"wave":struct.unpack_from(">i",ram,32)[0],
            "mission":struct.unpack_from(">i",ram,40)[0], "locale":struct.unpack_from(">i",ram,44)[0]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qa", type=Path, required=True)
    parser.add_argument("--map", dest="link_map", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    qa = args.qa
    symbols = flight_probe.load_symbols(args.link_map)
    require("logbook" in symbols, "link map lacks logbook symbol")
    report = {"scenario": "flight-journal", "cases": {}}
    cases = (("v1", PILOT_V1), ("v2", PILOT_V2), ("fallback", None))
    for label, expected_version in cases:
        summary_path = qa / f"signal-final-{label}.json"
        summary, run = read_run(summary_path, qa)
        seed = qa / f"long-signal-seed-{label}"
        slots, selected = pilot_slots(seed)
        if expected_version is None:
            damaged = [s for s in slots.values() if not s["checksum_valid"]]
            require(len(slots) == 2 and len(damaged) == 1, f"{seed}: expected damaged newest plus one intact slot")
            require(all(s["version"] == PILOT_VERSION for s in slots.values()),
                    f"{seed}: fallback slots must be v3 records")
            good = [s for s in slots.values() if s["checksum_valid"]]
            newest_any = max(slots.values(), key=lambda s: s["serial"])
            require(not newest_any["checksum_valid"] and selected in good,
                    f"{seed}: damaged record must be newer than valid fallback")
        else:
            require(selected["version"] == expected_version,
                    f"{seed}: selected source version does not match case")
            require(all(s["checksum_valid"] for s in slots.values()),
                    f"{seed}: both named source slots must pass checksums")

        loaded = run / "loaded-pilot.mc0"
        after = run / "after-restore.mc0"
        require(loaded.is_file() and after.is_file(), f"{run}: missing load/restore snapshots")
        loaded_book = read_logbook(loaded, symbols)
        require(loaded_book == migrate(selected), f"{label}: loaded pilot differs from the selected donor")

        after_book = read_logbook(after, symbols)
        after_image_slots, after_selected = pilot_slots(run / "sav")
        require(len(after_image_slots)==2 and all(s["checksum_valid"] for s in after_image_slots.values()),
                f"{label}: post-write pilot journal was not repaired")
        require(after_selected["serial"]>selected["serial"], f"{label}: no new pilot generation")
        require(after_selected["version"] == PILOT_VERSION and after_selected["checksum_valid"],
                f"{label}: post-write newest backup generation is not valid v3")
        persisted = after_selected["payload"]
        require(persisted == after_book, f"{label}: saved v3 payload differs from restored logbook")
        require(after_book[:6] == loaded_book[:6] and after_book[7:10] == loaded_book[7:10],
                f"{label}: restore changed cleared or rank fields")
        require((after_book[6] ^ loaded_book[6]).bit_count() <= 1,
                f"{label}: restore changed more than a quiet toggle")
        report["cases"][label] = {
            "run": str(run), "source_version": selected["version"],
            "source_generation": selected["name"], "source_serial": selected["serial"],
            "source_slots": [{"name": s["name"], "serial": s["serial"],
                              "version": s["version"], "checksum_valid": s["checksum_valid"]}
                             for s in slots.values()],
            "loaded_logbook": list(loaded_book), "after_restore_logbook": list(after_book),
            "saved_generation": after_selected["name"], "saved_serial": after_selected["serial"],
            "saved_slots": [{"name": s["name"], "serial": s["serial"],
                             "checksum_valid": s["checksum_valid"]}
                            for s in after_image_slots.values()],
            "restored_match": restored_match(seed, after, symbols, expected_version is not None),
            "isolated_save_data": summary.get("isolatedSaveData") is True,
        }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except (OSError, KeyError, ValueError, struct.error) as exc:
        print(f"flight recovery audit failed: {exc}", file=sys.stderr)
        sys.exit(1)
