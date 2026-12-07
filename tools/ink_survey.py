"""Meridian frontier-utility silhouettes, authored for the 48x40 ink canvas."""


def draw(c, kind, key, g, h, recoil):
    """Draw one Meridian craft; pose keys articulate machinery, not decoration."""
    I, S, M, L, A = c.ink, c.shade, c.mid, c.light, c.accent
    low, steel, glint, cool = c.low, c.steel, c.glint, c.cool
    # Locomotion changes stance and mechanism throughout the ten-frame belt cycle.
    stride = (key - 1) if 1 <= key <= 10 else 0
    phase = stride % 5
    lift = (0, 1, 2, 1, 0)[phase]
    settle = (0, -1, 0, 1, 0)[phase]

    if kind == 0:                         # swept-fork VTOL
        # Rear/near fork first, then far fork; the central fuselage bridges both.
        c.poly([(11,25+h),(17,23+h),(24,25),(20,29+h),(11,30+h)], low)
        c.poly([(25,25),(31,22+g),(38,22+g),(36,25+g),(30,28)], S)
        c.poly([(27,23+g),(33,22+g),(36,23+g),(31,25+g)], steel, False)
        c.line([(29,24+g),(35,23+g)], glint)
        # Pivoting lift nozzles visibly cant with each gait or combat state.
        for x, y, d in ((13,27+h,g), (35,24+g,h)):
            c.oval((x-2,y-2,x+2,y+2), I)
            c.oval((x-1,y-1,x+1,y+1), A, False)
            c.line([(x,y),(x+d//2,y+3)], L, 2)
            c.line([(x+d//2-1,y+3),(x+d//2+1,y+3)], cool)
        c.poly([(16,25),(21,19+lift),(29,18+lift),(35,22+settle),(33,27),(27,30),(19,29)], M)
        c.poly([(18,24),(22,20+lift),(28,19+lift),(32,22),(27,23),(22,27)], L, False)
        c.poly([(22,21+lift),(27,20+lift),(30,22),(27,24),(23,23)], cool, False)
        c.line([(23,21+lift),(27,20+lift),(29,22)], glint)
        c.poly([(27,23),(32,22),(35,24),(32,26),(28,26)], A)
        c.line([(29,24),(32,23),(34,24)], L)
        # Gunmetal belly, copper fittings, and deployment struts.
        c.poly([(19,28),(27,29),(31,27),(29,30),(22,31)], S)
        c.line([(20,28),(16,31+h),(13,31+h)], I, 2)
        c.line([(30,27),(33,29+g),(37,29+g)], I, 2)
        c.oval((16,30+h,18,32+h), A); c.oval((34,28+g,36,30+g), steel)
        if key == 12:
            c.line([(30,24),(38+recoil,21)], I, 3); c.line([(30,23),(38+recoil,20)], A)
        elif key == 14:
            c.poly([(20,23),(24,20),(29,21),(26,24),(22,25)], steel)
            c.line([(18,27),(15,29),(17,31)], I, 2)
        elif key == 11:
            c.line([(14,28),(11,28),(9,30)], I, 2)
            c.line([(35,25),(39,23),(39,26)], I, 2)
        elif key == 13:
            c.line([(19,24),(23,18),(28,17)], L, 2)
            c.line([(30,25),(34,18),(38,17)], cool)
        elif key == 15:
            c.poly([(26,26),(30,24),(32,25),(30,28)], S)
            c.line([(16,29),(14,32),(12,32)], A)

    elif kind == 1:                       # articulated armored crawler
        # Two distinct belt loops with independently advancing bright tread bars.
        for y, shift, length in ((29+g//2, g, 20), (32+h//2, h, 17)):
            x0 = 12 if y < 31 else 17
            c.poly([(x0,y-2),(x0+3,y-4),(x0+length-2,y-3),(x0+length,y-1),
                    (x0+length-3,y+2),(x0+2,y+2)], I)
            c.poly([(x0+2,y-2),(x0+4,y-3),(x0+length-3,y-2),(x0+length-2,y),
                    (x0+3,y+1)], low, False)
            for t in range(5):
                x = x0 + 3 + ((t*4 + shift + 20) % (length-6))
                c.line([(x,y-2),(x+1,y-1)], glint if t % 2 == 0 else L)
            c.oval((x0+3,y-2,x0+6,y+1), steel)
            c.oval((x0+length-7,y-2,x0+length-4,y+1), S)
        # Suspension arms exposed between upper hull and near-side belt.
        for x, dy in ((18,g),(24,h),(30,g)):
            c.line([(x,25),(x+1,28+dy//2),(x+3,30+dy//2)], I, 2)
            c.oval((x,27+dy//2,x+2,29+dy//2), A, False)
        c.poly([(12,25),(15,21),(21,20),(24,22),(31,20),(36,22),(38,25),
                (34,28),(25,27),(19,29),(14,28)], M)
        c.poly([(14,24),(17,21),(22,21),(24,24),(19,26),(14,26)], L, False)
        c.poly([(25,22),(30,21),(35,23),(33,25),(27,25)], steel, False)
        c.line([(15,23),(19,21),(22,22)], glint)
        # Offset industrial turret and visibly recoiling barrel.
        c.oval((21,18,29,24), I)
        c.oval((22,18,28,22), S)
        c.poly([(23,19),(27,18),(29,20),(27,22),(23,22)], L, False)
        c.line([(26,20),(35+recoil,18)], I, 3)
        c.line([(26,19),(35+recoil,17)], A if key in (12,14) else steel, 1)
        c.oval((34+recoil,16,37+recoil,19), cool)
        c.line([(18,25),(22,26),(24,25)], A)
        if key == 11:
            c.line([(17,26),(13,25),(11,23)], I, 2)
            c.line([(32,23),(37,21),(39,22)], L)
        elif key == 12:
            c.poly([(13,22),(18,20),(21,22),(18,25),(14,25)], A)
            c.line([(19,19),(18,17),(16,17)], glint)
        elif key == 13:
            c.line([(18,21),(15,18),(12,19)], cool, 2)
            c.oval((10,17,13,20), A)
        elif key == 14:
            c.line([(21,20),(24,17),(27,18)], steel, 2)
            c.line([(25,20),(28,23),(32,23)], I, 2)
        elif key == 15:
            c.poly([(14,23),(20,21),(25,22),(24,25),(18,26)], S)
            c.line([(22,24),(20,27),(16,28)], A)

    elif kind == 2:                       # Horizon Array survey mast
        # Low four-point service chassis and exposed stabilizer feet.
        c.poly([(13,29+g//2),(19,26),(31,26+h//2),(37,29),(30,33),(17,32)], low)
        c.poly([(17,28),(22,27),(31,28),(33,30),(27,31),(18,30)], M, False)
        c.poly([(18,29),(24,29),(27,30),(21,30)], L, False)
        for x, y, delta in ((15,29,g),(34,29,h),(21,31,h),(29,31,g)):
            c.line([(x,y),(x-2,y+3+delta//2)], I, 2)
            c.oval((x-4,y+2+delta//2,x-2,y+4+delta//2), steel)
        # Rack and ladder rail remain separate from the telescoping spar.
        c.line([(19,27),(18,21),(21,18),(26,17)], I, 2)
        c.line([(21,27),(20,21),(23,18),(28,17)], L)
        for y in (21,23,25):
            c.line([(19,y),(22,y)], A)
        c.poly([(20,25),(25,22),(31,23),(34,26),(29,29),(23,28)], S)
        c.poly([(22,25),(26,23),(30,24),(31,26),(26,27)], L, False)
        c.line([(25,24),(29,24)], glint)
        # Survey spar telescopes farther during deployment and recoils into rack.
        end = 38 + (2 if key in (11,13) else 0) + recoil
        base = 27 + (g if key in (11,13) else 0)
        c.line([(27,24),(end,base-7)], I, 3)
        c.line([(27,23),(end,base-8)], steel, 2)
        c.line([(28,23),(end-2,base-8)], L)
        c.line([(30,23),(31,20),(33,19),(35,20)], A)
        c.oval((end-2,base-9,end+1,base-6), cool)
        c.oval((end-1,base-8,end,base-7), glint, False)
        # Copper counterweight slides in the opposite direction.
        cw = 21 - (2 if key in (11,13) else 0) + h
        c.poly([(cw-2,19),(cw+2,18),(cw+4,20),(cw+1,22),(cw-2,21)], A)
        c.line([(cw-1,19),(cw+2,19)], L)
        if key == 12:
            c.line([(28,23),(39+recoil,16)], I, 2)
            c.oval((38+recoil,15,40+recoil,17), A)
        elif key == 14:
            c.line([(24,24),(27,21),(30,22)], I, 2)
            c.poly([(17,24),(20,22),(23,23),(22,26)], steel)
        elif key == 15:
            c.line([(28,25),(31,28),(35,28)], A, 2)
            c.line([(20,27),(16,28),(14,30)], S)

    elif kind == 3:                       # Patchwing medevac
        # Four lifted nacelles in unequal depth; paired ducts spin counterwise.
        for x,y,spin in ((13,22,g),(34,20,-h),(17,27,-h),(31,26,g)):
            c.oval((x-4,y-3,x+4,y+3), I)
            c.oval((x-3,y-2,x+3,y+2), steel)
            c.oval((x-2,y-1,x+2,y+1), low)
            c.line([(x-3,y),(x+3,y)], glint)
            c.line([(x,y-2),(x+spin//2,y+2)], A)
            c.oval((x-1+spin//2,y-1,x+1+spin//2,y+1), L, False)
            c.line([(x,y+2),(x,y+4)], I, 2)
        # Tapered wing plates: near wing overlaps the medical cabin and belly.
        c.poly([(23,23),(17,20),(10,17+g//2),(13,23),(20,26)], S)
        c.poly([(25,22),(31,18),(39,16+h//2),(36,22),(29,25)], M)
        c.poly([(14,19),(19,22),(21,24),(16,22)], L, False)
        c.line([(32,20),(37,17+h//2)], glint)
        c.poly([(18,23),(21,19),(27,18),(32,21),(31,27),(26,30),(20,28)], M)
        c.poly([(20,22),(23,19),(27,19),(29,21),(25,23),(21,25)], L, False)
        c.poly([(22,20),(25,19),(28,20),(26,22),(23,22)], cool, False)
        c.line([(22,20),(25,19)], glint)
        # Clearly readable rescue belly pod and winch, with canopy-side markings.
        c.poly([(21,27),(27,27),(30,30),(28,33),(22,32),(19,30)], I)
        c.poly([(22,28),(27,28),(29,30),(27,31),(22,31)], L, False)
        c.line([(23,29),(27,29)], A, 2)
        c.line([(25,31),(25,34+lift),(25+g//2,35+lift)], steel, 2)
        c.oval((24+g//2,34+lift,26+g//2,36+lift), cool)
        c.line([(30,24),(33,26),(32,28)], A)
        if key == 11:
            c.line([(22,27),(18,29),(15,32)], I, 2)
            c.oval((14,31,16,33), L)
        elif key == 12:
            c.line([(18,23),(13+recoil,20),(11+recoil,18)], I, 2)
            c.line([(32,22),(38+recoil,18),(40+recoil,17)], I, 2)
        elif key == 13:
            c.line([(24,26),(22,31),(20,33)], L, 2)
            c.oval((19,32,21,34), A)
        elif key == 14:
            c.poly([(21,24),(24,22),(28,23),(27,26),(23,26)], steel)
            c.line([(22,27),(19,29),(18,32)], I, 2)
        elif key == 15:
            c.line([(20,26),(17,29),(14,29)], A, 2)
            c.line([(30,25),(33,27),(36,26)], cool, 2)

    elif kind == 4:                       # broad Beacon Ram
        # Wide undercarriage, split runners, and industrial suspension exposed.
        c.poly([(10,29+g//2),(15,26),(33,26+h//2),(39,29),(34,33),(15,33)], I)
        c.poly([(12,29+g//2),(16,27),(32,27+h//2),(36,29),(32,31),(17,31)], low, False)
        for x, shift in ((15,g),(21,h),(28,g),(34,h)):
            c.line([(x,25),(x+shift//2,28),(x+shift//2,31)], steel, 2)
            c.oval((x-1+shift//2,28,x+1+shift//2,30), A, False)
        for x in (13,18,24,30,35):
            c.line([(x+g,29),(x+1+g,30)], glint)
        # Forward wedge ram, asymmetric upper armor and copper side cheeks.
        c.poly([(11,24),(17,21),(29,20),(35,22),(40+recoil,26),(36,29),
                (27,29),(22,27),(15,29),(10,27)], M)
        c.poly([(13,24),(18,22),(26,21),(31,23),(27,25),(19,25),(15,27)], L, False)
        c.poly([(29,22),(35,23),(38+recoil,26),(33,27),(29,26)], S)
        c.poly([(36,23),(40+recoil,26),(36,28),(33,26)], A)
        c.line([(35,24),(38+recoil,26),(35,27)], glint)
        # Piston pair compresses on impact and extends into the charge stance.
        piston = 2 if key == 11 else (-2 if key == 14 else recoil)
        for x,y in ((19,27),(29,27)):
            c.line([(x,y),(x+2,y+2+piston//2)], I, 3)
            c.line([(x,y),(x+2,y+2+piston//2)], steel)
            c.oval((x+1,y+1+piston//2,x+3,y+3+piston//2), A)
        c.poly([(21,20),(26,17+lift),(31,19),(32,23),(27,25),(22,23)], S)
        c.poly([(23,20),(26,18+lift),(29,20),(27,22),(24,22)], steel, False)
        c.oval((25,19+lift,27,21+lift), cool, False)
        c.line([(21,25),(25,26),(29,25)], A)
        if key == 11:
            c.line([(14,27),(10,26),(8,24)], I, 2)
            c.poly([(33,22),(37,21),(39,23),(36,24)], L)
        elif key == 12:
            c.line([(34,24),(40+recoil,21)], I, 3)
            c.line([(34,23),(40+recoil,20)], A)
        elif key == 13:
            c.poly([(11,23),(16,20),(20,21),(17,24)], cool)
            c.line([(31,22),(37,20),(39,21)], glint, 2)
        elif key == 14:
            c.poly([(17,23),(23,21),(27,22),(25,25),(19,26)], steel)
            c.line([(22,23),(26,25),(30,25)], A, 2)
        elif key == 15:
            c.poly([(13,25),(19,22),(23,23),(21,27),(15,28)], S)
            c.line([(29,28),(33,31),(37,30)], A, 2)
