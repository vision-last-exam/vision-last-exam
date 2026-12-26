"""Independent public-pixel comparison, exhaustive policy replay, ablations."""
from copy import deepcopy
from pathlib import Path
import argparse, hashlib, json, shutil, subprocess, sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT/'solution'))
import solve


def check(rebuilt=None):
    video = (rebuilt or ROOT/'environment'/'assets')/'bench.mp4'
    records = json.loads((HERE/'boards.json').read_text())
    answers = json.loads((ROOT/'tests'/'gt.json').read_text())
    if rebuilt:
        assert records == json.loads((rebuilt/'boards.json').read_text())
        assert answers == json.loads((rebuilt/'answer.json').read_text())
    if shutil.which('ffprobe'):
        summary = json.loads(subprocess.check_output(
            ['ffprobe','-v','quiet','-print_format','json','-show_streams','-show_format',video]))
        stream, = summary['streams']
        assert stream['codec_type']=='video' and stream['codec_name']=='h264'
        assert (stream['width'],stream['height'])==(1600,900)
        assert stream['avg_frame_rate']=='8/1' and int(stream['nb_frames'])==1552
        assert float(summary['format']['duration'])==194
        for container in [summary['format'],stream]:
            assert set(container['tags']) <= {'major_brand','minor_version','compatible_brands',
                                             'language','handler_name','vendor_id'}
    assert video.stat().st_size < 30*1024*1024
    proof = dict(sha256=hashlib.sha256(video.read_bytes()).hexdigest(), offsets=[-3,0,3], panels={})
    for offset in proof['offsets']:
        recovered = dict(solve.extract(video,offset))
        assert set(records)==set(recovered)
        for key,pixels in recovered.items():
            for field in ('wires','patches','meter'):
                assert pixels[field]==records[key][field],(key,offset,field)
        print('Exact decode at frame offset',offset,flush=True)
    for key,pixels in recovered.items():
        spec = records[key]
        answer,cert = solve.solve(pixels)
        assert answer==answers[key]==spec['answer']
        assert cert['leave_one_out']==spec['ablation']
        assert min(cert['leave_one_out'])>answer['candidates']>4
        assert cert['optimal_first']==[answer['first']]
        assert cert['ordered_counts']==[0,0,spec['triples']]
        assert cert['squared_branch_sizes']==spec['scores']
        assert len({branch['next'] for branch in answer['branches'].values()}-{0})>=3
        paths = cert['paths'].values()
        counts = {mode:len({case[mode] for case in paths}) for mode in ('adaptive','fixed','reset_after_first')}
        assert counts['adaptive']==counts['fixed']==answer['candidates']>counts['reset_after_first']
        cert['distinct_reading_sequences']=counts
        wrong={}
        for mode in ['erase_verticals','erase_nc','hold_as_zero','all_switches_at_rest']:
            changed=deepcopy(pixels)
            if mode=='hold_as_zero':
                changed['patches']=[p.replace('.','0') for p in pixels['patches']]
            elif mode=='all_switches_at_rest':
                changed['patches']=['.'*14]*17
            else:
                for (h,w),labels in changed['wires']:
                    if mode=='erase_verticals':
                        labels[h*w:]=['.']*(len(labels)-h*w)
                    else:
                        labels[:]=[k.lstrip('!') for k in labels]
            wrong[mode]=len(solve.history(changed)[1])
        assert all(n!=answer['candidates'] for n in wrong.values())
        assert not cert['fixed_sorted_works']
        cert['ablation_survivors']=wrong
        proof['panels'][key]=cert
        print(key,cert['leave_one_out'],cert['ordered_counts'],counts,wrong,cert['fixed_sorted_works'],flush=True)
    greedy=records['P4']['scores']
    assert greedy[answers['P4']['first']-1]>min(greedy)
    original = json.loads((HERE/'proof.json').read_text())
    if rebuilt:
        # AVFoundation can vary the bitstream between equivalent encodes.
        original['sha256'] = proof['sha256']
    assert original == proof, 'Replay differs from the saved proof'
    print('Verified SHA-256' if not rebuilt else 'Rebuilt SHA-256', proof['sha256'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--rebuilt',type=Path,help='scratch directory from build.py and render.py')
    check(parser.parse_args().rebuilt)
