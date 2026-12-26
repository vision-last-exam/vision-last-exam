allowed=[[['poMtu', 'otMut', 'tuMth'], ['otMut', 'tuMth', 'utMhe'], ['thMer', 'heMri', 'erMii'], ['riMib', 'iiMbo', 'ibMon'], ['aqSti'], ['naVqt', 'aqVti', 'qtVit'], ['esSqt'], ['esDqt'], ['sqSti'], ['ebMre', 'brMex', 'reMxp'], ['reEde'], ['ecMoq', 'coMqt', 'oqMtu'], ['oqStu'], ['coMqt', 'oqMtu', 'qtMur']], [['naVqp', 'aqVpl', 'qpVlu'], ['liEsi'], ['siMnp', 'inMpo', 'npMos'], ['nuMei', 'ueMir', 'eiMri'], ['riCaq'], ['iaVqd', 'aqVde', 'qdVec'], ['isMtn', 'stMna', 'tnMau'], ['ulSaq'], ['ulCaq'], ['laVqm', 'aqVmi', 'qmVix'], ['aqCmi'], ['taCta']], [['upSqa'], ['pqSaq'], ['upVqa', 'pqVaq', 'qaVqs'], ['pqMaq', 'qaMqs', 'aqMsi'], ['aqSsi'], ['qaVqs', 'aqVsi', 'qsVit'], ['apSfo'], ['taCci'], ['irCte']], [['_pUue'], ['giMuf', 'iuMfi', 'ufMia'], ['usDad'], ['umVbl', 'mbVli', 'blVic'], ['icMue', 'cuMex', 'ueMxu'], ['exMut', 'xuMte', 'utMea']], [['loRga'], ['loVga', 'ogVan', 'gaVnl'], ['gaVnl', 'anVli', 'nlVib'], ['liMbr', 'ibMrx', 'brMxz'], ['ucMil', 'ciMli', 'ilMib'], ['liMbi', 'ibMii', 'biMif'], ['yrUdi'], ['esVtm', 'stVmp', 'tmVps'], ['tmMps', 'mpMsi', 'psMic'], ['siMcp', 'icMpd', 'cpMdc'], ['cpUdc'], ['pdMce', 'dcMes', 'ceMst'], ['dcDes'], ['tsDtn'], ['stMn_', 'tnM__']], [['_pUba'], ['ffMui', 'fuMig', 'uiMga'], ['atMuf', 'tuMfc', 'ufMca'], ['fcMad', 'caMde', 'adMer'], ['roEol'], ['tiMca', 'icMan', 'caMns'], ['caVns', 'anVsb', 'nsVbs'], ['tiMrp', 'irMpu', 'rpMul'], ['luMiz', 'uiMza', 'izMan'], ['nsEde']], [['plSue'], ['unMup', 'nuMpo', 'upMon'], ['nuEpo'], ['suVpp', 'upVpn', 'ppVna'], ['upVpn', 'ppVna', 'pnVas'], ['apSua'], ['opSta'], ['taEp_'], ['apS__']], [['otMur', 'tuMre', 'urMec'], ['umMui', 'muMin', 'uiMnf'], ['icMeh', 'ceMhe', 'ehMec'], ['ceEhe'], ['tpSii'], ['ulSii']]]
def distance(x,y):
 d=[2*j for j in range(len(y)+1)]
 for i,p in enumerate(x,1):
  w=[2*i]
  for j,variants in enumerate(y,1):
   cost=2
   for q in variants:
    if p[2]==q[2]:cost=min(cost,sum(u!=v for u,v in zip(p,q)))
   w.append(min(d[j]+2,w[-1]+2,d[j-1]+cost))
  d=w
 return d[-1]
def judge(answer,gt):
 if type(answer)!=list or len(answer)!=8:return False
 for row in answer:
  if type(row)!=list or not 1<=len(row)<=30:return False
  for p in row:
   if type(p)!=str or len(p)!=5 or p[2] not in 'SMVECUDR':return False
   if any(c not in 'abcdefghijklmnopqrstuvwxyz_' for c in p[:2]+p[3:]):return False
   if p[1]=='_' and p[0]!='_' or p[3]=='_' and p[4]!='_':return False
 return sum(distance(a,y) for a,y in zip(answer,allowed))*100<=34*sum(map(len,gt))
