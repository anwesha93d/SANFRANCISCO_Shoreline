exec(open('temp_timing_inventory.py').read().split('from collections import Counter')[0])
for p in paths:
 t=r.ListTimeSamplesForPath(p)
 if len(t)==8 or len(t)==1023 or str(p).startswith('/SeaLevelDisplay'): print(p,'times',t[:4],t[-4:],'values',r.QueryTimeSample(p,t[0]),r.QueryTimeSample(p,t[-1]))
