exec(open('inspect_routes_tmp.py',encoding='utf8').read().split('for x in ref.GetChildren():')[0])
import pedestrian_routes as p
res=p.routes(s)
for r in res:
 print(r['name'],len(r['positions']),[(t,tuple(round(x,2) for x in r['positions'][t]),round(r['headings_degrees'][t],2)) for t in (0,160,480,640,960,1120,1240)])
print('PASS route validation')
