"""Site-seeded, periodic material geography and locally graded inks.

Masks are sampled on a torus: sweeps and joining tributaries cross tile edges
without an artificial seam. Material zero leaves the existing bedform intact.
"""
import math
import random
import numpy as np
from planet_ecology import ECOSYSTEMS, PIGMENTS

# Three pigments per ecosystem, in the material-ID order used by the runtime.
MATERIALS = (
    ((104,75,51),(133,69,45),(205,175,124)), # arroyo, ferric shelf, sand
    ((117,145,80),(112,86,58),(57,108,108)), # meadow, cut, stream
    ((112,118,111),(112,155,173),(211,220,216)),
    ((126,143,92),(55,105,99),(54,78,51)),
    ((35,65,83),(105,70,112),(80,154,138)),
    ((159,89,62),(89,130,79),(177,161,110)),
    ((100,159,185),(50,105,119),(218,231,228)),
)
# Contrasting second materials for the sculpted silhouettes' indices 12..15.
ACCENTS = ((222,178,111),(190,188,115),(219,229,225),(170,183,119),
           (174,117,167),(172,191,117),(210,232,237))


def blend(a, b, t):
    return tuple(max(0, min(248, round((x*(1-t)+y*t)/8)*8)) for x,y in zip(a,b))


def stamp_palette(site):
    family=ECOSYSTEMS[site]; dark,mid,light=PIGMENTS[family]
    grade=((site*37)%17-8,(site*23)%13-6,(site*19)%15-7)
    def graded(color):
        return tuple(max(0,min(248,c+d)) for c,d in zip(color,grade))
    dark,mid,light=map(graded,(dark,mid,light))
    # Index 1 is the contact shadow; 2 is its softer bounce. 12..15 are
    # a separate material, not simply more steps of the main gradient.
    accent=ACCENTS[family]
    return [(0,0,0),blend(dark,(20,25,27),.42),blend(dark,mid,.18)] + [
        blend(dark,mid,t) for t in (.08,.22,.36,.50,.64,.78,.92)] + [
        blend(mid,light,.35),blend(mid,light,.72),blend(mid,accent,.28),
        blend(mid,accent,.55),blend(mid,accent,.80),blend(accent,light,.30)]


def material_ramps(site, signature):
    family=ECOSYSTEMS[site]
    # Grade each material toward the dispatch's own light without erasing hue.
    light=signature[2]
    ramps=[]
    for pigment in MATERIALS[family]:
        local=blend(pigment,light,.12)
        dark=blend(local,(18,25,28),.53)
        bright=blend(local,light,.38)
        ramps.append([blend(dark,local,i/8) for i in range(8)] +
                     [blend(local,bright,(i+1)/8) for i in range(8)])
    return ramps


def mask(site):
    rng=random.Random(8821+site*1069)
    y,x=np.mgrid[:128,:256]
    u=x*(2*math.pi/256); v=y*(2*math.pi/128)
    p=[rng.uniform(0,2*math.pi) for _ in range(8)]
    # Warped periodic coordinates: an oblique river and a branching sweep
    # share a centerline, with soft, connected shelf and island shapes.
    warp=.48*np.sin(v+p[0])+.18*np.sin(2*v+p[1])+.13*np.sin(u+v+p[2])
    river=np.sin(u+warp+p[3])
    tributary=np.sin(u+v+.30*np.sin(v+p[4])+p[3])
    shelf=np.sin(v+.52*np.sin(u+p[5])+p[6])+.30*np.sin(u-v+p[7])
    islands=np.sin(u-v+p[1])+.42*np.cos(2*u+v+p[2])
    out=np.zeros((128,256),dtype=np.uint8)
    out[shelf > .54 + .12*math.sin(site)]=2
    out[(shelf < -.62 + .10*math.cos(site)) & (islands > -.45)]=3
    width=.18+.025*(site%4)
    channel=(np.abs(river)<width) | ((np.abs(tributary)<width*.48) & (river<.35))
    # Break the channel into occasional islands; banks are the surrounding
    # shelf material rather than speckled noise.
    out[channel & (islands < 1.10)]=1
    return out


def pack_strip(mask_array, strip):
    a=mask_array[strip*32:(strip+1)*32]
    return ((a[:,0::4]<<6)|(a[:,1::4]<<4)|(a[:,2::4]<<2)|a[:,3::4]).tobytes()
