"""Five original indexed-pixel Choir chassis for the ink-fleet renderer."""


def draw(c, kind, key, g, h, recoil):
    """Draw one bearing-aware Choir unit into Canvas; keys 0..15 are distinct poses."""
    I, S, M, L, A = c.ink, c.shade, c.mid, c.light, c.accent
    # Locomotion levers change the actual joint endpoints; combat keys have
    # dedicated body/head/wing mechanics rather than decorative sparks.
    attack = key - 11 if key >= 11 else -1
    hit = recoil if key == 14 else 0
    if kind == 0:  # Tick: one broad armored six-leg ambusher.
        stride = (g, h, -g)
        for i, x in enumerate((15, 22, 29)):
            d = stride[i]
            c.line([(x,25),(x-5+d,29),(x-8+d,33)], I, 2)
            c.line([(x+1,25),(x-3+d,29),(x-6+d,33)], L)
            c.line([(x+8,25),(x+12-d,29),(x+14-d,33)], I, 2)
            c.line([(x+8,25),(x+12-d,29),(x+14-d,33)], S)
        c.poly([(13,22),(17,18),(27,17),(34,20),(37,24),(33,29),(24,31),(15,28),(11,25)], S)
        c.poly([(17,20),(22,18),(29,19),(33,22),(29,24),(20,23)], M)
        c.poly([(23,24),(30,22),(35,24),(32,27),(26,27)], L)
        for x in (19,24,29):
            c.poly([(x,24),(x+2,25),(x+1,27),(x-1,26)], I)
            c.line([(x,24),(x+1,25)], L)
        c.oval((34,21,37,24), A, False)
        c.line([(35,26),(39+recoil,29),(37,29)], I, 2)
        c.line([(34,27),(37,30),(36,31)], L)
        c.poly([(11,23),(8,21),(10,25)], I)
    elif kind == 1:  # Briar eel: rising S curve, ribbed length and whiskered head.
        rise = (0,0,0,0,0,0,-1,-3,-2,1,2,4,1,0,0,0)[key]
        c.poly([(10,29+h),(15,30),(19,27+g),(22,28),(26,25-h),(29,26),(33,22-rise),(37+recoil,20-rise),(36+recoil,25-rise),(32,27-rise),(29,30),(25,29),(21,32),(17,30),(13,33),(10,31)], S)
        c.poly([(13,28+h),(18,28+g),(21,26),(25,27-h),(29,24),(33,22-rise),(36+recoil,21-rise),(34,25-rise),(30,27),(27,28),(23,28),(19,31),(15,30)], M)
        for x,y in ((15,29+h),(20,28+g),(25,27-h),(30,25)):
            c.poly([(x-1,y-2),(x+2,y-3),(x+3,y+1),(x,y+2)], L)
            c.line([(x,y-1),(x+1,y)], I)
        c.oval((35+recoil,19-rise,39+recoil,23-rise), L)
        c.oval((37+recoil,20-rise,38+recoil,21-rise), A, False)
        c.line([(38+recoil,20-rise),(41+recoil,17-rise)], I)
        c.line([(38+recoil,21-rise),(41+recoil,24-rise)], I)
        c.line([(35,26),(36,31),(33,33)], I, 2)
    elif kind == 2:  # Blister pod: asymmetric membrane, claws and embedded cysts.
        swell = (0,0,1,0,-1,0,1,2,4,2,1,3,-3,-1,0,-1)[key]
        c.line([(16,28),(12+g,31),(10+g,34)], I, 2)
        c.line([(31,28),(35+h,31),(38+h,34)], I, 2)
        c.line([(21,30),(19-h,33),(18-h,35)], S, 2)
        c.poly([(13,26),(15,21),(21,18-swell),(28,17-swell),(35,20),(38,25),(35,30),(29,32),(20,31),(15,29)], S)
        c.poly([(16,25),(18,21),(24,19-swell),(30,20),(34,23),(32,27),(26,29),(19,28)], M)
        c.poly([(18,22),(22,19-swell),(29,19),(31,21),(26,23),(21,24)], L)
        for x,y,r in ((21,25,2),(28,24,2),(31,27,1),(24,28,1)):
            c.oval((x-r,y-r,x+r,y+r), A if (x,y)==(28,24) else S)
            c.oval((x-1,y-1,x,y), L, False)
        c.line([(17,24),(21,22),(24,22)], L)
        c.line([(35,25),(38+recoil,24),(40+recoil,26)], I, 2)
        c.line([(14,27),(11,26),(10,28)], L)
    elif kind == 3:  # Nurse moth: two differently foreshortened veined wings.
        flap = (0,0,1,2,1,0,-1,-2,1,2,3,4,-3,-1,1,0)[key]
        c.poly([(22,23),(16,20-flap),(10,16-flap),(11,22),(17,27),(23,28)], S)
        c.poly([(23,23),(18,20-flap),(12,17-flap),(14,22-flap),(20,26)], L)
        c.poly([(25,22),(29,17+flap//2),(37,14+flap//2),(36,21),(31,26),(25,27)], S)
        c.poly([(26,22),(31,18+flap//2),(35,16+flap//2),(33,21),(29,24)], M)
        for pts in ([(23,25),(17,22-flap),(12,18-flap)],[(23,25),(16,25),(12,22)],[(25,24),(31,19+flap//2),(36,15+flap//2)],[(26,24),(32,23),(35,20)]):
            c.line(pts, L)
        c.line([(24,25),(23,29),(26,31),(30,30)], I, 3)
        c.poly([(23,24),(26,22),(29,24),(28,27),(24,27)], M)
        c.poly([(23,24),(26,22),(28,23),(26,24)], L)
        c.oval((27,22,29,24), A, False)
        c.line([(24,23),(22,20),(21,19)], I)
        c.line([(27,23),(29,20),(30,19)], I)
        c.line([(27,28),(30,31),(32,32)], S)
    else:  # Rift stag: mantle mass, four load-bearing legs, antlers/rams.
        thrust = (0,0,0,0,0,0,0,1,2,1,0,4,-2,-1,0,1)[key]
        c.line([(17,25),(14+g,29),(12+g,34)], I, 3)
        c.line([(18,27),(19-h,30),(18-h,34)], S, 2)
        c.line([(29,26),(32+h,29),(34+h,34)], I, 3)
        c.line([(30,27),(29-g,30),(30-g,34)], L, 2)
        c.poly([(12,23),(16,18),(23,17),(29,19),(34,22),(33,27),(28,30),(19,29),(14,27)], S)
        c.poly([(15,22),(19,19),(24,19),(28,21),(26,24),(20,25),(15,24)], M)
        c.poly([(16,20),(21,18),(26,19),(29,21),(24,21),(20,22)], L)
        c.poly([(27,20),(32,19),(36+thrust,21),(38+thrust,24),(34,26),(29,24)], M)
        c.poly([(31,20),(35+thrust,20),(37+thrust,22),(34,22)], L)
        c.line([(31,20),(29,16),(26,14),(25,16),(26,18)], I, 2)
        c.line([(34,20),(36,17),(39,16),(38,18),(36,19)], I, 2)
        c.oval((36+thrust,21,38+thrust,23), A, False)
        c.line([(13,26),(10,29),(11,31)], L, 2)
        c.line([(33,25),(37+recoil,27),(39+recoil,26)], I, 2)
