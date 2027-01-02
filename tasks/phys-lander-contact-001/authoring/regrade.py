"""Regrade the archived submissions against the exact inputs in each manifest."""
from pathlib import Path
import hashlib
import json
import runpy

HERE = Path(__file__).resolve().parent
TASK = HERE.parent
ASSETS = TASK/'environment/assets'


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def replay():
    trials = json.loads((HERE/'runs.json').read_text(encoding='utf-8'))['trials']
    grade = runpy.run_path(str(TASK/'tests/evaluate.py'))['grade']
    question = {'instruction.md':digest(TASK/'instruction.md')}
    media = {'workspace/'+p.relative_to(ASSETS).as_posix():digest(p)
             for p in ASSETS.rglob('*') if p.is_file()}
    auxiliary = {k:v for k,v in media.items() if k.endswith(('.json','.txt','.csv'))}
    expected = dict(prompt=question, auxiliary={**question,**auxiliary},
                    visual={**question,**media})
    scores = []
    for item in trials:
        answer = HERE/item['answer']
        if item['files'] != expected[item['mode']] or item['answer_sha256'] != digest(answer):
            raise ValueError(f'Input or prediction changed for {answer.name}')
        score, result = grade(answer)
        if score != item['reward'] or result != item['metrics']:
            raise ValueError(f'Grade changed for {answer.name}')
        scores.append(dict(file=answer.name, mode=item['mode'], reward=score, metrics=result))
    return scores


if __name__=='__main__':
    print(json.dumps(replay(), indent=2))
