# Shows the flag that the game itself shows. A country without a flag in the game appears there under the United Nations flag.
# Usage: python3 flags.py <site folder>, after apply.py and before news.py
import glob,json,sys
W=sys.argv[1].rstrip('/')+'/';NOFLAG={'sy'};n=0
def table(f,i,drop=0):
    global n
    L=open(f,encoding='utf-8').read().split('\n');o=L[:1];m=n
    for l in L[1:]:
        r=l.split('|')
        if len(r)>i and r[i].lower() in NOFLAG:
            n+=1
            if drop:continue
            r[i]='UN' if r[i].isupper() else 'un';l='|'.join(r)
        o.append(l)
    if n!=m:open(f,'w',encoding='utf-8').write('\n'.join(o))
for f in glob.glob(W+'full/deep-*.csv'):table(f,7)
for f in glob.glob(W+'full/p/*.csv')+glob.glob(W+'full/more-*.csv'):table(f,2)
for f in('countries','cctop'):table(W+f'full/{f}.csv',0,1)
def swap(o):
    global n
    if isinstance(o,list):
        for i,x in enumerate(o):
            if isinstance(x,str) and x in NOFLAG and i in K:o[i]='un';n+=1
            elif isinstance(x,(list,dict)):swap(x)
    elif isinstance(o,dict):
        for x in o.values():swap(x)
def tree(f,k):
    global K
    K=k;J=json.load(open(f,encoding='utf-8'));m=n;swap(J)
    if n!=m:json.dump(J,open(f,'w',encoding='utf-8'),ensure_ascii=False,separators=(',',':'))
for f in glob.glob(W+'full/players-*.json'):tree(f,{5})
for f in glob.glob(W+'news/*.json'):tree(f,{4,5})
print('flags changed',n)
