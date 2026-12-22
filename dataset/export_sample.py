"""Export six historical rows from the public annual series."""
import csv
import json
from pathlib import Path

base = Path(__file__).resolve().parent
annual = json.loads((base / 'annual.json').read_text())
with (base / 'historical_sample.csv').open('w', newline='', encoding='utf8') as f:
    writer = csv.DictWriter(f, fieldnames=['year', *annual['2012']], lineterminator='\n')
    writer.writeheader()
    for year in range(2012, 2018):
        writer.writerow(dict(year=year, **annual[str(year)]))
