#!/usr/bin/env python3
'''Regression controls for ambiguous identifiers and malformed Unicode labels.'''
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

TASK = Path(__file__).resolve().parents[2]
MAP = 'predictions'
ALIAS = 'q_01.jpg'
WRONG = 'A'
LABEL_PREFIX = 'group_'


class PredictionSchema(unittest.TestCase):
    def test_cases(self):
        source = (TASK / 'solution/solve.sh').read_text(encoding='utf-8')
        # Parse the bundled oracle's here-document, without revealing it in the tests.
        oracle = json.JSONDecoder().raw_decode(source[re.search(r'^\{', source, re.M).start():])[0]
        mapping = oracle[MAP]
        key = next(iter(mapping))
        good = mapping[key]
        wrong = WRONG if WRONG != good else next(v for v in mapping.values() if v != good)
        cases = []
        def add(name, obj, expected):
            cases.append((name, json.dumps(obj), expected))
        add('oracle', oracle, 1)
        add('unique existing alias', {MAP: {ALIAS: LABEL_PREFIX + good, **{k: v for k, v in mapping.items() if k != key}}}, 1)
        add('wrong valid label', {MAP: {**mapping, key: wrong}}, 0)
        add('alias wrong first', {MAP: {ALIAS: wrong, **mapping}}, 0)
        add('alias wrong last', {MAP: {**mapping, ALIAS: wrong}}, 0)
        add('redundant alias', {MAP: {**mapping, ALIAS: good}}, 0)
        literal = json.dumps(mapping)
        duplicate = json.dumps(key) + ': ' + json.dumps(wrong)
        cases.append(('duplicate literal wrong first', '{"' + MAP + '": {' + duplicate + ',' + literal[1:] + '}', 0))
        cases.append(('duplicate literal wrong last', '{"' + MAP + '": ' + literal[:-1] + ',' + duplicate + '}}', 0))
        add('null mapping', {MAP: None}, 0)
        add('list value', {MAP: {**mapping, key: [good]}}, 0)
        add('object value', {MAP: {**mapping, key: {'guess': good}}}, 0)
        add('escaped lone surrogate', {MAP: {**mapping, key: '\ud800'}}, 0)
        add('missing key', {MAP: {k: v for k, v in mapping.items() if k != key}}, 0)
        cases.extend([('malformed JSON', '{', 0), ('missing answer', None, 0)])
        # Exercise the official shell wrapper where Bash is present; otherwise
        # exercise exactly the same evaluator CLI arguments and output contract.
        bash = shutil.which('bash')
        for name, answer, expected in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as td:
                root = Path(td)
                log = root / 'log'
                log.mkdir()
                pred = root / 'answer.json'
                if answer is not None:
                    pred.write_text(answer, encoding='utf-8')
                if bash and os.name != 'nt':
                    env = dict(os.environ, VLE_WORKSPACE_DIR=str(root), VLE_LOG_DIR=str(log),
                               VLE_PYTHON=sys.executable)
                    run = subprocess.run([bash, str(TASK / 'tests/test.sh')], env=env,
                                         capture_output=True, text=True, encoding='utf-8', errors='replace')
                else:
                    run = subprocess.run([sys.executable, str(TASK / 'tests/evaluate.py'),
                                          '--gt', str(TASK / 'tests/gt.json'), '--pred', str(pred),
                                          '--reward', str(log / 'reward.txt'), '--report', str(log / 'report.json')],
                                         capture_output=True, text=True, encoding='utf-8', errors='replace')
                self.assertEqual(run.returncode, 0, run.stderr + run.stdout)
                self.assertEqual((log / 'reward.txt').read_text().strip(), str(expected))
                self.assertEqual(json.loads((log / 'report.json').read_text(encoding='utf-8'))['reward'], expected)


if __name__ == '__main__':
    unittest.main()
