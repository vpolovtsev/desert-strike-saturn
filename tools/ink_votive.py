"""Five original Court chassis, drawn as indexed 48x40 sprites."""


def draw(c, kind, key, g, h, recoil):
    """Paint one Court chassis. Caller owns the canvas and motion phase."""
    I, S, M, L, A = c.ink, c.shade, c.mid, c.light, c.accent
    low, steel, glint, cool = c.low, c.steel, c.glint, c.cool
    # Shadowed levitation vanes and the porcelain undercarriage establish depth.
    c.poly([(16,29),(19,32),(24,33),(29,32),(33,29),(30,31),(24,32),(19,31)], low)
    c.line([(19,34),(23,35),(28,34)], steel, 1)

    if kind == 0:  # Halo Guard: hollow heart inside a floating crescent shield.
        # Crescent is deliberately a broad, dark enamel ring, not a badge.
        cx, cy = 24 + g, 22 + h
        c.poly([(12+g,16+h),(16+g,12+h),(25+g,11+h),(34+g,15+h),
                (37+g,21+h),(34+g,27+h),(27+g,30+h),(20+g,28+h),
                (27+g,25+h),(31+g,21+h),(29+g,16+h),(24+g,14+h),
                (18+g,16+h),(15+g,22+h),(18+g,27+h),(13+g,25+h),(11+g,21+h)], I)
        c.poly([(14+g,16+h),(18+g,13+h),(25+g,12+h),(33+g,16+h),
                (35+g,21+h),(32+g,26+h),(27+g,28+h),(23+g,26+h),
                (29+g,23+h),(32+g,20+h),(29+g,15+h),(24+g,13+h),
                (19+g,15+h),(16+g,20+h),(17+g,24+h),(13+g,22+h)], M, False)
        c.poly([(13+g,16+h),(17+g,13+h),(23+g,12+h),(28+g,14+h),
                (23+g,14+h),(19+g,16+h),(16+g,20+h),(14+g,23+h),(12+g,21+h)], L, False)
        # Open, draped porcelain petals hang around a genuinely hollow center.
        c.poly([(18,22+h),(20,18+h),(24,17+h),(27,19+h),(25,20+h),(23,19+h),(21,20+h),(20,24+h)], cool)
        c.poly([(28,18+h),(31,20+h),(32,24+h),(29,27+h),(27,25+h),(29,23+h)], steel)
        c.poly([(19,24+h),(22,21+h),(25,21+h),(28,24+h),(26,29+h),(23,30+h),(21,27+h)], S)
        c.poly([(20,23+h),(23,21+h),(26,22+h),(27,24+h),(24,23+h),(22,24+h),(21,27+h)], L, False)
        c.oval((22+g,23+h,26+g,27+h), I)
        c.oval((23+g,24+h,25+g,26+h), A, False)
        c.line([(15+g,19+h),(17+g,17+h),(19+g,16+h)], glint)
        c.line([(29,27+h),(31,25+h),(32,23+h)], steel)
        c.oval((18+g,29+h,20+g,31+h), A, False)

    elif kind == 1:  # Vesper Harp: asymmetric frame, ten-step strings and ripples.
        # Tall sweeping frame, thick on the shadow side and porcelain on its lip.
        c.poly([(12+g,30),(15+g,22+h),(19+g,15+h),(25+g,12+h),(32+g,14+h),
                (36+g,20+h),(35+g,28),(32+g,30),(33+g,21+h),(30+g,16+h),
                (25+g,14+h),(21+g,17+h),(17+g,24+h),(16+g,31)], I)
        c.poly([(14+g,28),(17+g,22+h),(21+g,16+h),(25+g,14+h),(30+g,16+h),
                (34+g,21+h),(33+g,26),(31+g,20+h),(28+g,17+h),(24+g,16+h),
                (21+g,19+h),(18+g,25+h),(16+g,30)], M, False)
        c.poly([(18+g,23+h),(21+g,17+h),(25+g,14+h),(28+g,15+h),(24+g,17+h),(21+g,21+h)], L, False)
        # Independent hands move the soundboard and the vibrating string field.
        c.poly([(17+g,25+h),(20+g,23+h),(25+g,24+h),(30+g,22+h),(33+g,24+h),
                (31+g,27+h),(26+g,27+h),(22+g,26+h),(18+g,28+h)], S)
        c.poly([(19+g,25+h),(23+g,24+h),(28+g,25+h),(31+g,23+h),(32+g,24+h),
                (29+g,26+h),(24+g,25+h),(20+g,27+h)], cool, False)
        for i in range(5):
            x = 20 + i*2 + (1 if i % 2 else 0)
            y0, y1 = 17+h+(i%2), 24+h+((i+key)%3-1)
            c.line([(x+g,y0),(x+g+(i%2),y1)], glint if (i+key)%3 == 0 else steel)
        # Pluck point and concentric, broken ripples visibly advance per beat.
        px, py = 25 + (key % 3)-1, 25 + h
        c.oval((px-1,py-1,px+1,py+1), A, False)
        r = 2 + ((key-1) % 4)
        c.line([(px-r,py-1),(px-r+1,py-r),(px,py-r-1)], cool)
        c.line([(px+r,py),(px+r-1,py+r),(px+1,py+r+1)], glint)
        c.oval((15+g,29,18+g,32), steel)

    elif kind == 2:  # Crown Lance: spear, moving stabilizer, massive counterweight.
        # Lance axis rises forward; bevel highlights keep the shaft dimensional.
        tip = 40 + recoil
        c.poly([(17,25),(tip-5,13+h),(tip,11+h),(tip-2,17+h),(23,29)], I)
        c.poly([(19,24),(tip-5,14+h),(tip-2,15+h),(25,27)], M, False)
        c.line([(21,24),(tip-4,14+h),(tip-2,13+h)], L)
        c.poly([(tip-5,13+h),(tip,11+h),(tip-2,16+h)], glint, False)
        # Three-pronged crown collar and a broad counterbalance at the rear.
        c.poly([(17,22),(21,22),(24,27),(21,30),(17,29),(19,26)], I)
        c.poly([(18,23),(21,23),(23,27),(21,28),(18,28),(20,26)], cool, False)
        c.line([(17,24),(13+g,21+h),(14+g,26+h),(19,27)], steel, 2)
        c.line([(20,23),(22+h,18+g),(24+h,21+g)], M, 2)
        c.poly([(11,27+h),(13,24+h),(17,24+h),(20,27+h),(17,31+h),(13,31+h)], I)
        c.poly([(12,27+h),(14,25+h),(17,26+h),(18,28+h),(16,30+h),(13,29+h)], M, False)
        c.poly([(12,27+h),(14,25+h),(16,26+h),(13,27+h)], L, False)
        c.oval((13,27+h,15,29+h), A, False)
        c.line([(15,32),(23,34),(30,32)], low, 2)
        c.line([(18,33),(23,34)], steel)

    elif kind == 3:  # Chime Warden: suspended segmented mantle and open bell.
        # Three separately articulated canted suspension struts.
        for idx, (x, lean) in enumerate(((17,g),(24,h),(31,-g))):
            c.line([(x,13+idx%2),(x+lean,20),(x+lean+(-2 if idx==0 else 2),25)], I, 3)
            c.line([(x,14+idx%2),(x+lean,20),(x+lean+(-2 if idx==0 else 2),24)], steel)
            c.oval((x-1,12+idx%2,x+1,14+idx%2), glint, False)
        # Mantle is built from overlapping dark enamel plates, each beveled.
        c.poly([(14+g,20+h),(17+g,16+h),(22+g,17+h),(22+g,24+h),(19+g,28+h),(15+g,26+h)], I)
        c.poly([(22+h,17+g),(27+h,16+g),(31+h,20+g),(30+h,27+g),(26+h,29+g),(22+h,25+g)], I)
        c.poly([(15+g,20+h),(18+g,17+h),(21+g,18+h),(21+g,23+h),(18+g,26+h),(16+g,25+h)], M, False)
        c.poly([(23+h,18+g),(27+h,17+g),(30+h,21+g),(29+h,25+g),(26+h,27+g),(23+h,24+g)], S, False)
        c.poly([(16+g,20+h),(18+g,18+h),(20+g,19+h),(18+g,20+h)], L, False)
        c.line([(24+h,19+g),(27+h,18+g),(29+h,21+g)], cool)
        # Bell flare has a clear aperture, inner rim and a freely swinging clapper.
        c.poly([(20,24+h),(22,22+h),(26,22+h),(29,25+h),(31,30+h),(28,32+h),
                (20,32+h),(17,30+h)], I)
        c.poly([(21,25+h),(23,24+h),(26,24+h),(29,27+h),(30,30+h),(27,31+h),
                (20,31+h),(18,30+h)], cool, False)
        c.line([(19,30+h),(22,31+h),(28,31+h),(30,30+h)], glint)
        c.oval((22,26+h,27,30+h), I)
        c.line([(24+g,26+h),(25+g,29+h),(26+g,30+h)], A, 2)
        c.oval((25+g,29+h,27+g,31+h), glint, False)
        c.line([(17,29),(15+g,31),(17,33)], steel)
        c.line([(31,28),(33+h,30),(31,33)], steel)

    else:  # Prism Fang: twin-jawed interceptor, layered ivory and glass.
        # Rear folded fins and shoulder shell establish the three-quarter body.
        c.poly([(13+g,22+h),(17+g,17+h),(22,19+h),(23,24+h),(18+g,27+h),(12+g,28+h)], I)
        c.poly([(15+g,22+h),(18+g,18+h),(21,20+h),(21,23+h),(17+g,26+h)], M, False)
        c.poly([(15+g,22+h),(18+g,18+h),(20,20+h),(17+g,21+h)], L, False)
        c.poly([(15-h,26+g),(10-h,24+g),(12-h,29+g),(18,30)], S)
        c.line([(13-h,25+g),(16,27)], glint)
        # Split ivory mandibles frame a dark, genuinely open bite.
        c.poly([(19,21+h),(23,18+h),(28,18+h),(33+recoil,21+h),(35+recoil,24+h),
                (31+recoil,25+h),(27,23+h),(23,24+h),(21,27+h),(17,25+h)], I)
        c.poly([(20,21+h),(24,19+h),(28,19+h),(32+recoil,21+h),(34+recoil,23+h),
                (30+recoil,23+h),(27,21+h),(23,22+h)], cool, False)
        c.poly([(19,24+h),(23,23+h),(27,24+h),(31+recoil,27+h),(34+recoil,28+h),
                (31+recoil,31+h),(27,29+h),(23,26+h),(20,27+h),(17,26+h)], S)
        c.poly([(20,25+h),(24,24+h),(27,25+h),(31+recoil,28+h),(33+recoil,28+h),
                (30+recoil,29+h),(27,27+h),(23,26+h)], L, False)
        c.poly([(24,22+h),(27,22+h),(29,24+h),(26,25+h),(23,24+h)], I)
        c.oval((24+g,23+h,27+g,25+h), A, False)
        c.line([(28,20+h),(31+recoil,22+h),(33+recoil,22+h)], glint)
        c.line([(27,28+h),(30+recoil,30+h),(32+recoil,30+h)], steel)
        c.oval((14+g,29,17+g,31), A, False)
