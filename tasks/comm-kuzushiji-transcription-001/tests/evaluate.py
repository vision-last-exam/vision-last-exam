#!/usr/bin/env python3
"""Score normalized diplomatic Japanese transcription with exact edit distance."""
import argparse,json,unicodedata as ud
from pathlib import Path

# Common unambiguous kyujitai/shinjitai equivalences, including those present
# in the selected passages. Preserve lexical and historical kana distinctions.
OLD_NEW = dict(zip("壹錢帶體舊國會學發變澤處廣氣畫漢字樂藝實讀來兩", "壱銭帯体旧国会学発変沢処広気画漢字楽芸実読来両"))
KANA = dict(zip("A I U E O KA KI KU KE KO SA SI SU SE SO TA TI TU TE TO NA NI NU NE NO HA HI HU HE HO MA MI MU ME MO YA YU YO RA RI RU RE RO WA WI WE WO N".split(),
                "あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわゐゑをん"))
KANA.update({"SHI":"し","CHI":"ち","TSU":"つ","FU":"ふ"})
def normalized(text):
    # Compatibility forms for ideographs and half-width characters.
    text=ud.normalize("NFKC",text)
    out=[]
    for c in text:
        if c.isspace() or c in "○◯" or (ud.category(c).startswith("P") and c not in "々〆ゝゞ"):
            continue
        name=ud.name(c,"")
        if name.startswith("HENTAIGANA LETTER "):
            label=name.removeprefix("HENTAIGANA LETTER ").rsplit("-",1)[0]
            c=KANA.get(label,c)
        c=OLD_NEW.get(c,c)
        if c in "々ゝゞ" and out:
            prev=out[-1]
            if c=="ゞ":
                voiced=ud.normalize("NFC",prev+"\u3099")
                c=voiced if len(voiced)==1 else prev
            else: c=prev
        out.append(c)
    return ud.normalize("NFC","".join(out))

def dist(a,b):
    cur=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        nxt=[i]
        for j,y in enumerate(b,1):
            nxt.append(min(cur[j]+1,nxt[-1]+1,cur[j-1]+int(x!=y)))
        cur=nxt
    return cur[-1]

def uniquely(items):
    d={}
    for k,v in items:
        if k in d: raise ValueError("duplicate key")
        d[k]=v
    return d

def assess(gt,pred):
    out={"reward":0,"passages":{}}
    target=gt["passages"]
    if type(pred) is not dict or set(pred)!={"transcriptions"} or type(pred["transcriptions"]) is not dict or set(pred["transcriptions"])!=set(target):
        out["error"]="Expected exactly three named transcriptions"; return out
    count=edits=0; all_ok=True
    for k,raw in target.items():
        v=pred["transcriptions"][k]
        if type(v) is not str or len(v)>4096:
            out["error"]="Each transcription must be a bounded string"; return out
        ref=normalized(raw); sub=normalized(v); n=len(ref); e=dist(ref,sub)
        # Rational inclusive comparisons; 5% = 1/20, 10% = 1/10.
        ok=e*10<=n
        out["passages"][k]={"reference_characters":n,"submitted_characters":len(sub),"edit_errors":e,"cer":e/n,"pass":ok}
        count+=n; edits+=e; all_ok=all_ok and ok
    out.update(reference_characters=count,edit_errors=edits,cer=edits/count)
    out["reward"]=int(all_ok and edits*20<=count)
    return out

def main():
    p=argparse.ArgumentParser()
    for s in ("gt","pred","reward","report"):p.add_argument("--"+s,required=True)
    a=p.parse_args(); gt=json.loads(Path(a.gt).read_text(encoding="utf-8"))
    try:
        pred=json.loads(Path(a.pred).read_text(encoding="utf-8"),object_pairs_hook=uniquely)
        report=assess(gt,pred)
    except (ValueError,OSError,TypeError,RecursionError) as e:
        report={"reward":0,"error":str(e)}
    Path(a.reward).write_text(str(report["reward"])+"\n",encoding="utf-8")
    Path(a.report).write_text(json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(f'CER={report.get("cer","invalid")}, reward={report["reward"]}')
if __name__=="__main__":main()
