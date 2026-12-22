"""Reproduce public aggregate results and validate the 2012–2017 sample, offline."""
from pathlib import Path
import csv
import json
from decimal import Decimal

base = Path(__file__).resolve().parent
annual = json.loads((base / 'annual.json').read_text())
scores = json.loads((base / 'holdout.json').read_text())
observed = {year: row for year, row in annual.items() if row is not None}
assert len(observed) == 47 and annual['1993'] is None
assert sum(r['incidents'] for r in observed.values()) == 181691
assert sum(r['deaths'] for r in observed.values()) == 411868
assert sum(r['pairedDeaths'] for r in observed.values()) == 351274
assert max(observed, key=lambda y: observed[y]['deaths']) == '2014'
assert max(observed, key=lambda y: observed[y]['pairedDeaths']) == '2016'
with (base / 'historical_sample.csv').open(newline='', encoding='utf8') as f:
    sample = list(csv.DictReader(f))
assert [int(row['year']) for row in sample] == list(range(2012, 2018))
for row in sample:
    source = observed[row.pop('year')]
    assert set(row) == set(source)
    assert all(Decimal(v) == Decimal(str(source[k])) for k, v in row.items())
for name in ('all', 'paired', 'incomplete'):
    r = scores[name]
    assert r['accuracy'] == r['correct'] / r['count']
for key in ('count', 'correct'):
    assert scores['all'][key] == scores['paired'][key] + scores['incomplete'][key]
assert (scores['all']['count'], scores['all']['correct']) == (11704, 11167)
print('PASS: six historical sample years, 47 observed years, 1993 gap, 60,594 excluded deaths,')
print('2014 to 2016 peak shift and 11,167 / 11,704 correct holdout labels (95.41%).')
