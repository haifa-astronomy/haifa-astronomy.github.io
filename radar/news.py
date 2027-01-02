# Works out the news: what changed in each state between the numbers of the day before and the newest ones.
# Usage: python3 news.py <site folder>. Keeps two copies of the numbers in radar/news.json.xz and writes news/<state>.json, news/g<group>.json and news/all.json
import collections,datetime,json,lzma,os,sys
W=sys.argv[1].rstrip('/')+'/';KEEP=W+'radar/news.json.xz';gof=lambda s:1+64*((s-1)//64);nm=lambda s:' '.join(s.split())
def u(w):
    try:return float(w[:-1])*{'K':1e3,'M':1e6,'B':1e9}[w[-1]] if w[-1:] in('K','M','B') else float((w or '0').replace(',',''))
    except ValueError:return 0.0
i0=lambda x:int(x) if x.isdigit() else 0
rd=lambda n:[l.split('|') for l in open(W+n,encoding='utf-8').read().split('\n')[1:] if l]
rj=lambda n,e:json.load(open(W+n,encoding='utf-8')) if os.path.exists(W+n) else e
def wj(n,o):json.dump(o,open(W+n,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
now=datetime.datetime.now(datetime.timezone.utc);day=(now+datetime.timedelta(hours=3)).date().isoformat()
if len(sys.argv)>2:day=sys.argv[2]
DT=rj('full/dates.json',{});up=int(datetime.datetime.fromisoformat(rj('meta.json',{})['updated']).timestamp());ST={int(r[0]):r for r in rd('full/states.csv')}
def hk(m):
    h=2166136261
    for c in '|'+m:h=((h^ord(c))*16777619)&0xffffffff
    o=''
    while h:h,r=divmod(h,36);o='0123456789abcdefghijklmnopqrstuvwxyz'[r]+o
    return o or '0'
def snap():
    O={};C={};dup=collections.defaultdict(collections.Counter)
    for f in sorted(os.listdir(W+'full')):
        if not f.startswith('deep-'):continue
        for r in rd('full/'+f):
            s=int(r[0]);k=nm('|'.join(r[9:]));dup[s][k]+=1;C[(s,k)]=r[7]
            if s not in O:O[s]=dict(t=DT.get(str(s),up),w=round(u(ST[s][3])/1e6) if s in ST else 0,p={},a={})
            O[s]['p'][k]=[r[1],i0(r[2]),round(u(r[3])/1e5),i0(r[4])]
    # two players of one name in one state cannot be told apart
    for s in O:
        for k,c in dup[s].items():
            if c>1:del O[s]['p'][k]
    for r in rd('full/alliances.csv'):
        if r[1] and int(r[0]) in O:O[int(r[0])]['a'][r[1]]=['|'.join(r[10:]),round(u(r[5])/1e6),i0(r[3])]
    return O,C
N,CC=snap()
K=json.load(lzma.open(KEEP,'rt',encoding='utf-8')) if os.path.exists(KEEP) else None
if K:
    for k in('base','cur'):K[k]={int(s):v for s,v in K[k].items()}
else:K=dict(day=day,base=N,cur=N)
D=datetime.date.fromisoformat
# the highest power of the last week, where it is above the one of the day before: an army that comes back from the hospital is not growth
HI={int(s):v for s,v in K.get('hi',{}).items()}
def high(s,k,p,d):
    q=HI.setdefault(s,{}).get(k)
    if not q or p>=q[0]:HI[s][k]=[p,d]
if K['day']!=day:
    for s,v in K['cur'].items():
        for k,x in v['p'].items():
            b=K['base'].get(s,{'p':{}})['p'].get(k)
            if b and b[2]>x[2]:high(s,k,b[2],K['day'])
    K['base'],K['day']=K['cur'],day
base=K['base']
if os.path.exists(W+'radar/week.json.xz'):
    Q=json.load(lzma.open(W+'radar/week.json.xz','rt',encoding='utf-8'))
    for z,L in Q['h'].items():
        s,k=z.split('|',1);s,k=int(s),nm(k);b=base.get(s,{'p':{}})['p'].get(k)
        for d,v in zip(Q['days'],L):
            if b and v and d<day and round(v/100)>b[2]:high(s,k,round(v/100),d)
HI={s:{k:q for k,q in v.items() if (D(day)-D(q[1])).days<=8 and k in base.get(s,{'p':{}})['p'] and q[0]>base[s]['p'][k][2]} for s,v in HI.items()};HI={s:v for s,v in HI.items() if v}
# a headquarters never shrinks: a lower number is an older reading
for s,v in N.items():
    o=base.get(s)
    if o:
        for k,p in v['p'].items():
            if k in o['p'] and p[1]<o['p'][k][1]:p[1]=o['p'][k][1]
os.makedirs(W+'news',exist_ok=True)
rank=lambda d,i:{k:n+1 for n,(k,_) in enumerate(sorted(d.items(),key=lambda x:-x[1][i]))}
WR=lambda Z:{k:i+1 for i,(p,k) in enumerate(sorted(((p[2],(s,k)) for s,v in Z.items() for k,p in v['p'].items()),reverse=True)[:400])}
w0,w1=WR(base),WR(N);SR=lambda Z:{s:i+1 for i,(s,v) in enumerate(sorted(Z.items(),key=lambda x:-x[1]['w']))}
s0,s1=SR(base),SR(N)
def state(s):
    a,b=base[s],N[s];A,B=a['p'],b['p'];E=[];ra,rb=rank(A,2),rank(B,2);who=lambda k:[k,B[k][0],CC.get((s,k),'')];both=[k for k in B if k in A]
    # an alliance whose members nearly all carry one new tag was renamed; that is one piece of news, not a hundred
    mv=collections.defaultdict(collections.Counter)
    for k in both:mv[A[k][0]][B[k][0]]+=1
    ren={}
    for t,c in mv.items():
        n,k=c.most_common(1)[0]
        if t and n and n!=t and k>=5 and k>=.6*sum(c.values()) and t not in b['a'] and n not in a['a']:ren[t]=n;E.append((45+k/5,['rn',t,n,b['a'].get(n,[''])[0]]))
    for k in both:
        x,y=A[k],B[k];h=max(x[2],HI.get(s,{}).get(k,[0])[0]);d=y[2]-h
        if 0<x[1]<y[1]:E.append((y[1]*2+(y[1]-x[1])*4+(30 if y[1]>=35 else 0),['hq',*who(k),x[1],y[1]]))
        if x[2] and d>=50 and d>=.03*h and d<1.5*h:E.append((25+d/25+40*d/h,['pw',*who(k),d,y[2]]))
        q=y[3]-x[3]
        if x[3] and q>=200000 and q<3*x[3]+10**7:E.append((20+q/60000,['kl',*who(k),q,y[3]]))
        i,j=ra[k],rb[k]
        if j<i and j<=10 and y[2]>x[2]:E.append((90-6*j+min(i-j,10),['rk',*who(k),i,j]))
        t0,t1=ren.get(x[0],x[0]),y[0]
        if t1 and t0!=t1 and (rb[k]<=100 or y[1]>=30):E.append((40-rb[k]/4,['mv',*who(k),x[0],t1]))
        o,w=w0.get((s,k)),w1.get((s,k))
        if w and w<=100 and (o is None or w<o) and y[2]>x[2]:E.append((150-w+(20 if o is None or o>100 else 0),['wr',*who(k),o or 0,w]))
    qa,qb=rank(a['a'],1),rank(b['a'],1)
    for t,x in b['a'].items():
        o=a['a'].get(t)
        if not o:continue
        full=abs(x[2]-o[2])<=max(5,.1*o[2])
        if full and qb[t]<qa[t] and qb[t]<=10 and x[1]>o[1]:E.append((75-6*qb[t],['ar',t,x[0],qa[t],qb[t]]))
        d=x[1]-o[1]
        if full and o[1] and d>=300 and d>=.04*o[1] and d<.6*o[1]:E.append((18+d/60,['ag',t,x[0],d,x[1]]))
    if s in s0 and s1[s]<s0[s] and s1[s]<=300 and b['w']>a['w']:E.append((60+max(0,60-s1[s]),['sr',s0[s],s1[s]]))
    # at most this many of a kind, the most important first
    E.sort(key=lambda e:-e[0]);n=collections.Counter();o=[];cap=dict(hq=80,pw=50,kl=10,rk=10,mv=40,wr=10,ar=10,ag=10,rn=5,sr=1)
    for w,e in E:
        n[e[0]]+=1
        if n[e[0]]<=cap[e[0]]:o.append([round(w)]+e)
    # everyone whose numbers moved, for the visitor's own line: change of power (0.1M), place before and now, headquarters before and now
    return o,{hk(k):[B[k][2]-A[k][2],ra[k],rb[k],A[k][1],B[k][1]] for k in both if B[k][2]!=A[k][2] or A[k][1]<B[k][1]}
for s,v in N.items():
    if s in base and v['t']>base[s]['t']:
        e,m=state(s)
        if e or m:wj(f'news/{s}.json',dict(d=v['t'],f=base[s]['t'],e=e,m=m))
# the most important news of each group and of the whole game, from the states renewed within the last day and a half
now=now.timestamp() if len(sys.argv)<3 else 0;G=collections.defaultdict(list);at={};n=0
for s in N:
    v=rj(f'news/{s}.json',None)
    if v and v['d']>now-40*3600:
        n+=1;G[gof(s)]+=[[s]+e for e in v['e']];G['all']+=[[s]+e for e in v['e']]
        for g in(gof(s),'all'):at[g]=max(at.get(g,0),v['d'])
for g in ['all']+sorted({gof(s) for s in N}):
    L=sorted(G[g],key=lambda e:-e[1]);c=collections.Counter();o=[]
    for e in L:
        c[e[2]]+=1
        if c[e[2]]<=40:o.append(e)
    wj(f"news/{'all' if g=='all' else 'g%d'%g}.json",dict(d=at.get(g,0),n=c,e=o))
K['cur']=N;K['hi']=HI
with lzma.open(KEEP,'wb') as f:f.write(json.dumps(K,ensure_ascii=False,separators=(',',':')).encode())
print('day',day,'states with news',n,dict(collections.Counter(e[2] for e in G['all'])))
