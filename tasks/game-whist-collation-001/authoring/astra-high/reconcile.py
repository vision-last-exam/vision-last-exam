"""Corroborate the factual reading, the blind replay, and a causal counterfactual.
python reconcile.py TASK_ROOT [INK_JSON]
Use under authoring/astra-high. The only input altered by the counterfactual is
the assignment of three ranks to printed patterns. No model or scoring calls.
"""
from collections import Counter
from pathlib import Path
import sys,json,csv,itertools,hashlib,ast
here=Path(__file__).resolve().parent;root=Path(sys.argv[1]);rec=root/'authoring'
read=lambda f:json.loads(f.read_text())
words=lambda f:[l.split() for l in (rec/f).read_text().splitlines()]
ink=read(Path(sys.argv[2]) if len(sys.argv)>2 else here/'ink.json')
answer=read(here/'answer.json');official=read(root/'tests/gt.json')
with (here/'ledger.tsv').open() as f:ledger=list(csv.DictReader(f,delimiter='\t'))
assert len(ledger)==910
rank='23456789TJQKA';seats='NESW'
pack={s+v for s in 'CDHS' for v in rank}
diagram=words('record.txt');holdings=words('holdings.txt');recap=[list(map(int,x)) for x in words('recap.txt')]
rows={};tallies=Counter();special=[];flags=[];strays=[];mismatch=[];association=Counter()
corrections={('C113','S'):('H5','S5'),('H292','W'):('HA','CA'),('B074','S'):('S4','C4')}
first={};original=Counter()
for number,table,turn,directions,*values in diagram:
    n=int(number);t=int(table)
    assert len(values)==13
    for trick,cards in enumerate(values,1):
        j=26*(n-1)+13*(t-1)+trick-1
        q=ledger[j]
        assert [int(q[x]) for x in ('Board','Table','Trick')]==[n,t,trick]
        assert turn[0]==q['Trump'] and q['Dealer']==seats[n%4]
        part=sum(trick>z for z in (2,6,10));p=part+4*(t-1)
        expected='ABCDEFGH'[p]+str(([n]+ink['packets'][n-1])[p]).zfill(2)+str(trick-[0,2,6,10][part])
        assert q['Source']==expected
        r=rows[n,t,trick]={}
        for i,seat in enumerate(seats):
            card=cards[2*i:2*i+2];original[card]+=1
            if (expected,seat) in corrections:
                prev,after=corrections[expected,seat]
                assert prev==card
                special.append([n,t,trick,seat,card,after])
                card=after
            r[seat]=card;association[q[seat],card]+=1
            if q[seat]!=card:mismatch.append([n,t,trick,expected,seat,q[seat],card])
        r['turn']=turn;r['pointer']=directions[trick-1]
assert len(special)==3
links={a:b for (a,b),count in association.items()}
assert set(links)==set(links.values())==pack and len(association)==52 and set(association.values())=={70}
change={a:b for a,b in links.items() if a!=b}
assert change=={'HT':'H8','H8':'H9','H9':'HT'} and len(mismatch)==210
def replay(mapping,verify=False):
    games=[];balance=1;table_scores=[];leaders=[];hits=0
    for n in range(1,36):
        values=[];wins=[];tally=[]
        contract=holdings[n-1]
        for t in (1,2):
            a=ledger[(n-1)*26+(t-1)*13:(n-1)*26+t*13]
            plays=[[mapping.get(row[h],row[h]) for h in seats] for row in a]
            assert set(itertools.chain.from_iterable(plays))==pack
            hands=list(map(set,zip(*plays)));values.append([list(v) for v in zip(*plays)])
            if verify:
                for seat,hand in enumerate(hands):
                    expected={s+r for i,s in enumerate('HCDS') for r in contract[4*i+seat] if r!='-'}
                    hits+=len(hand&expected)
                    if hand!=expected:strays.append([n,t,seats[seat],sorted(expected-hand),sorted(hand-expected)])
            dealer=seats.index(a[0]['Dealer']);trump=a[0]['Trump'];leader=(dealer+1)%4
            winners=[];ns=0
            for j,v in enumerate(plays,1):
                lead=v[leader][0]
                row=rows[n,t,j];view=a[j-1]
                if verify:
                    if seats[leader]!=row['pointer']:flags.append([n,t,j,row['pointer'],seats[leader]])
                else:assert seats[leader]==view['Lead']
                for h,c in enumerate(v):
                    if c[0]!=lead:assert all(u[0]!=lead for u in hands[h])
                    hands[h].remove(c)
                def value(c):return rank.index(c[1])+13*(2 if c[0]==trump else int(c[0]==lead))
                best=max(v,key=value);leader=v.index(best)
                ns+=int(leader%2==0);winners.append(best);leaders.append(seats[leader])
                if not verify:assert seats[leader]==view['Winner'] and best==view['Capture']
            wins.append(winners);tally.append(ns)
        at=[[values[1][p].index(c)+1 for c in values[0][p]] for p in range(4)]
        balance+=tally[0]-tally[1]
        games.append(dict(packets=ink['packets'][n-1],links=at,captures=wins,balance=balance))
        table_scores.append(tally)
    return dict(boards=games),table_scores,leaders,hits
a,t1,s1,_=replay({});assert a==answer
b,t2,s2,hits=replay(change,True);assert b==official and t2==recap
assert hits==3638 and strays==[[2,1,'W',['DJ'],['DK']],[2,2,'W',['DJ'],['DK']]]
assert len(flags)==8 and all(row[0]!=7 for row in flags)
changed_seats=[[i//26+1,i%26//13+1,i%13+1,j,k] for i,(j,k) in enumerate(zip(s1,s2)) if j!=k]
different=[(n,i,j) for n,(i,j) in enumerate(zip(t1,t2),1) if i!=j]
assert different==[(7,[2,2],[3,2])]
cards=[];swing=[]
for i,(x,y) in enumerate(zip(a['boards'],b['boards']),1):
    if x['balance']!=y['balance']:swing.append(i)
    for t,(xs,ys) in enumerate(zip(x['captures'],y['captures']),1):
        for j,(u,v) in enumerate(zip(xs,ys),1):
            if u!=v:cards.append([i,t,j,u,v])
assert swing==list(range(7,36)) and len(cards)==26
assert sum(sum(u==j for j,u in enumerate(row,1)) for x in b['boards'] for row in x['links'])==445
rounds=[[sum(col) for col in zip(*([[7,6]]+t2)[i:i+12])] for i in range(0,36,12)]
assert rounds==[[62,56],[83,85],[83,83]]
total=[[sum(v)+z for v,z in zip(zip(*a),[7,6])] for a in (t1,t2)]
data=dict(all_packets=245,link_matches=1820,permutation=change,other_correct_classes=49,misread_appearances=len(mismatch),wrong_winning_cards=cards,
    wrong_balance_indices=swing,wrong_seats=changed_seats,wrong_table_scores=different,original_tallies=t1,correct_tallies=t2,
    sum_with_opener_attempt_and_reference=total,rounds=rounds,source_register_matches=hits//2,register_anomalies=strays,
    printed_arrows=flags,public_errata=special,corrected_only_rank_names_recovers_full_key=True,provenance='Archived worksheets plus public figures and the independent replay ledger. Not a further model trial.')
print(json.dumps(data,indent=2))
