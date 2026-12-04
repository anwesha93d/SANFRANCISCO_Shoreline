exec(open('test_speed_up_waterfront_guarded.py').read().split("fast.apply(s,plan)")[0])
key=next(iter(plan['expected'])); plan['expected'][key][0]=None
try:
 fast.apply(s,plan)
 raise AssertionError('Failure injection did not fire')
except RuntimeError as e:
 print('Injected:',str(e))
assert r.ExportToString()==before
print('PASS automatic rollback after injected validation failure')
