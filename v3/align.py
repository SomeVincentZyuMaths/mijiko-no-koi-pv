"""Authoring: semantic spans + locally measured Japanese CTC emissions -> offline timing."""
import re,sys,pathlib,json,unicodedata, numpy as np
here=pathlib.Path(__file__).resolve().parent;W=pathlib.Path(sys.argv[1]);L=json.loads((here.parent/'data/film.json').read_text())['lines']
spec=[s for s in (here/'groups.txt').read_text().splitlines() if s and not s.startswith('#')]
def norm(s):return ''.join(c for c in s if c.isalnum())
def slices(raw,groups):
    chars=[i for i,c in enumerate(raw) if c.isalnum()]
    ns=list(map(norm,groups))
    assert ''.join(ns)==norm(raw),(raw,groups,''.join(ns),norm(raw))
    lens=np.cumsum([0]+list(map(len,ns)));bounds=[0]+[chars[k] for k in lens[1:-1]]+[len(raw)]
    return [raw[a:b] for a,b in zip(bounds,bounds[1:])]
vowels='aiueo';table={}
for cons,kana in [('','あいうえお'),('k','かきくけこ'),('g','がぎぐげご'),('s','さしすせそ'),('z','ざじずぜぞ'),('t','たちつてと'),('d','だぢづでど'),('n','なにぬねの'),('h','はひふへほ'),('b','ばびぶべぼ'),('p','ぱぴぷぺぽ'),('m','まみむめも'),('r','らりるれろ'),('w','わゐうゑを'),('y','やいゆえよ')]:
    for a,b in zip(vowels,kana):table[cons+a]=b
for pre,k in [('ky','き'),('gy','ぎ'),('sh','し'),('j','じ'),('ch','ち'),('ny','に'),('hy','ひ'),('by','び'),('py','ぴ'),('my','み'),('ry','り')]:
    for a,b in zip('auo','ゃゅょ'):table[pre+a]=k+b
table.update(shi='し',ji='じ',chi='ち',tsu='つ',fu='ふ',wo='お')
def kana(s):
    s=norm(s);out='';i=0
    while i<len(s):
        if s[i]=='n' and (i+1==len(s) or s[i+1] not in 'aeiouy'):
            out+='ん';i+=1;continue
        if i+1<len(s) and ((s[i]==s[i+1] and s[i] not in 'aiueon') or s[i:i+3]=='tch'):
            out+='っ';i+=1;continue
        for n in (3,2,1):
            w=s[i:i+n]
            if w in table:out+=table[w];i+=len(w);break
        else:raise ValueError(s[i:])
    return out
def spec_for(i):
    s=spec[i]
    if s.startswith('='):return spec_for(int(s[1:]))
    j,r,c=s.split('|');j=j.split('/');r=r.split('/');zz=c.split('/');ids=[int(z[0])-1 for z in zz]
    return j,r,[z[1:] for z in zz],ids
assert len(L)==len(spec)==62
rows=[]
for i,l in enumerate(L):
    try:
        j,r,c,ids=spec_for(i)
        ja=slices(l['j'],j);roma=slices(l['r'],r);zh=slices(l['c'],c)
        assert len(j)==len(r);rows.append(dict(j=ja,r=roma,c=zh,zid=ids,k=[kana(x) for x in r]))
    except:print('Cue',i);raise
if '--check' in sys.argv:print('Validated all text slices.');sys.exit()
logits=np.load(W/'emissions.npz');vocab=json.loads((W/'vocab.json').read_text())
def path_of(P,T,row,begin,nominalEnd):
    groups=row['k']; ks=''.join(groups); ids=[vocab[c] for c in ks];N=len(ids);ss=2*N+1;F=len(T)
    assert F>=N
    # For held vowels the acoustic recogniser may emit either a vowel or its length marker.
    e=np.empty((F,ss));e[:,::2]=P[:,0:1]*.52
    for j,(ch,idx) in enumerate(zip(ks,ids)):
        z=P[:,idx].copy()
        if ch in 'あいうえお':z=np.maximum(z,P[:,84]-.85)
        if ch=='を':z=np.maximum(z,P[:,vocab['お']])
        if ch=='は':z=np.maximum(z,P[:,vocab['わ']]-.15)
        if ch in 'ゃゅょ':z=np.maximum(z,P[:,vocab[dict(ゃ='や',ゅ='ゆ',ょ='よ')[ch]]]-.45)
        e[:,2*j+1]=np.maximum(-10,z)
    # The row timestamp is a trusted anchor. A soft mora prior regularises the recogniser on polyphonic music.
    weights=np.array([.45 if c in 'ゃゅょ' else .56 if c in 'っん' else 1 for c in ks]);acc=(np.cumsum(weights)-.5*weights)/weights.sum();dur=nominalEnd-begin
    for j in range(N):
        dist=(T-(begin+acc[j]*dur))/max(.20,dur*.18)
        e[:,2*j+1]-=.37*np.minimum(24,dist**2)
    dp=np.full(ss,-1e12);dp[0]=0;trace=np.zeros((F,ss),np.int8)
    sk=np.array([False]*ss);sk[3::2]=np.array(ids[1:])!=np.array(ids[:-1])
    for f in range(F):
        one=np.r_[-1e12,dp[:-1]];two=np.r_[[-1e12]*2,dp[:-2]];two[~sk]=-1e12
        scores=np.stack((dp,one,two));arg=scores.argmax(axis=0);dp=np.max(scores,axis=0)+e[f];trace[f]=arg
    state=ss-1 if dp[-1]>dp[-2] else ss-2;selected=np.zeros(F,int)
    for f in range(F-1,-1,-1):selected[f]=state;state-=int(trace[f,state])
    ix=0;res=[]
    for grp in groups:
        f=np.where((selected>=2*ix+1)&(selected<=2*(ix+len(grp))-1))[0]
        res.append([float(T[f[0]]),float(T[f[-1]])+.02]);ix+=len(grp)
    return res
special={1:(6.75,7.91),22:(82.75,83.42),31:(132.2,133.65),60:(207.95,209.7),61:(215.05,216.5)}
for i,(l,row) in enumerate(zip(L,rows)):
    nxt=L[i+1]['t'] if i+1<len(L) else 217;end,off=special.get(i,(nxt-.07,nxt));times=path_of(logits['p%d'%i],logits['t%d'%i],row,l['t'],end)
    # Use acoustic onset of first kana; cap model delay only at phrase/row starts.
    s=[l['t']]+[round(max(l['t']+.04,x[0]-.025),3) for x in times[1:]]
    for n in range(1,len(s)):s[n]=round(max(s[n-1]+.075,min(s[n],off-(len(s)-n)*.08)),3)
    tail=round(min(off,max(s[-1]+.13,times[-1][1]+(.25 if i in special else .10))),3)
    row.update(start=l['t'],off=round(off,3),on=s,release=tail)
    row['map']=[[n for n,v in enumerate(row['zid']) if v==g] or [n for n,v in enumerate(row['zid']) if v==g-1] for g in range(len(s))]
    assert all(row['map']) and s[-1]<tail<=off+.001,(i,s,tail,off)
    del row['k'];del row['zid']
(here.parent/'data/v3-timing.json').write_text(json.dumps({'version':3,'basis':'Japanese kana CTC + timed lines + manually mapped translations','lines':rows},ensure_ascii=False,separators=(',',':')),encoding='utf8')
for i in [0,1,7,11,12,14,37,48,49,57,60,61]:print(i,rows[i]['on'],rows[i]['release'])
