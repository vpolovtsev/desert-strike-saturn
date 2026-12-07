#!/usr/bin/env python3
"""Summarize full-match QA CSVs; the inputs are experiments, not human games.

Example: python tools/balance_report.py --paired paired.csv --played played.csv --out balance.json
Multiple CSVs may follow either input option (or the option may be repeated).
The report is written even when validation fails; exit status 1 means it is
incomplete or invalid. The CSV does not identify its producing policy, so the
caller must supply equal-policy files under --paired and as-played under --played.
"""

import argparse
import csv
import itertools
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

RACES = (0, 1, 2)
TERRAINS = (0, 1, 2)
DOCTRINES = ("line", "reach_burst", "assault_support")
RESULTS = ("side0_win", "side1_win", "draw", "tick_limit", "wave_limit")
KEY = ("race0", "race1", "terrain", "doctrine0", "doctrine1", "sample")
REQUIRED = set(KEY) | {"result", "waves", "total_ticks", "wave_ticks", "core0", "core1"}


def load(paths, played):
    rows, seen, errors, duplicates = [], {}, [], []
    raw_count = 0
    for path in paths:
        try:
            with open(path, newline="", encoding="utf-8-sig") as source:
                reader = csv.DictReader(source, strict=True)
                if not reader.fieldnames or len(set(reader.fieldnames)) != len(reader.fieldnames):
                    errors.append(f"{path}: missing or duplicate header")
                    continue
                missing = REQUIRED - set(reader.fieldnames)
                if missing:
                    errors.append(f"{path}: missing columns: {', '.join(sorted(missing))}")
                    continue
                for line, raw in enumerate(reader, 2):
                    raw_count += 1
                    location = f"{path}:{line}"
                    try:
                        if None in raw or any(raw[name] is None for name in REQUIRED):
                            raise ValueError("wrong number of columns")
                        row = dict(raw)
                        for name in ("race0", "race1", "terrain", "sample", "waves", "total_ticks", "core0", "core1"):
                            row[name] = int(row[name])
                        if row["race0"] not in RACES or row["race1"] not in RACES or row["race0"] == row["race1"]:
                            raise ValueError("expected two different known races")
                        if row["terrain"] not in TERRAINS or row["sample"] < 0:
                            raise ValueError("invalid terrain or sample")
                        if played and row["terrain"] != row["race1"]:
                            raise ValueError("as-played terrain must match the CPU race")
                        if row["doctrine0"] not in DOCTRINES or row["doctrine1"] not in (("cpu",) if played else DOCTRINES):
                            raise ValueError("doctrine does not match input experiment")
                        if row["result"] not in RESULTS:
                            raise ValueError("unknown result")
                        if row["waves"] < 1 or row["total_ticks"] < 1:
                            raise ValueError("invalid wave or tick count")
                        durations = [int(value) for value in row["wave_ticks"].split("|")]
                        if len(durations) != row["waves"] or any(value < 1 for value in durations) or sum(durations) != row["total_ticks"]:
                            raise ValueError("wave durations do not match waves/total_ticks")
                        dead0, dead1 = row["core0"] <= 0, row["core1"] <= 0
                        expected = "draw" if dead0 and dead1 else "side1_win" if dead0 else "side0_win" if dead1 else None
                        if (expected and row["result"] != expected) or (not expected and row["result"] not in ("tick_limit", "wave_limit")):
                            raise ValueError(f"result {row['result']} disagrees with cores {row['core0']}/{row['core1']}")
                        key = tuple(row[name] for name in KEY)
                        if key in seen:
                            duplicates.append({"key": dict(zip(KEY, key)), "first": seen[key], "duplicate": location})
                            continue
                        seen[key] = location
                        row["location"] = location
                        rows.append(row)
                    except (ValueError, TypeError) as exc:
                        errors.append(f"{location}: {exc}")
        except (OSError, csv.Error, UnicodeError) as exc:
            errors.append(f"{path}: {exc}")
    return rows, {"input_paths": [str(p) for p in paths], "input_rows": raw_count,
                  "unique_valid_rows": len(rows), "duplicate_rows": len(duplicates),
                  "duplicates": duplicates, "errors": errors}


