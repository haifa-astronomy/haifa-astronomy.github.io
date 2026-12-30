# Reads alliances and their members from the Last Z Radar API within the key's daily limit, the longest-unread first.
import gzip,json,os,subprocess,sys,time,urllib.parse
from concurrent.futures import ThreadPoolExecutor
API='https://api.lastzradar.com/v1';KEY=os.environ['RADAR_KEY'];HOME=341;HG=321;KEEP=3*86400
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
now=int(time.time());q=get('/quota')['quota'];left=min(q['remaining']-5,cap);print('limit',q['limit'],'left today',q['remaining'],'using at most',left)
L=[l.rstrip('\n').split('|') for l in open('full/alliances.csv',encoding='utf-8')][1:]
want={(int(x[0]),x[1]):int(x[3] or 0) for x in L if x[1]}
for t in json.load(open('radar/tags.json')):want.setdefault((HOME,t),1)
age=lambda k:old[k]['t'] if k in old else 0
def tier(k):
    s,t=k
    if s==HOME:return 0
    if HG<=s<HG+64:return 1 if want[k]>=10 else 3
    return 2 if want[k]>=30 else 4
# the home state every time, then the home group, then every other state as far as the limit reaches
todo=sorted((k for k in want if now-age(k)>4*3600),key=lambda k:(tier(k),age(k)//43200,-want[k]))[:left]
def one(k):
    r=get(f'/alliances/{k[0]}/'+urllib.parse.quote(k[1],safe='')+('?fresh=1' if tier(k)<2 else ''))
    if r in(None,0,'STOP'):return k,r
    r=r.get('alliance',r) if 'members' not in r else r
    M=[[m['name'],m.get('power'),m.get('kills'),m.get('hq_level'),m.get('rank'),m.get('x'),m.get('y'),m.get('country') or ''] for m in r.get('members') or []]
    return k,dict(s=k[0],tag=r['tag'],name=r['name'],power=r.get('power'),kills=r.get('kills'),n=r.get('member_count'),full=r.get('roster_complete'),t=now-int(r.get('age_seconds') or 0),m=M,_=sorted(r),_m=sorted((r.get('members') or [{}])[0]))
new={};miss=[];fail=0
with ThreadPoolExecutor(3) as ex:
    for k,r in ex.map(one,todo):
        if r is None:miss.append(k)
        elif r in(0,'STOP'):fail+=1
        else:
            f=r.pop('_'),r.pop('_m')
            if not new:print('fields',*f)
            new[(r['s'],r['tag'])]=r
print('asked',len(todo),'read',len(new),'gone',len(miss),miss[:20],'failed',fail)
assert new or not todo,'NOTHING READ'
for k in miss:old.pop(k,None)
old.update(new);keep=[a for a in old.values() if now-a['t']<KEEP]
with gzip.GzipFile(OUT,'wb',mtime=0) as f:f.write(json.dumps(dict(at=now,alliances=sorted(keep,key=lambda a:(a['s'],a['tag']))),ensure_ascii=False,separators=(',',':')).encode())
print('kept',len(keep),'alliances,',sum(len(a['m']) for a in keep),'players, states',len({a['s'] for a in keep}))
