"""Derive the manuscript's annual series from a locally authorized GTD file."""
from collections import Counter, defaultdict
import csv
from decimal import Decimal
import json
from pathlib import Path
import sys


def summarize(path):
    years = defaultdict(Counter)
    seen = set()
    with path.open(encoding='cp1252', newline='') as f:
        reader = csv.reader(f)
        header = next(reader)
        fields = [header.index(k) for k in ('eventid','iyear','nkill','nwound')]
        for row in reader:
            key, year, deaths, injuries = (row[i].strip() for i in fields)
            if key in seen or not key:
                raise ValueError('Missing or duplicate event identifier')
            seen.add(key)
            g = years[int(year)]
            g['incidents'] += 1
            g['deaths'] += int(deaths or 0)
            g['injuries'] += Decimal(injuries or 0)
            g['missingDeaths'] += int(not deaths)
            g['missingInjuries'] += int(not injuries)
            g['pairedIncidents'] += int(bool(deaths and injuries))
            g['pairedDeaths'] += int(deaths or 0) if injuries else 0
    return {str(y): dict(years[y], injuries=str(years[y]['injuries'])) if y in years else None
            for y in range(min(years), max(years)+1)}


if __name__ == '__main__':
    print(json.dumps(summarize(Path(sys.argv[1])), indent=2))
