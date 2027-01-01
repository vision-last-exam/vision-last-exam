def accept(key, fields, gt):
    return fields == gt['rows'][key]


def evaluate(source, gt):
    if source.is_symlink() or not source.is_file() or source.stat().st_size > 8192:
        return {}
    data = [r.split() for r in source.read_text('utf-8').splitlines() if r.strip()]
    if len(data) != len(gt['rows']) or {r[0] for r in data} != gt['rows'].keys():
        return {}
    return {k: bool(accept(k, fields, gt)) for k, *fields in data}


if __name__ == '__main__':
    import json
    import sys
    from pathlib import Path
    source, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    gold = json.loads(Path(__file__).with_name('gt.json').read_text())
    try:
        scores = evaluate(source, gold)
    except (OSError, ValueError, TypeError, ArithmeticError, IndexError, KeyError):
        scores = {}
    reward = int(bool(scores) and all(scores.values()))
    report = {'reward': reward, 'scores': scores}
    (out / 'report.json').write_text(json.dumps(report) + '\n')
    (out / 'reward.txt').write_text(str(reward) + '\n')
