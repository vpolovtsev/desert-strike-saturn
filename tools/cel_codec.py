"""Byte-oriented LZ codec shared by asset tools and Saturn cel loaders."""


def encode(src):
    """Greedy deterministic LZ stream; literals 1..128, matches 4..130."""
    data = bytes(src)
    chains = {}
    out = bytearray()
    literals = bytearray()
    pos = 0

    def flush_literals():
        while literals:
            n = min(128, len(literals))
            out.append(n - 1)
            out.extend(literals[:n])
            del literals[:n]

    while pos < len(data):
        best_len = best_dist = 0
        if pos + 3 < len(data):
            key = data[pos:pos + 3]
            for prior in reversed(chains.get(key, ())[-64:]):
                distance = pos - prior
                if distance > 65535:
                    break
                length = 3
                limit = min(130, len(data) - pos)
                while length < limit and data[prior + length] == data[pos + length]:
                    length += 1
                if length >= 4 and length > best_len:
                    best_len, best_dist = length, distance
                    if length == limit:
                        break
        if best_len:
            flush_literals()
            out.append(128 + best_len - 3)
            out.extend(best_dist.to_bytes(2, "big"))
            end = pos + best_len
            for index in range(pos, end):
                if index + 3 < len(data):
                    key = data[index:index + 3]
                    chain = chains.setdefault(key, [])
                    chain.append(index)
                    while chain and index - chain[0] > 65535:
                        del chain[0]
            pos = end
        else:
            literals.append(data[pos])
            if pos + 3 < len(data):
                key = data[pos:pos + 3]
                chain = chains.setdefault(key, [])
                chain.append(pos)
                while chain and pos - chain[0] > 65535:
                    del chain[0]
            pos += 1
            if len(literals) == 128:
                flush_literals()
    flush_literals()
    return bytes(out)


def encode_min(src):
    """Encode a minimum-byte LZ stream, including overlapping matches."""
    data = bytes(src)
    size = len(data)
    matches = [(0, 0)] * size

    for pos in range(1, size - 2):
        # A match may extend beyond pos: the decoder copies overlapping
        # references one byte at a time. Limit the starting position to
        # before pos while allowing the search itself to cross that point.
        start = max(0, pos - 65535)
        low, high = 3, min(130, size - pos)
        best_len = best_pos = 0
        while low <= high:
            length = (low + high) // 2
            prior = data.rfind(data[pos:pos + length], start, pos + length - 1)
            if prior >= 0:
                best_len, best_pos = length, prior
                low = length + 1
            else:
                high = length - 1
        if best_len:
            matches[pos] = (best_len, pos - best_pos)

    costs = [0] * (size + 1)
    choices = [None] * size
    for pos in range(size - 1, -1, -1):
        best_cost = 2 * size + 1
        best_choice = None
        for length in range(1, min(128, size - pos) + 1):
            cost = length + 1 + costs[pos + length]
            if cost < best_cost:
                best_cost = cost
                best_choice = (length, 0)
        match_len, distance = matches[pos]
        for length in range(3, match_len + 1):
            cost = 3 + costs[pos + length]
            if cost < best_cost:
                best_cost = cost
                best_choice = (length, distance)
        costs[pos] = best_cost
        choices[pos] = best_choice

    out = bytearray()
    pos = 0
    while pos < size:
        length, distance = choices[pos]
        if distance:
            out.append(128 + length - 3)
            out.extend(distance.to_bytes(2, "big"))
        else:
            out.append(length - 1)
            out.extend(data[pos:pos + length])
        pos += length
    return bytes(out)


def decode(data, expected, word_padded=False):
    out = bytearray()
    pos = 0
    while pos < len(data) and len(out) < expected:
        tag = data[pos]
        pos += 1
        if tag < 128:
            length = tag + 1
            if pos + length > len(data):
                raise ValueError("truncated literal in cel stream")
            out.extend(data[pos:pos + length])
            pos += length
        else:
            length = tag - 128 + 3
            if pos + 2 > len(data):
                raise ValueError("truncated reference in cel stream")
            distance = int.from_bytes(data[pos:pos + 2], "big")
            pos += 2
            if not distance or distance > len(out):
                raise ValueError("invalid reference in cel stream")
            for _ in range(length):
                out.append(out[-distance])
        if len(out) > expected:
            raise ValueError("cel stream expands beyond expected dimensions")
    if len(out) != expected:
        raise ValueError("cel stream did not expand to expected dimensions")
    if pos!=len(data) and not (word_padded and pos&1 and data[pos:]==b'\0'):
        raise ValueError("trailing bytes in cel stream")
    return bytes(out)
