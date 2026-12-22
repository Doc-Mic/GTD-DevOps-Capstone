"""Exercise the application from outside the three containers, using only the synthetic sample."""
import json
import os
from http.cookiejar import CookieJar
from urllib.error import HTTPError
from urllib.request import Request, build_opener, HTTPCookieProcessor
from uuid import uuid4

BASE = os.environ.get('BASE_URL', 'http://127.0.0.1:8080')
browser = build_opener(HTTPCookieProcessor(CookieJar()))


def api(path, body=None, status=200, origin=BASE):
    req = Request(BASE + '/api/' + path,
                  data=json.dumps(body).encode() if body is not None else None,
                  headers={'Content-Type': 'application/json', 'Origin': origin})
    try:
        response = browser.open(req, timeout=15)
    except HTTPError as err:
        response = err
    with response:
        raw = response.read()
        assert response.status == status, (path, response.status, raw[:350])
        return json.loads(raw)


assert b'<app-root' in browser.open(BASE, timeout=10).read()
assert api('health')['service'] == 'php'
assert api('metadata')['records'] == 8
assert api('metadata')['missingYears'] == [2001, 2003]
assert api('dashboard')['comparison']['excludedDeaths'] == 3
api('metadata', status=403, origin='https://example.invalid')
api('dashboard?startYear=2004&endYear=2000', status=400)
api('results', status=401)
filters = {'startYear': 2000, 'endYear': 2005, 'region': ''}
model = api('evaluate', filters)
assert model['synthetic'] and (model['trees'], model['classes'], model['features']) == (200, 2, 19)
assert model['all'] == {'count': 2, 'correct': 2, 'accuracy': 1.0}
assert model['incomplete']['accuracy'] is None
assert api('evaluate', {'startYear': 2001, 'endYear': 2001})['macroF1'] is None
api('evaluate', {**filters, 'region': 'not in the catalog'}, 400)
api('evaluate', {**filters, 'startYear': 2022}, 400)
account = {'email': uuid4().hex + '@example.test', 'password': uuid4().hex}
api('register', account, 201)
api('logout', {})
api('login', {**account, 'password': uuid4().hex}, 401)
assert api('login', account)['email'] == account['email']
entry = api('results', {'startYear': 2000, 'endYear': 2002, 'region': 'Alpha Region', 'reportedDeaths': 999}, 201)
result = entry['result']
assert result['model'] == api('evaluate', result['filters'])
assert (result['incidents'], result['pairedIncidents']) == (3, 2)
assert (result['reportedDeaths'], result['pairedDeaths'], result['excludedPercent']) == (4, 1, 75)
assert api('results')['items'][0]['id'] == entry['id']
detail = 'results/' + str(entry['id'])
assert api(detail) == entry
api('results', {'startYear': 2001, 'endYear': 2001}, 422)
api('logout', {})
api(detail, status=401)
api('register', {**account, 'email': uuid4().hex + '@example.test'}, 201)
assert api('results')['items'] == []
api(detail, status=404)
api('logout', {})
print('PASS: UI host, PHP routing, origin checks, accounts, filtering, comparisons and private saved results.')
