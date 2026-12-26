"""Public reference solution. python solve.py MEDIA_DIR INSTRUCTION_MD > answer.json"""
from itertools import combinations, product, permutations
from functools import cache
import subprocess, shutil, sys, json
from pathlib import Path
import numpy as np

LETTERS = "ABCDEFGHJKLMNP"
OUTCOMES = ["00", "01", "10", "11"]

# Optional decoder on a Mac with command line tools, for hosts without ffmpeg.
MAC_DECODER = """
import Foundation
import AVFoundation
let url=URL(fileURLWithPath:CommandLine.arguments[1])
let reader=try AVAssetReader(asset:AVURLAsset(url:url))
let track=try await reader.asset.loadTracks(withMediaType:.video)[0]
let output=AVAssetReaderTrackOutput(track:track,outputSettings:[kCVPixelBufferPixelFormatTypeKey as String:kCVPixelFormatType_32BGRA])
reader.add(output)
reader.startReading()
let wanted=Set(CommandLine.arguments.dropFirst(2).map{Int($0)!})
var i=0
while let sample=output.copyNextSampleBuffer(){
    if wanted.contains(i){
        let b=CMSampleBufferGetImageBuffer(sample)!
        CVPixelBufferLockBaseAddress(b,.readOnly)
        precondition(CVPixelBufferGetBytesPerRow(b)==6400)
        FileHandle.standardOutput.write(Data(bytes:CVPixelBufferGetBaseAddress(b)!,count:6400*900))
        CVPixelBufferUnlockBaseAddress(b,.readOnly)
    }
    i+=1
}
"""

def frames(path, wanted):
    if shutil.which("ffmpeg"):
        # Send only the selected frames through the pipe.
        pick = "+".join(f"eq(n\\,{i})" for i in wanted)
        cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-vf", "select="+pick,
               "-vsync", "0", "-pix_fmt", "bgra", "-f", "rawvideo", "-"]
    elif sys.platform == 'darwin' and shutil.which("swift"):
        cmd = ["swift", "-", str(path), *map(str, wanted)]
    else:
        import cv2
        cap = cv2.VideoCapture(str(path))
        need = set(wanted)
        for i in range(max(wanted)+1):
            ok, frame = cap.read()
            assert ok
            if i in need:
                yield frame[:, :, ::-1]
        cap.release()
        return
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stdin=subprocess.PIPE) as p:
        p.stdin.write(MAC_DECODER.encode() if cmd[0]=='swift' else b'')
        p.stdin.close()
        for i in wanted:
            raw = p.stdout.read(1600*900*4)
            assert len(raw)==1600*900*4, i
            yield np.frombuffer(raw, np.uint8).reshape(900,1600,4)[:,:,2::-1]
        assert p.wait()==0

