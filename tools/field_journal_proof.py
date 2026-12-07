#!/usr/bin/env python3
"""Prepare isolated journal seeds and audit stopped emulator evidence.

prepare CURRENT_RUN_SUMMARY OUTDIR creates seeds and select.json. Run the
scenario separately with each seed, writing runner summaries to OUTDIR/v2.json,
OUTDIR/v3.json and OUTDIR/fallback.json. check OUTDIR PROOF_DIR writes an
analysis report; it does not launch Mednafen or establish hardware behavior.
"""
import argparse
import json
import struct
import sys
from pathlib import Path

import flight_probe
import flight_recovery

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = {
    'v2': ROOT / 'build/qa/long-signal-seed-v1',
    'v3': ROOT / 'build/qa/long-signal-seed-v2',
    'pilot': ROOT / 'build/qa/groundglass/release-seeds/pilot',
}
MATCH_NAMES = ('DSSTRIKE_A', 'DSSTRIKE_B')
PILOT_NAMES = ('DSS_LOG_A', 'DSS_LOG_B')
MATCH_SIZES = {0x44530002: 3208, 0x44530003: 3232, 0x44530004: 3392}
PILOT_SIZES = {0x53470001: 7, 0x53470002: 7, 0x53470003: 10}
SCENARIO = [
    {'wait_ms': 14000, 'key': 'START'},
    {'wait_ms': 350, 'key': 'C'},
    {'wait_ms': 500, 'key': 'Y'},
    {'state': 'carried', 'capture': 'carried'},
    {'key': 'DOWN'}, {'key': 'A'}, {'key': 'B'},
]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def image_path(directory):
    images = list(Path(directory).glob('*.bkr'))
    require(len(images) == 1, f'{directory}: expected exactly one .bkr, got {len(images)}')
    return images[0]


def records(image, names, sizes):
    found = {}
    for name, positions, data in flight_recovery.bup_entries(image):
        if name not in names:
            continue
        require(name not in found, f'duplicate journal record {name}')
        require(len(data) >= 12, f'{name}: truncated header')
        version, serial, stored = struct.unpack_from('>III', data)
        payload = data[12:]
        valid = sizes.get(version) == len(payload) and stored == flight_recovery.checksum(version, serial, payload)
        found[name] = dict(name=name, positions=positions, data=data, version=version,
                           serial=serial, payload=payload, checksum_valid=valid)
    return found


def newest(found, description):
    valid = [slot for slot in found.values() if slot['checksum_valid']]
    require(valid, f'{description}: no valid journal generation')
    selected = valid[0]
    for slot in valid[1:]:
        delta = (slot['serial'] - selected['serial']) & 0xffffffff
        require(delta not in (0, 0x80000000), f'{description}: ambiguous generation ordering')
        if delta < 0x80000000:
            selected = slot
    return selected


def summary(path):
    data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    require(data.get('status', '').startswith('captured;'), f'{path}: run did not complete')
    run = Path(data['run'])
    require(run.is_dir(), f'{path}: missing run directory {run}')
    return data, run