def counts(rows, side=0):
    result = Counter(row["result"] for row in rows)
    return {"trials": len(rows), "wins": result[f"side{side}_win"],
            "losses": result[f"side{1-side}_win"], "draws": result["draw"],
            "stalls": result["tick_limit"] + result["wave_limit"],
            "tick_limit": result["tick_limit"], "wave_limit": result["wave_limit"]}


def summary(rows):
    result = Counter(row["result"] for row in rows)
    waves = [row["waves"] for row in rows]
    return {"total": len(rows), "outcomes": {name: result[name] for name in RESULTS},
            "stalls": result["tick_limit"] + result["wave_limit"],
            "median_waves": statistics.median(waves) if waves else None,
            "max_waves": max(waves) if waves else None,
            "side_bias": {"side0_wins": result["side0_win"], "side1_wins": result["side1_win"],
                          "side0_minus_side1_wins": result["side0_win"] - result["side1_win"],
                          "decisive_side0_fraction": result["side0_win"] / (result["side0_win"] + result["side1_win"]) if result["side0_win"] + result["side1_win"] else None}}


def coverage(rows, played):
    # Samples are inferred from the complete input union, with gaps made explicit.
    samples = range(max((row["sample"] for row in rows), default=-1) + 1)
    actual = {tuple(row[name] for name in KEY) for row in rows}
    expected = set(itertools.product(RACES, RACES, TERRAINS, DOCTRINES,
                                     ("cpu",) if played else DOCTRINES, samples))
    expected = {key for key in expected if key[0] != key[1] and (not played or key[2] == key[1])}
    missing = [dict(zip(KEY, key)) for key in sorted(expected - actual)]
    return {"sample_ids_expected": list(samples), "expected_rows": len(expected),
            "missing_rows": len(missing), "missing": missing,
            "sample_count_inferred_from_input": True}


def paired_report(rows):
    # Every match is viewed from each fleet's perspective, preserving side and terrain.
    groups = defaultdict(list)
    for row in rows:
        for side in (0, 1):
            other = 1 - side
            key = (row[f"race{side}"], row[f"race{other}"], row[f"doctrine{side}"],
                   row[f"doctrine{other}"], side, row["terrain"])
            groups[key].append(row)
    cells = []
    for (race, opponent, doctrine, threat, side, terrain), subset in sorted(groups.items()):
        cells.append({"race": race, "opponent_race": opponent, "doctrine": doctrine,
                      "opposing_doctrine": threat, "side": side, "terrain": terrain,
                      **counts(subset, side)})

    matchups = []
    for race, opponent in itertools.permutations(RACES, 2):
        relevant = [cell for cell in cells if cell["race"] == race and cell["opponent_race"] == opponent]
        threats = []
        for threat in DOCTRINES:
            answers = []
            for doctrine in DOCTRINES:
                answer_cells = [cell for cell in relevant if cell["doctrine"] == doctrine and cell["opposing_doctrine"] == threat]
                trials = sum(cell["trials"] for cell in answer_cells)
                wins = sum(cell["wins"] for cell in answer_cells)
                examples = []
                for side in (0, 1):
                    for terrain in TERRAINS:
                        winners = groups.get((race, opponent, doctrine, threat, side, terrain), [])
                        winner = next((row for row in winners if row["result"] == f"side{side}_win"), None)
                        if winner:
                            examples.append({"side": side, "terrain": terrain, "sample": winner["sample"], "source": winner["location"]})
                cross_examples = next(([a, b] for a in examples for b in examples
                                       if a["side"] == 0 and b["side"] == 1 and a["terrain"] != b["terrain"]), None)
                answers.append({"doctrine": doctrine, "wins": wins, "trials": trials,
                                "over_half_of_all_trials": bool(trials and wins * 2 > trials),
                                "win_examples": examples,
                                "wins_on_both_sides_in_different_terrains": cross_examples is not None,
                                "different_terrain_side_examples": cross_examples,
                                "orientation_terrain": answer_cells})
            threats.append({"opposing_doctrine": threat, "answers": answers,
                            "multiple_doctrines_over_half": sum(a["over_half_of_all_trials"] for a in answers) >= 2,
                            "multiple_doctrines_with_cross_side_terrain_examples": sum(a["wins_on_both_sides_in_different_terrains"] for a in answers) >= 2})
        matchup_rows = [r for r in rows if {r["race0"], r["race1"]} == {race, opponent}]
        by_side = {str(side): counts([r for r in matchup_rows if r[f"race{side}"] == race], side) for side in (0, 1)}
        matchups.append({"race": race, "opponent_race": opponent, "by_side": by_side, "threats": threats})

    index = {tuple(row[name] for name in KEY): row for row in rows}
    missing_swaps = []
    paired_count = 0
    for key in sorted(index):
        a, b, terrain, da, db, sample = key
        swapped = (b, a, terrain, db, da, sample)
        if swapped not in index:
            missing_swaps.append({"row": dict(zip(KEY, key)), "missing_swap": dict(zip(KEY, swapped))})
        elif key < swapped:
            paired_count += 1
    return {"summary": summary(rows), "race_pairings": matchups,
            "side_swaps": {"complete_pairs": paired_count, "rows_missing_swap": len(missing_swaps), "missing": missing_swaps}}


