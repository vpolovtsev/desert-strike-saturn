#!/usr/bin/env python3
"""Print independent Planetfall first-journey scenarios for the three fleets.

Run each fleet in a fresh emulator with video capture. The state/PNG pairs
sample transit without pad input; the full movie preserves exact boundaries.
Sampling times are not evidence of the screen or beat actually reached.
"""
import argparse
import json


# A first journey begins at port zero. Leave the cinematic uninterrupted so
# movie review can select exact phase boundaries offline from video/images.
# Sample wall time without assuming the polygon sequences sustain 60 fps.
def scenario(fleet):
    steps = [{'wait_ms': 14000, 'key': 'START'}]
    def key(button, delay=500, **extra):
        steps.append(dict(key=button, wait_ms=delay, **extra))
    for _ in range(fleet):
        key('RIGHT')
    key('START', 800)                  # registry -> chart
    key('A', 900)                      # port-zero bridge / launch
    for sample,delay in enumerate((2300,900,750,650,600,550,500,500,400,400,450,600,750,800,1000)):
        label=f'journey-f{fleet}-{sample:02d}'
        steps.append(dict(wait_ms=delay,state=label,capture=label))
    key('A',2200)
    label=f'planetfall-f{fleet}-settled-field'
    steps.append(dict(wait_ms=1800,state=label,capture=label))
    return steps


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('fleet', choices=('0', '1', '2'))
    args = parser.parse_args()
    print(json.dumps(scenario(int(args.fleet)), indent=2))


if __name__ == '__main__':
    main()
