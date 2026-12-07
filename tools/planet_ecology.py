"""Original native-pixel scenic stamps and pigments for the 36 dispatches.

Ecosystems are art direction, not the three simulation theaters. IDs 12..18
are the large silhouettes; IDs 31..37 are their smaller companion stands.
The existing animated habitat IDs 19..30 must never move.
"""
from planet_landforms import scenic

FAMILIES = ('mesa desert', 'wind grass', 'alpine cliff', 'conifer forest',
            'alien grove', 'alien prairie', 'glacier')
# Dispatch order is campaign fleets, expedition fleets, then free theaters.
ECOSYSTEMS = (
    0, 0, 1, 2, 0, 6, 1, 0,  # homesteads, tanks, relay, survey, hulk, buoys, net, gate
    2, 3, 0, 2, 3, 6, 1, 0,  # vault, exiles, throne, pilgrims, archive, chord, rescue, ash
    4, 6, 5, 4, 2, 4, 5, 4,  # fen, breathing ice, machine, nursery, shell, spores, crossing, door
    1, 0, 2, 3, 2, 3, 4, 5, 4,  # expeditions
    0, 2, 4,                    # mesa, vault, fen skirmishes
)
# Shadow, earth, light: deliberately close-valued earth tones so units read.
PIGMENTS = (
    ((88,57,40), (143,105,72), (191,151,108)),
    ((57,76,48), (100,124,75), (154,159,106)),
    ((67,76,83), (111,124,130), (180,190,190)),
    ((41,65,49), (75,102,70), (137,153,108)),
    ((49,67,68), (83,112,103), (150,174,145)),
    ((64,69,52), (112,127,78), (174,169,108)),
    ((65,88,105), (117,151,168), (188,215,219)),
)


def scenic_palette(site):
    dark, mid, light = PIGMENTS[ECOSYSTEMS[site]]
    def mix(a, b, t):
        return tuple(round((x*(1-t)+y*t)/8)*8 for x,y in zip(a,b))
    return [(0,0,0)] + [mix(dark,mid,t) for t in (.08,.18,.28,.38,.48,.58,.68,.78)] + [mix(mid,light,t) for t in (.08,.20,.32,.44,.56,.72,.90)]


