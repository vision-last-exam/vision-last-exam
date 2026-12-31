"""Replay the result independently in clockwise order and save the trick ledger."""
import json
import solve

def verify(result):
    cards=solve.recognize(*solve.extract_all())
    rows=['Board\tTable\tTrick\tSource\tTrump\tDealer\tLead\tN\tE\tS\tW\tWinner\tCapture']
    score=1
    for i,b in enumerate(result['boards'],1):
        assert set(b)=={'packets','links','captures','balance'}
        names=['%s%02d'%(l,n) for l,n in zip('ABCDEFGH',[i]+b['packets'])]
        trump,dealer=solve.trumps[i-1],solve.dealers[i-1]
        tables=[]
        for table in range(2):
            tricks=[(t,name+str(j)) for name in names[4*table:4*table+4] for j,t in enumerate(cards[name],1)]
            assert len(tricks)==13
            tables.append([t for t,_ in tricks])
            seat=(i+1)%4
            assert 'NESW'[(seat-1)%4]==dealer
            hands=list(map(set,zip(*tables[-1])))
            for k,(t,name) in enumerate(tricks,1):
                lead=seat
                suited=t[lead][0]
                winner=lead
                for offset in range(4):
                    player=(lead+offset)%4
                    card=t[player]
                    assert card[0]==suited or not any(x.startswith(suited) for x in hands[player])
                    hands[player].remove(card)
                    high=t[winner]
                    if card[0]==high[0]:
                        if 'AKQJT98765432'.index(card[1])<'AKQJT98765432'.index(high[1]):
                            winner=player
                    elif card[0]==trump:
                        winner=player
                assert b['captures'][table][k-1]==t[winner]
                if winner%2==0: score+=1-2*table
                seat=winner
                rows.append('\t'.join(map(str,[i,table+1,k,name,trump,dealer,'NESW'[lead],*t,'NESW'[winner],t[winner]])))
            assert not any(hands)
        for j,t in enumerate(tables[0]):
            for pos,card in enumerate(t):
                assert tables[1][b['links'][pos][j]-1][pos]==card
        assert b['balance']==score
    assert len(rows)==911
    with open('ledger.tsv','w') as f:
        f.write('\n'.join(rows)+'\n')
    print('Validated all 910 winning cards, 1820 links and 35 balances.')

if __name__=='__main__':
    with open('answer.json') as f:
        verify(json.load(f))
