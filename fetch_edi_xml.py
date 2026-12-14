# Fetch EDI payloads (merge on/off) and generate UBL XML via gateway.
import json
import urllib.request
import http.cookiejar
import sys

BASE = 'https://demo20.odoobulut.com'
GW = 'https://api.projet.solutions'
MOVE_ID = int(sys.argv[1]) if len(sys.argv) > 1 else 37
TAG = sys.argv[2] if len(sys.argv) > 2 else f'move{MOVE_ID}'
ENDPOINT = '/api/ubl/archive-invoice'  # E-Archive profile

cj = http.cookiejar.CookieJar()
opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cj))

def rpc(model, method, args, kwargs=None):
    body = json.dumps({
        'jsonrpc': '2.0', 'method': 'call', 'id': 1,
        'params': {'model': model, 'method': method, 'args': args, 'kwargs': kwargs or {}},
    }).encode()
    req = urllib.request.Request(
        BASE + '/web/dataset/call_kw', data=body,
        headers={'Content-Type': 'application/json'})
    with opener.open(req, timeout=60) as r:
        res = json.loads(r.read())
    if 'error' in res:
        raise RuntimeError(f'{model}.{method}: {res["error"]["data"]["message"]}')
    return res['result']

# 1. Authenticate
body = json.dumps({
    'jsonrpc': '2.0', 'method': 'call', 'id': 1,
    'params': {'db': 'demo20', 'login': 'admin', 'password': 'ps_demo20'},
}).encode()
# db name unknown - try authenticate endpoint variants
for db in ('demo20', 'demo20.odoobulut.com', 'ps_demo20'):
    try:
        req = urllib.request.Request(
            BASE + '/web/session/authenticate', data=body.replace(b'"db": "demo20"', f'"db": "{db}"'.encode()),
            headers={'Content-Type': 'application/json'})
        with opener.open(req, timeout=30) as r:
            res = json.loads(r.read())
        if res.get('result', {}).get('uid'):
            print('auth ok, db =', db)
            break
    except Exception as e:
        print('auth try', db, 'failed:', e)
else:
    sys.exit('authentication failed')

# 2. Company credentials (kept in memory only)
token = rpc('res.company', 'read', [[1], ['api_service_token']])[0]['api_service_token']
cfg = rpc('ir.config_parameter', 'search_read',
          [[['key', '=', 'database.uuid']]], {'fields': ['value']})
dbuuid = cfg[0]['value'] if cfg else None
print('token set:', bool(token), '| dbuuid:', bool(dbuuid))

def get_payload():
    w = rpc('l10n_tr.edi.payload.hook.test.wizard', 'create',
            [{"hook_id": 5, "record_reference": f"account.move,{MOVE_ID}"}])
    rpc('l10n_tr.edi.payload.hook.test.wizard', 'action_test', [[w]])
    rd = rpc('l10n_tr.edi.payload.hook.test.wizard', 'read',
             [[w], ['original_payload']])
    return json.loads(rd[0]['original_payload'])

results = {}
for flag, tag in ((True, 'merge_on'), (False, 'merge_off')):
    rpc('account.move', 'write', [[MOVE_ID], {'l10n_tr_edi_merge_lines': flag}])
    payload = get_payload()
    with open(f'C:/Users/turko/Documents/GitHub/v20/payload_{TAG}_{tag}.json', 'w', encoding='utf-8') as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(tag, 'lines:', len(payload.get('lines', [])))

# restore merge ON
rpc('account.move', 'write', [[MOVE_ID], {'l10n_tr_edi_merge_lines': True}])

# 3. Call gateway for each payload
for tag in ('merge_on', 'merge_off'):
    with open(f'C:/Users/turko/Documents/GitHub/v20/payload_{TAG}_{tag}.json', encoding='utf-8') as f:
        payload = json.load(f)
    headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/xml, text/xml, */*',
        'User-Agent': 'PC Telemetry Client/1.0',
        'X-API-Key': token,
    }
    if dbuuid:
        headers['X-Database-UUID'] = dbuuid
    req = urllib.request.Request(
        GW + ENDPOINT, data=json.dumps(payload).encode(), headers=headers)
    try:
        with opener.open(req, timeout=120) as r:
            xml = r.read()
        out = f'C:/Users/turko/Documents/GitHub/v20/invoice{MOVE_ID}_{tag}.xml'
        with open(out, 'wb') as f:
            f.write(xml)
        print(tag, 'XML saved ->', out, f'({len(xml)} bytes)')
    except urllib.error.HTTPError as e:
        print(tag, 'HTTP', e.code, e.read()[:500])
    except Exception as e:
        print(tag, 'FAILED:', e)
