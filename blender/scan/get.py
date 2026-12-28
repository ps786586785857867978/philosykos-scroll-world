import json,os,subprocess,sys,urllib.request
def api(a): return json.load(urllib.request.urlopen(urllib.request.Request('https://api.polyhaven.com/files/'+a,headers={'User-Agent':'Mozilla/5.0'})))
jobs=[]
for a,res in [('island_tree_02','2k'),('island_tree_01','1k'),('grass_medium_01','1k'),('grass_medium_02','1k'),('grass_bermuda_01','1k'),('flower_ursinia','1k'),('flower_heliophila','1k'),('dandelion_01','1k'),('namaqualand_boulder_03','1k')]:
    f=api(a)['blend'];res=res if res in f else sorted(f)[0];b=f[res]['blend'];os.makedirs(a,exist_ok=True)
    jobs.append((b['url'],f'{a}/{a}.blend',b['size']))
    for p,v in b['include'].items(): os.makedirs(os.path.dirname(f'{a}/{p}'),exist_ok=True);jobs.append((v['url'],f'{a}/{p}',v['size']))
for t in ('stony_dirt_path','dry_ground_rocks'):
    try: f=api(t)
    except Exception as e: print(t,e);continue
    m={k.lower():k for k in f};os.makedirs('tex/'+t,exist_ok=True)
    for w,ks in (('diff',('diffuse','diff')),('disp',('displacement','disp')),('rough',('rough',)),('nor',('nor_gl',))):
        k=next((m[x] for x in ks if x in m),None)
        if k: v=f[k]['2k']['jpg'];jobs.append((v['url'],f'tex/{t}/{w}.jpg',v['size']))
for h in ('kiara_8_sunset','kiara_7_late-afternoon'):
    v=api(h)['hdri']['8k']['hdr'];jobs.append((v['url'],f'{h}.hdr',v['size']))
print(len(jobs),'files',sum(j[2] for j in jobs)//10**6,'MB')
json.dump(jobs,open('jobs.json','w'))
with open('list','w') as o:
    for u,p,s in jobs: o.write(f'url = "{u}"\noutput = "{p}"\n')
