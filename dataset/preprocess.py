"""Rebuild and assess the Random Forest without writing private training rows."""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ml-service"))
from forest import Forest

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    forest = Forest(args.csv)
    print(json.dumps(forest.evaluate(1970, 2017), indent=2))