def played_report(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["race0"], row["race1"], row["doctrine0"], row["terrain"])].append(row)
    cells = [{"player_race": race, "cpu_race": cpu, "player_doctrine": doctrine, "terrain": terrain,
              **counts(subset)} for (race, cpu, doctrine, terrain), subset in sorted(groups.items())]
    fleet_groups = defaultdict(list)
    for row in rows:
        fleet_groups[(row["race0"], row["doctrine0"])].append(row)
    fleets = [{"player_race": race, "player_doctrine": doctrine, **counts(subset)}
              for (race, doctrine), subset in sorted(fleet_groups.items())]
    return {"summary": summary(rows), "player_fleet_doctrine": fleets, "opponent_terrain": cells}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--paired", nargs="+", action="extend", required=True, metavar="CSV")
    parser.add_argument("--played", nargs="+", action="extend", required=True, metavar="CSV")
    parser.add_argument("--out", required=True, type=Path, metavar="JSON")
    args = parser.parse_args()
    paired, paired_validation = load(args.paired, False)
    played, played_validation = load(args.played, True)
    paired_validation["coverage"] = coverage(paired, False)
    played_validation["coverage"] = coverage(played, True)
    paired_data = paired_report(paired)
    played_data = played_report(played)
    invalid = any(v["errors"] or v["duplicate_rows"] or v["coverage"]["missing_rows"] or not v["unique_valid_rows"]
                  for v in (paired_validation, played_validation)) or paired_data["side_swaps"]["rows_missing_swap"] > 0
    report = {"valid": not invalid,
              "interpretation": ["Full-match core outcomes; tick and wave limits are stalls, not draws.",
                                 "Deterministic deployment scans are not independent random trials or human win rates.",
                                 "Over-half uses all trials, including draws and stalls; examples do not establish general effectiveness.",
                                 "CSV does not encode policy mode: the caller must identify equal-policy and as-played inputs correctly.",
                                 "Coverage assumes three races and doctrines, all three terrains for equal-policy, and terrain matching the CPU race for as-played; sample range is inferred and cannot detect an omitted highest sample."],
              "equal_policy": {"validation": paired_validation, **paired_data},
              "as_played": {"validation": played_validation, **played_data}}
    try:
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    except OSError as exc:
        print(f"Cannot write report: {exc}", file=sys.stderr)
        return 1
    if invalid:
        print("Invalid or incomplete inputs; see validation and side_swaps in report.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
