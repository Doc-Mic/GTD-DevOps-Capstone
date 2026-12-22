"""Read-only aggregate checks for the locally mounted July 2018 GTD file."""
import json
import os
from urllib.request import urlopen

base = os.getenv('BASE_URL', 'http://127.0.0.1:8080')


def get(route):
    with urlopen(base + '/api/' + route, timeout=15) as response:
        return json.load(response)


meta = get('metadata')
assert meta['records'] == 181691 and meta['missingYears'] == [1993]
dashboard = get('dashboard')
assert dashboard['totals'] == {
    'incidents': 181691, 'fatalities': 411868, 'injuries': 523869,
    'unknownFatalities': 10313, 'unknownInjuries': 16311,
}
comp = dashboard['comparison']
assert (comp['pairedIncidents'], comp['pairedDeaths'], comp['excludedDeaths'], comp['excludedPercent']) == (164817, 351274, 60594, 14.71)
assert get('dashboard?startYear=1993&endYear=1993')['trend'] == [{'year': 1993, 'incidents': None}]
assert get('dashboard?startYear=2014&endYear=2014')['comparison']['excludedDeaths'] == 16668
assert get('dashboard?startYear=2010&endYear=2017&region=South%20Asia')['totals']['incidents'] == 29186
print('PASS: July 2018 release, all totals, 1993 gap, 2014 comparison and South Asia filter.')
print(json.dumps(comp, indent=2))
