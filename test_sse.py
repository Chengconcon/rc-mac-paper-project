import urllib.request, json, time

req = urllib.request.Request(
    'http://127.0.0.1:8000/api/run',
    data=json.dumps({'scenario':'star_monitoring_demo_simple'}).encode(),
    headers={'Content-Type':'application/json'},
    method='POST'
)
t0 = time.time()
print("Connecting to /api/run ...")
with urllib.request.urlopen(req, timeout=30) as r:
    for raw in r:
        line = raw.decode('utf-8','replace').strip()
        if not line.startswith('data:'):
            continue
        d = json.loads(line[5:].strip())
        t = d['type']
        if t == 'start':
            print('[start] scenario=%s' % d['scenario'])
        elif t == 'log':
            print('  %s' % d['message'][:90])
        elif t == 'done':
            print('[DONE] exit=%s rows=%s elapsed=%.1fs' % (d['exit_code'], len(d.get('results',[])), time.time()-t0))
            break
        elif t == 'error':
            print('[ERROR] exit=%s' % d['exit_code'])
            break
print('stream_closed')
