"""Branch on every remaining partner and also permit each mark to stand alone."""
from functools import lru_cache

def enumerate_all(ids, possible, can_coexist):
    # At the first unused mark, either leave it single or try every remaining mate.
    # Never prefer a strong link over a weak one. Return one witness and the exact count.
    @lru_cache(None)
    def visit(remaining, alone):
        if not remaining:
            return 1, ()
        i, *rest = remaining
        ways, example = 0, ()
        if all(can_coexist[i,j] for j in alone):
            ways, tail = visit(tuple(rest), alone+(i,))
            if ways:
                example = ((i,),) + tail
        for j in rest:
            if possible[i,j]:
                n, tail = visit(tuple(k for k in rest if k != j), alone)
                if n and not ways:
                    example = ((i,j),) + tail
                ways += n
        return ways, example
    total, answer = visit(tuple(range(len(ids))), ())
    partition = dict(pairs=[[ids[i] for i in group] for group in answer if len(group)==2],
                     singles=[ids[group[0]] for group in answer if len(group)==1])
    return total, partition

def alternative_counts(ids, near, r, m, gap, weak_gap):
    singles = ~near | weak_gap.any(0)
    eligible = near & ~gap.any(0)
    rules = {
        'two_frames_either_detector': eligible & ((r|m).sum(0)>=2),
        'one_frame_per_detector': eligible & r.any(0) & m.any(0),
        'one_frame_one_detector_control': eligible & (r|m).any(0)
    }
    return {key: enumerate_all(ids, candidate, singles) for key,candidate in rules.items()}
