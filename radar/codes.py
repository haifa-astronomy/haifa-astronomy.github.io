# Gift codes of the game: read from two public lists, joined into codes.json. A code's end is a day at 02:00 UTC (midnight of the game's clock).
import json,re,sys,html,subprocess,datetime as dt
U=dt.timezone.utc;NOW=dt.datetime.now(U);OUT='codes.json'
SRC=[('lastz.gg','https://lastz.gg/last-z-gift-codes'),('Last Z Guides','https://lastzguides.com/codes.html')]
OK=re.compile(r'^(?=.*[A-Z])[A-Z0-9]{4,24}$')
day=lambda t:dt.datetime.strptime(re.sub(r'\s+',' ',t),'%b %d, %Y' if len(t.split()[0])==3 else '%B %d, %Y').date().isoformat()
D=r'[A-Z][a-z]{2,8} \d{1,2}, 20\d\d'
def page(u):
    r=subprocess.run(['curl','-sSL','--compressed','--max-time','40','-A','HaifaAstronomy/1.0 (+https://haifa-astronomy.github.io)',u],capture_output=True,text=True)
    if r.returncode or len(r.stdout)<2000: raise ValueError('page not read')
    return r.stdout
def words(h):
    h=re.sub(r'(?s)<(script|style|svg|head)\b.*?</\1>|<!--.*?-->',' ',h)
    return [w for w in (re.sub(r'\s+',' ',html.unescape(x)).strip() for x in re.split(r'<[^>]*>',h)) if w]
def gg(h):
    C={};d=re.search(r'last checked\D{0,40}?('+D+')',' '.join(words(h)),re.I)
    for r in re.findall(r'(?s)<tr\b.*?</tr>',h):
        w=words(r)
        if len(w)==4 and OK.match(w[0]) and w[1].lower() in('active','lifetime') and re.fullmatch(D,w[2]):
            C[w[0]]=dict(on=True,life=w[1].lower()=='lifetime',**{'from':day(w[2])},**({'exp':day(w[3])} if re.fullmatch(D,w[3]) else {}))
    W=words(h)
    for i,x in enumerate(W):
        if OK.match(x) and x not in C:
            t=' '.join(W[i+1:i+9]);m=re.match(r'(?:(?!'+D+r').){0,120}?('+D+r')\s*·\s*Exp ('+D+r')\s+expired',t)
            if m:C[x]={'on':False,'from':day(m[1]),'exp':day(m[2])}
    return day(d[1]),C
def guides(h):
    W=words(h);T=' '.join(W);d=re.search(r'Last checked ('+D+')',T);C={}
    for i,x in enumerate(W[1:-1],1):
        if OK.match(x) and W[i-1] in('Active','Expired') and x not in C:
            m=re.search(r'First seen ('+D+')',W[i+1]);C[x]={'on':W[i-1]=='Active',**({'from':day(m[1])} if m else {})}
    return day(d[1]),C
def join(old,G):
    A={c['c']:c for c in old.get('c',[])};names=set(A)
    for s in G.values():names|=set(s['c'])
    out=[]
    for k in names:
        p=A.get(k,{});S=[(v['d'],v['c'][k]) for v in G.values() if k in v['c']]
        c={'c':k};f=[x['from'] for _,x in S if 'from' in x]+([p['from']] if 'from' in p else [])
        e=[x['exp'] for _,x in S if 'exp' in x] or ([p['exp']] if 'exp' in p else [])
        if f:c['from']=min(f)
        if e:c['exp']=max(e)
        life=any(x.get('life') for _,x in S) or p.get('life') and not e
        if life:c['life']=1
        # the list that looked last decides; a list that is silent about a code says nothing
        if S:
            last=max(d for d,_ in S);on=all(x['on'] for d,x in S if d==last)
        else:on=False
        if e and dt.datetime.fromisoformat(c['exp']+'T02:00:00+00:00')<=NOW:on=False
        elif not e and not life and on and f and (NOW.date()-dt.date.fromisoformat(c['from'])).days>45 and len(S)<2:on=False
        if not on:c['off']=1
        out.append(c)
    on=[c for c in out if 'off' not in c];off=sorted((c for c in out if 'off' in c),key=lambda c:(c.get('exp') or c.get('from') or '',c['c']),reverse=True)[:30]
    return sorted(on,key=lambda c:(c.get('life',0),c.get('exp','9'),c['c']))+off
def main():
    try:old=json.load(open(OUT))
    except Exception:old={}
    G={}
    for (n,u),f in zip(SRC,(gg,guides)):
        try:
            d,c=f(page(u))
            if len(c)<4:raise ValueError('only %d codes'%len(c))
            G[n]={'d':d,'c':c};print(n,d,len(c),'codes',sum(x['on'] for x in c.values()),'working')
        except Exception as e:print(n,'not read:',type(e).__name__,e)
    if not G:sys.exit('no list was read')
    # a list that failed today keeps what it said last time
    for n,v in (old.get('raw') or {}).items():G.setdefault(n,v)
    r={'t':NOW.isoformat(timespec='seconds'),'s':[[n,G[n]['d']] for n,_ in SRC if n in G],'c':join(old,G)}
    r['raw']={n:{'d':v['d'],'c':{k:x for k,x in v['c'].items() if x['on'] or x.get('from','')>=(NOW-dt.timedelta(60)).date().isoformat()}} for n,v in G.items()}
    json.dump(r,open(OUT,'w'),separators=(',',':'),ensure_ascii=False)
    for c in r['c'][:16]:print(c)
if __name__=='__main__':main()
