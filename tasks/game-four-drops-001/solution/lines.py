"""Keep the chronological index and colour of each disc."""
def first_line(drops):
    columns = [[] for _ in range(7)]
    for move, (colour, slot) in enumerate(drops, 1):
        x = slot - 1
        y = len(columns[x])
        assert 0 <= x < 7 and y < 6
        columns[x].append((colour, move))
        winners = set()
        # Only the new disc can complete a new line.
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            for start in range(-3, 1):
                ids = []
                for k in range(start, start + 4):
                    u, v = x + k * dx, y + k * dy
                    if not (0 <= u < 7 and 0 <= v < len(columns[u])):
                        break
                    c, number = columns[u][v]
                    if c != colour:
                        break
                    ids.append(number)
                if len(ids) == 4:
                    winners.update(ids)
        if winners:
            return sorted(winners)
    return []
