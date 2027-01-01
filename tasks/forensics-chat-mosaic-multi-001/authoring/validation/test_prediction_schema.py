#!/usr/bin/env python3
'''Regression controls for exact-text matching, ambiguous identifiers and malformed Unicode.'''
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
MAP = 'answers'
ALIAS = 'chat_01.jpg'


def to_fullwidth(s):
    return ''.join(chr(ord(c) + 0xFEE0) if '!' <= c <= '~' else c for c in s)


class PredictionSchema(unittest.TestCase):
    def test_cases(self):
        source = (TASK / 'solution/solve.sh').read_text(encoding='utf-8')
        # Parse the bundled oracle's here-document, without revealing it in the tests.
        oracle = json.JSONDecoder().raw_decode(source[re.search(r'^\{', source, re.M).start():])[0]
        mapping = oracle[MAP]
        key = next(iter(mapping))
        good = mapping[key]
        wrong = good + good[-1]
        latin = next(k for k, v in mapping.items() if re.search(r'[A-Za-z]', v) and ' ' in v)
        latin_good = mapping[latin]
        cjk = next(k for k, v in mapping.items() if re.search(r'[\u4e00-\u9fff]', v))
        cases = []

        def add(name, obj, expected):
            cases.append((name, json.dumps(obj), expected))

        def with_value(k, v):
            return {MAP: {**mapping, k: v}}

        add('oracle', oracle, 1)
        add('unique existing alias', {MAP: {ALIAS: good, **{k: v for k, v in mapping.items() if k != key}}}, 1)
        add('surrounding whitespace ignored', with_value(latin, '  ' + latin_good + '\n'), 1)
        cases.append(('utf-8 BOM', '\ufeff' + json.dumps(oracle, ensure_ascii=False), 1))
        add('wrong text', with_value(key, wrong), 0)
        add('wrong case', with_value(latin, latin_good.swapcase()), 0)
        add('missing internal space', with_value(latin, latin_good.replace(' ', '', 1)), 0)
        add('doubled internal space', with_value(latin, latin_good.replace(' ', '  ', 1)), 0)
        add('tab instead of space', with_value(latin, latin_good.replace(' ', '\t', 1)), 0)
        add('full-width characters', with_value(latin, to_fullwidth(latin_good)), 0)
        add('zero-width space inserted', with_value(cjk, mapping[cjk][:1] + '\u200b' + mapping[cjk][1:]), 0)
        add('alias wrong first', {MAP: {ALIAS: wrong, **mapping}}, 0)
        add('alias wrong last', {MAP: {**mapping, ALIAS: wrong}}, 0)
        add('redundant alias', {MAP: {**mapping, ALIAS: good}}, 0)
        add('unknown extra key', {MAP: {**mapping, 'chat_07': good}}, 0)
        literal = json.dumps(mapping)
        duplicate = json.dumps(key) + ': ' + json.dumps(wrong)
        cases.append(('duplicate literal wrong first', '{"' + MAP + '": {' + duplicate + ',' + literal[1:] + '}', 0))
        cases.append(('duplicate literal wrong last', '{"' + MAP + '": ' + literal[:-1] + ',' + duplicate + '}}', 0))
        add('unknown root key', {**oracle, 'extra': 'ignored'}, 0)
        add('null root', None, 0)
        add('scalar root', 123, 0)
        add('string root', 'answers', 0)
        add('boolean root', True, 0)
        add('whitespace key collision', {MAP: {**mapping, key + ' ': good}}, 0)
        cases.append(('duplicate root answers', '{"answers":' + literal + ',"answers":' + literal + '}', 0))
        for constant in ['NaN', 'Infinity', '-Infinity']:
            cases.append((f'non-standard constant ({constant})', '{"answers":' + literal + ',"extra":' + constant + '}', 0))
        cases.extend([('empty file', '', 0), ('whitespace file', '  \n', 0), ('trailing garbage', json.dumps(oracle) + 'junk', 0)])
        add('null mapping' , {MAP: None}, 0)
        add('top-level list', [oracle], 0)
        add('list value', with_value(key, [good]), 0)
        add('object value', with_value(key, {'guess': good}), 0)
        add('number value', with_value(key, 8392), 0)
        add('escaped lone surrogate', with_value(key, '\ud800'), 0)
        add('missing key', {MAP: {k: v for k, v in mapping.items() if k != key}}, 0)
        add('empty answers', {MAP: {}}, 0)
        cases.extend([('malformed JSON', '{', 0), ('missing answer', None, 0)])
        # Simplified vs Traditional: swap a Traditional-only character for its Simplified form when present.
        trad = {'訂': '订', '號': '号', '週': '周', '點': '点', '審': '审', '評': '评'}
        for k, v in mapping.items():
            hit = next((c for c in v if c in trad), None)
            if hit:
                add(f'simplified for traditional ({k})', with_value(k, v.replace(hit, trad[hit], 1)), 0)
                break
        # Exercise the official shell wrapper where Bash is present; otherwise
        # exercise exactly the same evaluator CLI arguments and output contract.
        bash = shutil.which('bash')
        print(f'Running {len(cases)} schema cases')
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
