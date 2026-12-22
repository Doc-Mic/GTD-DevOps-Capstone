"""Load a GTD extract into historical aggregates without retaining source rows."""

import csv
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path

_REQUIRED_COLUMNS = {'iyear', 'region_txt', 'country_txt', 'nkill', 'nwound'}


def _casualties(value: str) -> Decimal | None:
    """Keep reported zeroes distinct from unavailable counts."""
    try:
        count = Decimal(value.strip())
    except InvalidOperation:
        return None
    if not count.is_finite() or count < 0:
        return None
    return count


def _json_number(count: Decimal) -> int | float:
    return int(count) if count == count.to_integral_value() else float(count)


@dataclass
class _Totals:
    incidents: int = 0
    fatalities: Decimal = Decimal(0)
    injuries: Decimal = Decimal(0)
    unknown_fatalities: int = 0
    unknown_injuries: int = 0

    def add_incident(self, fatalities: Decimal | None, injuries: Decimal | None) -> None:
        self.incidents += 1
        if fatalities is None:
            self.unknown_fatalities += 1
        else:
            self.fatalities += fatalities
        if injuries is None:
            self.unknown_injuries += 1
        else:
            self.injuries += injuries

    def merge(self, other: '_Totals') -> None:
        self.incidents += other.incidents
        self.fatalities += other.fatalities
        self.injuries += other.injuries
        self.unknown_fatalities += other.unknown_fatalities
        self.unknown_injuries += other.unknown_injuries

    def to_json(self) -> dict:
        return {
            'incidents': self.incidents,
            'fatalities': _json_number(self.fatalities),
            'injuries': _json_number(self.injuries),
            'unknownFatalities': self.unknown_fatalities,
            'unknownInjuries': self.unknown_injuries,
        }


@dataclass
class _YearRegion:
    totals: _Totals = field(default_factory=_Totals)
    paired: _Totals = field(default_factory=_Totals)
    countries: Counter[str] = field(default_factory=Counter)


def _rank(counts: Counter[str], limit: int | None = None) -> list[dict]:
    ranked = sorted(counts.items(), key=lambda entry: (-entry[1], entry[0].casefold(), entry[0]))
    return [{'label': label, 'count': count} for label, count in ranked[:limit]]


class Dataset:
    def __init__(self, groups: dict[tuple[int, str], _YearRegion]) -> None:
        self._groups = groups
        self._years = {year for year, _ in groups}
        self.year_min = min(self._years)
        self.year_max = max(self._years)
        self.regions = sorted({region for _, region in groups}, key=str.casefold)
        self._records = sum(group.totals.incidents for group in groups.values())

    @classmethod
    def from_csv(cls, path: Path, encoding: str = 'cp1252') -> 'Dataset':
        groups: dict[tuple[int, str], _YearRegion] = defaultdict(_YearRegion)
        with path.open(encoding=encoding, newline='') as source:
            rows = csv.DictReader(source, strict=True)
            if not _REQUIRED_COLUMNS.issubset(rows.fieldnames or []):
                raise ValueError('Dataset is missing required columns.')
            for row in rows:
                if any(row[column] is None for column in _REQUIRED_COLUMNS):
                    raise ValueError(f'Incomplete dataset row at line {rows.line_num}.')
                year = int(row['iyear'])
                if not 1 <= year <= 9999:
                    raise ValueError(f'Invalid year at line {rows.line_num}.')
                region = row['region_txt'].strip() or 'Unknown region'
                country = row['country_txt'].strip() or 'Unknown country'
                group = groups[(year, region)]
                deaths, injuries = _casualties(row['nkill']), _casualties(row['nwound'])
                group.totals.add_incident(deaths, injuries)
                if deaths is not None and injuries is not None:
                    group.paired.add_incident(deaths, injuries)
                group.countries[country] += 1
        if not groups:
            raise ValueError('Dataset contains no records.')
        return cls(groups)

    def metadata(self) -> dict:
        return {
            'yearMin': self.year_min,
            'yearMax': self.year_max,
            'regions': self.regions,
            'missingYears': sorted(set(range(self.year_min, self.year_max + 1)) - self._years),
            'records': self._records,
        }

    def dashboard(self, start_year: int, end_year: int, region: str | None) -> dict:
        totals = _Totals()
        paired = _Totals()
        years: Counter[int] = Counter()
        regions: Counter[str] = Counter()
        countries: Counter[str] = Counter()
        for (year, group_region), group in self._groups.items():
            if not start_year <= year <= end_year or (region is not None and group_region != region):
                continue
            totals.merge(group.totals)
            paired.merge(group.paired)
            years[year] += group.totals.incidents
            regions[group_region] += group.totals.incidents
            countries.update(group.countries)
        return {
            'filters': {'startYear': start_year, 'endYear': end_year, 'region': region},
            'totals': totals.to_json(),
            'paired': paired.to_json(),
            'trend': [
                {'year': year, 'incidents': years[year] if year in self._years else None}
                for year in range(start_year, end_year + 1)
            ],
            'byRegion': _rank(regions),
            'byCountry': _rank(countries, limit=8),
        }
