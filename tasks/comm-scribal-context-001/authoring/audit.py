"""Reconstruct the normalized line with sign tokens still present, then take windows."""
import hashlib, json, re
from pathlib import Path
from xml.dom import minidom

def audit_source():
    here=Path(__file__).resolve().parent
    root=here.parent
    gt=json.loads((root/'tests/gt.json').read_text())
    anchors=[[int(x) for x in s.split()] for s in re.findall(r'^Line \d+   ([0-9 ]+)$',(root/'instruction.md').read_text(),re.M)]
    manifest=(here/'README.md').read_text()
    events={'ꝑ':'pS','ꝙ':'qS','ł':'lS','ẜ':'sS','⁊':'E','ꝯ':'C','ꝰ':'U','\uf1ac':'D','ꝵ':'R'}
    for v in (0x303,0x33e,0x1dd1):events[chr(v)]='M'
    for v in (0x363,0x365,0x367,0x366,0x364):events[chr(v)]='V'
    events.update({'j':'i','v':'u'})
    expected=[]
    for page,begin in [(10,12),(12,0)]:
        p=here/'sample'/str(page)
        for f in (p.with_suffix('.xml'),p.with_suffix('.txt')):
            assert hashlib.sha256(f.read_bytes()).hexdigest()+'  '+f.name in manifest
        rows=minidom.parse(str(p.with_suffix('.xml'))).getElementsByTagNameNS('*','TextLine')
        txt=p.with_suffix('.txt').read_text().splitlines()
        for j in range(begin,begin+4):
            assert rows[j].getElementsByTagNameNS('*','String')[0].getAttribute('CONTENT')==txt[j]
            s=''.join(events.get(c,c) for c in txt[j].lower() if c not in ' .,:')
            assert re.fullmatch('[a-zSMVECUDR]+',s)
            row=[]
            for i,c in enumerate(s):
                if not c.isupper():continue
                left=''.join(filter(str.islower,s[:i]))
                right=''.join(filter(str.islower,s[i+1:]))
                assert anchors[len(expected)][len(row)]==len(left)
                row.append(left[-2:].rjust(2,'_')+c+right[:2].ljust(2,'_'))
            assert len(anchors[len(expected)])==len(row)
            expected.append(row)
    assert len(anchors)==len(expected)==8 and sum(map(len,expected))==81 and expected==gt

if __name__ == '__main__':
    audit_source()
    print('Source audit passed')