def extract(path, offset=0):
    # Sampling cadence read from the clip. Each bank displays its contact map
    # for 48 frames, then 17 events of 20 frames with two stable holds each.
    wanted = []
    for start in range(0, 1552, 388):
        wanted.append(start+24+offset)
        for i in range(17):
            wanted.extend(start+48+20*i+phase+offset for phase in (6,16))
    stream = frames(path,wanted)
    def crop(im,x,y,r=13):
        return im[y-r:y+r,x-r:x+r]
    for panel in range(1,5):
        im = next(stream)
        # Glyph templates are printed in the map's label strip.
        glyphs = {c:crop(im,172+60*j,123)[:,:,1]>155 for j,c in enumerate(LETTERS)}
        digits = {str(j):crop(im,1130+44*j,123)[:,:,1]>155 for j in range(10)}
        def ocr(mask,templates):
            return min(templates,key=lambda k:np.count_nonzero(templates[k]!=mask))
        def label(x,y,v=False):
            p = crop(im,x+35 if v else x, y if v else y-32)
            mask = p[:,:,1]<180
            if mask.sum()<18:
                return '.' if v else '-'
            r,g,b = p[mask].mean(axis=0)
            return ('!' if r>g else '')+ocr(mask,glyphs)
        wires = []
        for q in range(4):
            left,top = 85+782*(q%2),245+363*(q//2)
            h = 3 if crop(im,left+24,top+115,3).mean()<190 else 2
            Y = [top+round(230*j/(h-1)) for j in range(h)]
            def horizontal(w):
                X = [left+round(637*j/w) for j in range(w+1)]
                row = [label((a+b)//2,y) for y in Y for a,b in zip(X,X[1:])]
                return X,row
            X,row = max(map(horizontal,(3,4)),key=lambda pair:sum(c!='-' for c in pair[1]))
            col = [label(x,(a+b)//2,True) for a,b in zip(Y,Y[1:]) for x in X[1:-1]]
            wires.append([[h,len(X)-1],row+col])
        patches,meter = [None]*17,[None]*17
        for i in range(17):
            patch,read = next(stream),next(stream)
            if i==0:
                # The first switch in each bank can start at either stagger.
                shift = max((0,1),key=lambda z:crop(patch,110+56*z,236)[:,:,1].max())
                keys = [(110+146*(j%7)+56*((j//7+shift)%2),345+264*(j//7)) for j in range(14)]
                order = [ocr(crop(patch,x,y-109)[:,:,1]>155,glyphs) for x,y in keys]
                lamps = [int(ocr(crop(patch,1243,266+j*134)[:,:,1]>155,digits))-1 for j in range(4)]
                assert sorted(order)==list(LETTERS) and sorted(lamps)==list(range(4)), (order,lamps)
            id_num = int(''.join(ocr(crop(patch,x,52)[:,:,1]<135,digits) for x in (1476,1518)))
            index = id_num-1+(5 if i>=5 else 0)
            assert patches[index] is None
            bits = {}
            for k,(x,y) in zip(order,keys):
                bits[k] = max('1.0',key=lambda c:crop(patch,x,y+54*('1.0'.index(c)-1),15).mean())
            patches[index] = ''.join(bits[k] for k in LETTERS)
            marks = ['.']*4
            for j,lamp_id in enumerate(lamps):
                r,g,b = crop(read,1330,266+j*134,6).mean(axis=(0,1))
                if g>135:
                    marks[lamp_id] = ('1' if b<175 else '0') if i<5 else '?'
            meter[index] = ''.join(marks)
            assert meter[index].count('.')==2
        yield 'P'+str(panel),dict(wires=wires, patches=patches, meter=meter)
    assert next(stream,None) is None

def lamp(diagram, states):
    # Independent connectivity calculation by union-find with explicit side rails.
    (h, w), labels = diagram
    parent = list(range(h*(w+1)))
    def root(i):
        while parent[i] != i:
            i = parent[i]
        return i
    def join(a, b):
        parent[root(a)] = root(b)
    def cell(i, j):
        return i*(w+1)+j
    for i in range(1, h):
        join(cell(0, 0), cell(i, 0))
        join(cell(0, w), cell(i, w))
    edges = [(cell(i, j), cell(i, j+1)) for i in range(h) for j in range(w)]
    edges += [(cell(i, j), cell(i+1, j)) for i in range(h-1) for j in range(1, w)]
    for (a, b), label in zip(edges, labels):
        if label == ".":
            continue
        if label == "-" or states[label[-1]] == ("0" if label.startswith("!") else "1"):
            join(a, b)
    return "1" if root(0) == root(w) else "0"


def store(state, patch):
    return ''.join(prev if value=='.' else value for prev,value in zip(state,patch))

def history(board):
    commands=[]
    s='0'*len(LETTERS)
    for p in board['patches'][:5]:
        s=store(s,p)
        commands.append(s)
    possible=[]
    counts=[0]*5
    for pair in combinations(LETTERS,2):
        for stuck in product('01',repeat=2):
            fault=dict(zip(pair,stuck))
            failed=[]
            for i,cmd in enumerate(commands):
                state=dict(zip(LETTERS,cmd))
                state.update(fault)
                if any(label!='.' and label!=lamp(model,state)
                       for label,model in zip(board['meter'][i],board['wires'])):
                    failed.append(i)
            if not failed:
                possible.append(fault)
            for i in range(5):
                if not failed or failed==[i]:
                    counts[i]+=1
    return commands,possible,counts


def solve(board):
    commands,hypotheses,counts=history(board)
    base=commands[-1]
    ids=range(1,13)
    all_idx=list(range(len(hypotheses)))

    @cache
    def simulate(seq):
        """Cache the command register and accumulated transcript for every fault."""
        if not seq:
            return base,tuple('' for _ in hypotheses)
        before,readings=simulate(seq[:-1])
        row=seq[-1]+4
        after=store(before,board['patches'][row])
        result=[]
        for i,fault in enumerate(hypotheses):
            actual=dict(zip(LETTERS,after))
            actual.update(fault)
            out=''.join(lamp(model,actual) for mark,model in
                        zip(board['meter'][row],board['wires']) if mark=='?')
            result.append(readings[i]+out)
        return after,tuple(result)

    def separates(seq,idx):
        readings=simulate(seq)[1]
        return len({readings[i] for i in idx})==len(idx)

    plans={}
    scores=[]
    for first in ids:
        readings=simulate((first,))[1]
        groups={label:[i for i,out in enumerate(readings) if out==label] for label in OUTCOMES}
        scores.append(sum(len(branch)**2 for branch in groups.values()))
        policy={}
        for label,idx in groups.items():
            choices=[j for j in ids if j!=first and separates((first,j),idx)]
            if not choices:
                break
            policy[label]=dict(size=len(idx),next=0 if len(idx)<2 else min(choices))
        if len(policy)==4:
            plans[first]=policy
    first=min(plans)
    # The same probe can yield different bits after different prefixes.
    # Enumerate ordered sequences in numeric lexicographic order.
    fixed_counts=[]
    for length in range(1,len(ids)+1):
        winners=[seq for seq in permutations(ids,length) if separates(seq,all_idx)]
        fixed_counts.append(len(winners))
        if winners:
            break

    paths={}
    for i,fault in enumerate(hypotheses):
        a=simulate((first,))[1][i]
        j=plans[first][a]['next']
        path=simulate((first,j))[1][i] if j else a
        reset=a+simulate((j,))[1][i] if j else a
        label=' '.join(k+v for k,v in fault.items())
        paths[label]=dict(adaptive=path,reset_after_first=reset,fixed=simulate(winners[0])[1][i])
    answer=dict(candidates=len(hypotheses),first=first,branches=plans[first],fixed=list(winners[0]))
    evidence=dict(leave_one_out=counts,optimal_first=list(plans),ordered_counts=fixed_counts,
                  squared_branch_sizes=scores,paths=paths,
                  fixed_sorted_works=separates(tuple(sorted(winners[0])),all_idx))
    return answer,evidence


if __name__=='__main__':
    _,media,instruction=sys.argv
    assert 'bench.mp4' in Path(instruction).read_text(encoding='utf-8')
    print(json.dumps({n:solve(board)[0] for n,board in extract(Path(media)/'bench.mp4')},indent=2))
