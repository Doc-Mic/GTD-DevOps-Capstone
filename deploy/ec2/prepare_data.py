"""Stream only the columns used by the two approved studies to a private gzip."""
import csv
import gzip
import sys
from pathlib import Path

FIELDS = """iyear imonth iday extended country region latitude longitude specificity
vicinity multiple success suicide attacktype1 targtype1 targsubtype1 natlty1
weaptype1 weapsubtype1 gname region_txt country_txt nkill nwound""".split()


def prepare(source: Path, dest: Path):
    if dest.resolve().is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError("Keep the private extract outside the repository.")
    with source.open(encoding="cp1252", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        fields = [header.index(x) for x in FIELDS]
        with gzip.open(dest, "xt", encoding="cp1252", newline="") as g:
            writer = csv.writer(g)
            writer.writerow(FIELDS)
            count = 0
            for row in reader:
                writer.writerow([row[idx] for idx in fields])
                count += 1
    if count != 181691:
        raise ValueError("The expected July 2018 release has 181,691 rows.")
    print(f"Prepared {count:,} rows with {len(fields)} required fields.")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
