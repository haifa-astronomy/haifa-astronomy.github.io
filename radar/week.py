# Keeps the last days' power of every player with a full record, so that "growth in 7 days" always belongs to the power shown beside it.
# Usage: python3 week.py <site folder> in   (before apply.py: takes over a newly read growth)
#        python3 week.py <site folder> out  (after apply.py: writes today's power and the growth that follows from it)
import datetime,glob,json,lzma,os,sys
W=sys.argv[1].rstrip('/')+'/';KEEP=W+'radar/week.json.xz'
D=datetime.date;today=D.fromisoformat(sys.argv[3]) if len(sys.argv)>3 else (datetime.datetime.now(datetime.timezone.utc)+datetime.timedelta(hours=3)).date()
K=json.load(lzma.open(KEEP,'rt',encoding='utf-8')) if os.path.exists(KEEP) else dict(days=[],src={},out={},h={})
H={k:{d:v for d,v in zip(K['days'],L) if v is not None} for k,L in K['h'].items()}
back=lambda n:(today-datetime.timedelta(days=n)).isoformat()
def num(x):
    try:return round(float(x))
    except ValueError:return None
seen=set()
for n in sorted(glob.glob(W+'full/p/*.csv')+glob.glob(W+'full/more-*.csv')):
    L=open(n,encoding='utf-8').read().split('\n');o=L[:1]
    for l in L[1:]:
        r=l.split('|')
        if len(r)<19:o.append(l);continue
        k=r[0]+'|'+'|'.join(r[18:]);p,g=num(r[5]),num(r[14]);seen.add(k)
        if p is not None:
            h=H.setdefault(k,{})
            if sys.argv[2]=='in':
                # a growth that is neither the last one read nor the last one written here is new, and tells the power of a week ago
                if g is not None and g!=K['src'].get(k) and g!=K['out'].get(k):K['src'][k]=g;h[back(7)]=p-g
            else:
                h[back(0)]=p;w=next((h[back(a)] for a in(7,8,6,9) if back(a) in h),None)
                r[14]='' if w is None else str(p-w)
                if w is None:K['out'].pop(k,None)
                else:K['out'][k]=p-w
        o.append('|'.join(r))
    if sys.argv[2]=='out':open(n,'w',encoding='utf-8').write('\n'.join(o))
old=back(9);H={k:{d:v for d,v in h.items() if d>=old} for k,h in H.items()};H={k:h for k,h in H.items() if h}
days=sorted({d for h in H.values() for d in h});K=dict(days=days,src={k:v for k,v in K['src'].items() if k in H},out={k:v for k,v in K['out'].items() if k in H},h={k:[h.get(d) for d in days] for k,h in H.items()})
with lzma.open(KEEP,'wb') as f:f.write(json.dumps(K,ensure_ascii=False,separators=(',',':')).encode())
print('week',sys.argv[2],today,'players',len(H),'with growth',len(K['out']),'days',days)
