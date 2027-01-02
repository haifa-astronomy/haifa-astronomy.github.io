# Reads alliances and their members from the Last Z Radar API within the key's daily limit, the longest-unread first.
import datetime,glob,gzip,hashlib,json,os,subprocess,sys,time,urllib.parse
from concurrent.futures import ThreadPoolExecutor
API='https://api.lastzradar.com/v1';KEY=os.environ['RADAR_KEY'];HOME=341;HG=321;KEEP=20*86400
OUT='radar/data.json.gz';cap=int(sys.argv[1]) if len(sys.argv)>1 else 10**6
def get(p):
    for i in range(3):
        r=subprocess.run(['curl','-sS','--compressed','--max-time','40','-A','HaifaAstronomy/1.0 (+https://haifa-astronomy.github.io)','-H','@-','-w','\n%{http_code}',API+p],input=f'Authorization: Bearer {KEY}',capture_output=True,text=True)
        b,_,c=r.stdout.rpartition('\n')
        if c=='200':return json.loads(b)
        if c in('404','409'):return None
        if c in('401','403'):raise SystemExit('key refused: '+c)
        if c=='429' and 'daily_limit' in b:return 'STOP'
        time.sleep(3*(i+1))
    return 0
old={}
if os.path.exists(OUT):old={(a['s'],a['tag']):a for a in json.load(gzip.open(OUT,'rt',encoding='utf-8'))['alliances']}
now=int(time.time());q=get('/quota')['quota'];left=max(0,min(q['remaining']-5,cap));print('limit',q['limit'],'left today',q['remaining'],'using at most',left)
# When did each state's numbers last change in the daily copy? Worked out once for every new copy, before anything is put on top.
SRC='radar/source.json';up=int(datetime.datetime.fromisoformat(json.load(open('meta.json'))['updated']).timestamp())
src=json.load(open(SRC)) if os.path.exists(SRC) else dict(at=0,s={})
if up>src['at']:
    H={}
    for f in sorted(glob.glob('full/deep-*.csv')):
        for l in open(f,encoding='utf-8').read().split('\n')[1:]:
            if l:H.setdefault(l.split('|',1)[0],[]).append('|'.join(l.split('|')[2:5]))
    ch=0
    for k,v in H.items():
        h=hashlib.md5('\n'.join(sorted(v)).encode()).hexdigest()[:10];o=src['s'].get(k)
        if not o or o[0]!=h:src['s'][k]=[h,up];ch+=1
    src['at']=up;json.dump(src,open(SRC,'w'),separators=(',',':'));print('new copy: numbers changed in',ch,'of',len(H),'states')
L=[l.rstrip('\n').split('|') for l in open('full/alliances.csv',encoding='utf-8')][1:]
u=lambda w:float(w[:-1])*{'K':1e3,'M':1e6,'B':1e9}[w[-1]] if w and w[-1] in 'KMB' else float(w or 0)
R={}
for x in L:
    if x[1]:R.setdefault(int(x[0]),[]).append((-u(x[5]),x[1]))
rank={(s,t):i for s,v in R.items() for i,(_,t) in enumerate(sorted(v))}
age=lambda k:now-old[k]['t'] if k in old else 10**9
stale=lambda s:src['s'].get(str(s),['',0])[1]<src['at']
# The home state whole and first. Then, state by state, the 20 strongest alliances of the states that the daily copy did not renew:
# the home group before the others, and among them the state whose numbers are oldest.
last=lambda s:max(src['s'].get(str(s),['',0])[1],src.setdefault('r',{}).get(str(s),0))
home=sorted((k for k in rank if k[0]==HOME and age(k)>3*3600),key=lambda k:rank[k]);S=sorted((s for s in R if s!=HOME),key=lambda s:(not stale(s),not HG<=s<HG+64,last(s),s))
rest=[(s,t) for s in S for t in sorted((t for _,t in R[s]),key=lambda t:rank[(s,t)])[:20] if age((s,t))>20*3600]
todo=(home+rest)[:left]
print('states not renewed by the copy',sum(stale(s) for s in R))
def one(k):
    r=get(f'/alliances/{k[0]}/'+urllib.parse.quote(k[1],safe='')+'?fresh=1')
    if r in(None,0,'STOP'):return k,r
    r=r.get('alliance',r) if 'members' not in r else r
    M=[[m['name'],m.get('power'),m.get('kills'),m.get('hq_level'),m.get('rank'),m.get('x'),m.get('y'),m.get('country') or ''] for m in r.get('members') or []]
    return k,dict(s=k[0],tag=r['tag'],name=r['name'],power=r.get('power'),kills=r.get('kills'),n=r.get('member_count'),full=r.get('roster_complete'),t=now-int(r.get('age_seconds') or 0),m=M,_=sorted(r),_m=sorted((r.get('members') or [{}])[0]))
new={};miss=[];bad=set()
with ThreadPoolExecutor(3) as ex:
    for k,r in ex.map(one,todo):
        if r is None:miss.append(k)
        elif r in(0,'STOP'):bad.add(k)
        else:
            f=r.pop('_'),r.pop('_m')
            if not new:print('fields',*f)
            new[(r['s'],r['tag'])]=r
print('asked',len(todo),'read',len(new),'gone',len(miss),miss[:20],'failed',len(bad))
asked=set(todo)-bad
assert new or not todo,'NOTHING READ'
for k in miss:old.pop(k,None)
old.update(new);keep=[a for a in old.values() if now-a['t']<KEEP and a['t']>src['s'].get(str(a['s']),['',0])[1]]
for s in {k[0] for k in todo}:
    if all((s,t) in asked or age((s,t))<86400 for _,t in R[s] if rank[(s,t)]<20):src['r'][str(s)]=now
json.dump(src,open(SRC,'w'),separators=(',',':'))
print('finished states',len({k[0] for k in todo if src['r'].get(str(k[0]))==now}))
with gzip.GzipFile(OUT,'wb',mtime=0) as f:f.write(json.dumps(dict(at=now,alliances=sorted(keep,key=lambda a:(a['s'],a['tag']))),ensure_ascii=False,separators=(',',':')).encode())
print('kept',len(keep),'alliances,',sum(len(a['m']) for a in keep),'players, states',len({a['s'] for a in keep}))