def prepare(summary_path, outdir):
    info, run = summary(summary_path)
    current = image_path(run / 'sav')
    current_image = bytearray(current.read_bytes())
    slots = records(current_image, MATCH_NAMES, MATCH_SIZES)
    require(len(slots) == 2 and all(s['checksum_valid'] and s['version'] == 0x44530004 for s in slots.values()),
            'current run must contain two valid v4 Match generations')
    latest = newest(slots, 'current Match')
    older = next(s for s in slots.values() if s is not latest)
    require(not outdir.exists(), f'{outdir}: destination already exists')
    seeds = {}
    for label, directory in FIXTURES.items():
        source = image_path(directory)
        image = source.read_bytes()
        pilot = newest(records(image, PILOT_NAMES, PILOT_SIZES), f'{label} pilot')
        if label in ('v2', 'v3'):
            match = newest(records(image, MATCH_NAMES, MATCH_SIZES), f'{label} Match')
            expected = 0x44530002 if label == 'v2' else 0x44530003
            require(match['version'] == expected, f'{label}: unexpected Match version')
            require(pilot['version'] == (0x53470001 if label == 'v2' else 0x53470002),
                    f'{label}: unexpected pilot version')
        else:
            require(pilot['version'] == 0x53470003 and pilot['payload'][7:10] == b'\x03\x03\x03',
                    'pilot fixture does not contain all three rank-3 records')
        seeds[label] = image
    # Change the logical checksum, not a guessed physical BUP offset.
    current_image[latest['positions'][8]] ^= 1
    seeds['fallback'] = bytes(current_image)
    outdir.mkdir(parents=True)
    for label, image in seeds.items():
        directory = outdir / label
        directory.mkdir()
        (directory / current.name).write_bytes(image)
    (outdir / 'select.json').write_text(json.dumps(SCENARIO, indent=2) + '\n', encoding='utf-8')
    metadata = {'source_summary': str(Path(summary_path).resolve()), 'cue': info['cue'],
                'backup_name': current.name, 'corrupted_slot': latest['name'],
                'corrupted_serial': latest['serial'], 'fallback_slot': older['name'],
                'fallback_serial': older['serial']}
    (outdir / 'prepare.json').write_text(json.dumps(metadata, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(metadata, indent=2))


def number(payload, offset):
    return struct.unpack_from('>i', payload, offset)[0]


def match_state(path, symbols):
    return bytes(flight_probe.region(flight_probe.ram_words(path), symbols['game'], 3392))


def compare_legacy(source, carried, label):
    for offset, length in ((0, 8), (32, 4), (40, 8), (88, 8), (96, 8)):
        require(source[offset:offset + length] == carried[offset:offset + length],
                f'{label}: Match fields differ at offset {offset}')
    for side in range(2):
        count = number(source, 88 + side * 4)
        require(0 <= count <= 20, f'{label}: invalid roster count')
        for index in range(count):
            offset = 104 + 80 * side + 4 * index
            old = source[offset:offset + 4]
            expected = bytes((old[0] * 2, old[1] * 2, old[2], old[3]))
            require(carried[offset:offset + 4] == expected,
                    f'{label}: side {side} roster {index} did not migrate exactly')
    require(carried[3232:3392] == bytes(160), f'{label}: legacy orders not cleared')


def check(outdir, proofdir):
    metadata = json.loads((outdir / 'prepare.json').read_text(encoding='utf-8'))
    result = {}
    for label in ('v2', 'v3', 'fallback'):
        info, run = summary(outdir / f'{label}.json')
        require(Path(info['cue']).resolve() == Path(metadata['cue']).resolve(), f'{label}: wrong cue')
        require(Path(info.get('scenario', '')).resolve() == (outdir / 'select.json').resolve(),
                f'{label}: wrong scenario')
        require(Path(info.get('seedSave', '')).resolve() == (outdir / label).resolve(),
                f'{label}: wrong seed directory')
        symbols = flight_probe.load_symbols(info['cue'])
        require('game' in symbols and 'logbook' in symbols, f'{label}: missing map symbols')
        state = run / 'carried.mc0'
        carried = match_state(state, symbols)
        seed_image = image_path(outdir / label).read_bytes()
        saved_image = image_path(run / 'sav').read_bytes()
        seed_match = records(seed_image, MATCH_NAMES, MATCH_SIZES)
        source = newest(seed_match, f'{label} seed')
        if label == 'fallback':
            require(len(seed_match) == 2 and sum(s['checksum_valid'] for s in seed_match.values()) == 1,
                    'fallback seed must contain one corrupt generation')
            require(source['name'] == metadata['fallback_slot'] and source['serial'] == metadata['fallback_serial'],
                    'fallback seed selected the wrong older generation')
            if number(source['payload'], 36) == 0:
                require(carried == source['payload'], 'planning fallback differs from original payload')
            else:
                for offset, length in ((0, 8), (32, 4), (40, 8), (88, 16)):
                    require(carried[offset:offset + length] == source['payload'][offset:offset + length],
                            f'fallback Match differs at offset {offset}')
                require(carried[3232:] == source['payload'][3232:], 'fallback orders differ')
        else:
            compare_legacy(source['payload'], carried, label)
        saved = newest(records(saved_image, MATCH_NAMES, MATCH_SIZES), f'{label} saved Match')
        require(saved['version'] == 0x44530004, f'{label}: newest saved generation is not v4')
        require(saved['serial'] == (source['serial'] + 1) & 0xffffffff,
                f'{label}: save did not advance the valid generation')
        require(saved['payload'] == carried, f'{label}: saved payload differs from paused Match')
        before_pilot = records(seed_image, PILOT_NAMES, PILOT_SIZES)
        after_pilot = records(saved_image, PILOT_NAMES, PILOT_SIZES)
        require({k: v['data'] for k, v in before_pilot.items()} ==
                {k: v['data'] for k, v in after_pilot.items()}, f'{label}: pilot journal changed')
        log = flight_recovery.read_logbook(state, symbols)
        if before_pilot:
            pilot = newest(before_pilot, f'{label} pilot')
            require(log == flight_recovery.migrate(pilot), f'{label}: pilot RAM migration differs')
        else:
            _, original = summary(metadata['source_summary'])
            baseline = flight_recovery.read_logbook(original / 'recruited.mc0', symbols)
            require(log == baseline, f'{label}: unseeded pilot differs from the original deployment')
        result[label] = {'source_version': hex(source['version']), 'source_serial': source['serial'],
                         'saved_serial': saved['serial'], 'saved_slot': saved['name'],
                         'pilot_ram': log.hex(), 'paused_payload_matches_save': True}
    proofdir.mkdir(parents=True, exist_ok=True)
    report = proofdir / 'field-journal.json'
    report.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result, indent=2))
    print(f'Report: {report}')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='action', required=True)
    prep = sub.add_parser('prepare')
    prep.add_argument('current_run_summary', type=Path)
    prep.add_argument('outdir', type=Path)
    audit = sub.add_parser('check')
    audit.add_argument('outdir', type=Path)
    audit.add_argument('proof_dir', type=Path)
    args = parser.parse_args()
    if args.action == 'prepare':
        prepare(args.current_run_summary, args.outdir)
    else:
        check(args.outdir, args.proof_dir)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, struct.error) as exc:
        print(f'field journal proof: {exc}', file=sys.stderr)
        sys.exit(1)
