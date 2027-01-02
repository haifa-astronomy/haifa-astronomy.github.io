# Puts the newest numbers read by fetch.py into the site's data files. Usage: python3 apply.py <site folder> <data.json.gz>
import gzip,json,os,sys,time,datetime,collections
W,src=sys.argv[1].rstrip('/')+'/',sys.argv[2];d=json.load(gzip.open(src,'rt',encoding='utf-8'));HOME=341
now=time.time();c=lambda s:str(s).replace('|','¦').replace('\n',' ');nm=lambda s:' '.join(c(s).split());gof=lambda s:1+64*((s-1)//64)
u=lambda w:float(w[:-1])*{'K':1e3,'M':1e6,'B':1e9}[w[-1]] if w and w[-1] in 'KMB' else float((w or '0').replace(',',''))
fm=lambda x:'%.2fB'%(x/1e9) if x>=1e9 else '%.1fM'%(x/1e6) if x>=1e6 else str(round(x))
def rd(n):
    L=open(W+n,encoding='utf-8').read().split('\n');return L[0],[l.split('|') for l in L[1:] if l]
def wr(n,h,R):
    with open(W+n,'w',encoding='utf-8') as f:f.write(h+'\n');f.writelines('|'.join(map(str,r))+'\n' for r in R)
wj=lambda n,o:json.dump(o,open(W+n,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'));rj=lambda n:json.load(open(W+n,encoding='utf-8'))
SJ=json.load(open(sys.argv[3])) if len(sys.argv)>3 else dict(s={});SRC=SJ['s']
# a reading counts only when it is newer than the daily copy's own numbers for that state
AL=[a for a in d['alliances'] if now-a['t']<20*86400 and a['t']>SRC.get(str(a['s']),['',now-30*3600])[1]];BY=collections.defaultdict(dict)
hA,A=rd('full/alliances.csv');listed=collections.defaultdict(set)
for r in A:listed[int(r[0])].add(r[1])
# a player is found by state and name; the newest reading wins
for a in sorted(AL,key=lambda a:a['t']):
    for m in a['m']:
        if m[1] and m[3]:BY[a['s']][nm(m[0])]=dict(name=c(m[0]),tag=c(a['tag']),p=m[1],k=m[2] or 0,hq=m[3],x=m[5],y=m[6],new=c(a['tag']) in listed[a['s']])
read=collections.defaultdict(set)
for a in AL:
    if a['full']:read[a['s']].add(c(a['tag']))
whole={s for s in BY if listed[s]<=read[s]}
st=collections.Counter()
for r in A:
    a=next((a for a in AL if a['s']==int(r[0]) and c(a['tag'])==r[1]),None) if int(r[0]) in BY else None
    # far more than 100 members means that the older copy counts two alliances of one tag together: leave it
    if a and int(r[3] or 0)<=110:
        r[3]=a['n'] or r[3];r[4]=a['kills'] or r[4];r[5]=fm(a['power']) if a['power'] else r[5];st['alliances']+=1
wr('full/alliances.csv',hA,A)
# full records: state|tag|country|t10|hq|power_k|f1_k|kills|...|state_rank|rank_shift|name
for s,P in BY.items():
    n=f'full/p/{s}.csv'
    if not os.path.exists(W+n):continue
    h,R=rd(n);seen=set();o=[]
    for r in R:
        v=P.get(nm('|'.join(r[18:])))
        if v:
            seen.add(nm(v['name']));st['levels']+=r[4]!=str(v['hq']);st['players']+=1
            r[1],r[4],r[5],r[7]=v['tag'],v['hq'],round(v['p']/1e3),v['k']
        elif s in whole and r[1] in read[s]:st['left']+=1;continue
        o.append(r)
    for k,v in P.items():
        if k not in seen and v['new']:st['added']+=1;o.append([s,v['tag'],'','',v['hq'],round(v['p']/1e3),'',v['k']]+['']*10+[v['name']])
    o.sort(key=lambda r:-float(r[5] or 0))
    for i,r in enumerate(o):r[16]=i+1
    wr(n,h,o)
    if s in whole:st[f'rows in {s}']=len(o)
for n in sorted({s and f'full/more-{gof(s)}.csv' for s in BY}):
    if not os.path.exists(W+n):continue
    h,R=rd(n)
    for r in R:
        v=BY.get(int(r[0]),{}).get(nm('|'.join(r[18:])))
        if v:r[1],r[4],r[5],r[7]=v['tag'],v['hq'],round(v['p']/1e3),v['k']
    wr(n,h,R)
# each state's list: state|tag|hq|power|kills|f1|rank|country|t10|name
top={}
for g in sorted({gof(s) for s in BY}):
    h,R=rd(f'full/deep-{g}.csv');S=collections.OrderedDict()
    for r in R:S.setdefault(int(r[0]),[]).append(r)
    for s,L in S.items():
        if s in BY:
            P=BY[s];seen=set();o=[]
            for r in L:
                k=nm('|'.join(r[9:]));v=P.get(k);p=u(r[3])
                if v:seen.add(k);r[1],r[2],r[3],r[4]=v['tag'],v['hq'],fm(v['p']),v['k'];p=v['p']
                elif s in whole and r[1] in read[s]:continue
                o.append((p,r))
            o+=[(v['p'],[s,v['tag'],v['hq'],fm(v['p']),v['k'],'','','','',v['name']]) for k,v in P.items() if k not in seen and v['new']]
            o.sort(key=lambda x:-x[0]);o=o if s==HOME or len(L)!=200 else o[:200]
            for i,(p,r) in enumerate(o):r[6]=i+1 if r[6]!='' or s in whole else ''
            S[s]=[r for p,r in o]
        top[s]=[(u(str(r[3])),'|'.join(r[9:])) for r in S[s][:3]]
    wr(f'full/deep-{g}.csv',h,[r for L in S.values() for r in L])
# lists of the strongest: name, tag, state, value, hq, country, t10
for g in ['all']+sorted({gof(s) for s in BY}):
    J=rj(f'full/players-{g}.json')
    for b,L in J.items():
        for x in L:
            v=BY.get(x[2],{}).get(nm(x[0]))
            if v:
                x[1],x[4]=v['tag'],str(v['hq'])
                if b=='power':x[3]=fm(v['p'])
                if b=='most-kills':x[3]=f"{v['k']:,}"
        if b in('power','most-kills') and L:
            f='p' if b=='power' else 'k';low=u(L[-1][3]);have={(x[2],nm(x[0])) for x in L};N=len(L)
            L+=[[v['name'],v['tag'],s,fm(v['p']) if f=='p' else f"{v['k']:,}",str(v['hq']),'',0] for s,P in BY.items() if g=='all' or gof(s)==g for k,v in P.items() if v['new'] and v[f]>low and (s,k) not in have]
            L.sort(key=lambda x:-u(x[3]));del L[N:]
    wj(f'full/players-{g}.json',J)
h,R=rd('full/cctop.csv')
for r in R:
    v=BY.get(int(r[1]),{}).get(nm('|'.join(r[8:])))
    if v:r[2],r[3],r[4],r[5]=v['tag'],v['hq'],fm(v['p']),v['k']
R.sort(key=lambda r:(r[0],-u(str(r[4]))));wr('full/cctop.csv',h,R)
C=rj('full/crowns.json');ally={}
for s in top:
    if top[s] and s in BY:C['p'][str(s)]=[x[1] for x in top[s]]
for r in A:
    if int(r[0]) in BY and u(str(r[5]))>ally.get(r[0],(0,))[0]:ally[r[0]]=(u(str(r[5])),r[1])
C['a'].update({s:v[1] for s,v in ally.items()})
for g in {gof(s) for s in BY}:
    p,s,n=max((L[0][0],s,L[0][1]) for s,L in top.items() if gof(s)==g and L);C['g'][str(g)]=[s,n]
wj('full/crowns.json',C)
if HOME in BY:
    P=BY[HOME];T=rj('full/trend.json');day=datetime.datetime.fromtimestamp(max(a['t'] for a in AL if a['s']==HOME),datetime.timezone.utc).date().isoformat();N={}
    for k,L in T.items():
        v=P.get(nm(k.split('|',1)[1]))
        if v:k=v['tag']+'|'+k.split('|',1)[1];L=[x for x in L if x[0]<day]+[[day,round(v['p']/1e3),v['k']]]
        N[k]=L
    wj('full/trend.json',N)
    M=rj(f'full/map-{HOME}.json');new={};old=[]
    for b in M['bases']:
        v=P.get(nm(b[2]))
        if v and v['x']:new[(v['x'],v['y'])]=[v['x'],v['y'],b[2],v['tag'],v['hq']]
        elif v:old.append(b[:3]+[v['tag'],v['hq']])
        else:old.append(b)
    M['bases']=list(new.values())+[b for b in old if (b[0],b[1]) not in new];wj(f'full/map-{HOME}.json',M)
print('states',len(BY),'whole',len(whole),dict(st))
# the day on which each state's numbers were last renewed, for its page
if SRC:wj('full/dates.json',{s:max(v[1],SJ.get('r',{}).get(s,0)) for s,v in SRC.items()})
