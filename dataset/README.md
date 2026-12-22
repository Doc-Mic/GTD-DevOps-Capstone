# Data contract

The default sample contains eight fictional records, two regions, and gaps in 2001 and 2003. It is for functional tests, not historical estimates. The Python unit tests use their own four-row fixture.

| Field | Meaning |
| --- | --- |
| eventid | Record identifier |
| iyear | Four-digit observation year |
| region_txt, country_txt | Geographic labels |
| nkill, nwound | Numeric reported deaths and injuries. A blank is unknown, a zero is observed. |

Obtain the July 2018 GTD release from [START](https://www.start.umd.edu/gtd-download) under its terms. Keep the licensed source outside this repository. Set GTD_DATA_FILE to its absolute path and DATASET_LABEL to the release name in the local .env file. Use forward slashes on Windows. Do not upload raw rows, including excerpts.

The streaming preprocessing code in ml-service/dataset.py reads Windows-1252 CSV, strips geographic labels and groups by year and region. It retains zeroes and counts missing fields separately. Paired totals include a record only if both casualty values are numeric. The API returns aggregates. Records from absent calendar years are never interpolated.
