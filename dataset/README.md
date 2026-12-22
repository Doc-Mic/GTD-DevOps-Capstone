# Data contract

## Historical dataset and public sample

The original July 2018 incident file is 162,812,896 bytes (162.8 MB). The public research dataset is [annual.json](annual.json), derived from all 181,691 incidents. [historical_sample.csv](historical_sample.csv) is a six-row subset of the **annual** dataset, covering 2012 through 2017. It includes three years ending at the 2014 incident peak and the three following years. The sample is real aggregate data. It contains no incident rows, identifiers, group assignments or coordinates.

The year column identifies the observed calendar year. The remaining columns use the annual data dictionary below. Run **python dataset/verify_public.py** from the repository root with standard Python 3.11+ to check every sample cell, the 1993 gap, the two fatality peaks, the totals and the published holdout accuracies. No account, downloads or trained model are needed for this check. It checks reported results and cannot retrain the classifier.

Under the [START access terms](https://www.start.umd.edu/gtd-download), obtain an authorized copy for row-level replication. Use the scripts below to regenerate the summaries, then run **python dataset/export_sample.py** to extract the same six annual records. The [fictional fixture](sample.csv) is only for testing the application. It has the event schema needed for training, so do not mount the annual sample as the model input.

## Application fixture

The default sample contains eight fictional records, two regions, and gaps in 2001 and 2003. It is for functional tests, not historical estimates. The Python unit tests use their own four-row fixture.

| Field | Meaning |
| --- | --- |
| eventid | Record identifier |
| iyear | Four-digit observation year |
| region_txt, country_txt | Geographic labels |
| nkill, nwound | Numeric reported deaths and injuries. A blank is unknown, a zero is observed. |

Obtain the July 2018 GTD release from [START](https://www.start.umd.edu/gtd-download) under its terms. Keep the licensed source outside this repository. Set GTD_DATA_FILE to its absolute path and DATASET_LABEL to the release name in the local .env file. Use forward slashes on Windows. Do not upload raw rows, including excerpts.

The streaming preprocessing code in ml-service/dataset.py reads Windows-1252 CSV, strips geographic labels and groups by year and region. It retains zeroes and counts missing fields separately. Paired totals include a record only if both casualty values are numeric. The API returns aggregates. Records from absent calendar years are never interpolated.

## Reproduce the historical analysis

Run these commands from the repository root with Python 3.12. The two Python scripts read a licensed file in place. The first uses the standard library. The second uses the project's pinned numerical packages. Use the original CSV row order.

~~~sh
python -m pip install -r ml-service/requirements.txt
python dataset/aggregate.py /path/to/globalterrorismdb_0718dist.csv
python dataset/preprocess.py /path/to/globalterrorismdb_0718dist.csv
~~~

[annual.json](annual.json) contains the study's 47 annual summary rows and a null for 1993. Each entry gives incident count, deaths, decimal injuries as a string, missing death and injury counts, paired incident count and paired deaths. The code checks event identifiers for duplication. [holdout.json](holdout.json) contains the reference classification metrics. Neither file includes incident-level records. These derived datasets and the fictional CSV allow checks without republishing restricted GTD records.

## Classification fields

| CSV columns | Interpretation |
| --- | --- |
| gname | Archived group label. Exclude missing and Unknown, then keep classes with at least 500 observations. |
| iyear, imonth, iday | Calendar year, month and day |
| latitude, longitude | Recorded coordinates |
| region, country | Numeric area codes, distinct from the displayed text labels |
| specificity, vicinity | Location precision and vicinity indicators |
| extended, multiple, success, suicide | Coded event characteristics |
| attacktype1 | Primary incident type |
| targtype1, targsubtype1, natlty1 | Primary target type, subtype and nationality |
| weaptype1, weapsubtype1 | Primary weapon type and subtype |

The model follows the original 19-feature pipeline. It maps -9 and -99 to missing, which can also mask valid coordinate values. The five calendar and coordinate fields use training medians. Remaining categories use training modes and one-hot encoding. Holdout categories unseen during fitting are ignored. Casualty counts are used only to stratify evaluation. A seeded 80/20 stratified split precedes preprocessing. The forest trains at startup and scores the selected holdout on request. Macro metrics average over labels in the union of observed and predicted classes for the selection. Empty selections return null scores.

The eight fictional cases use two labels and a lower frequency threshold to exercise the same algorithm. Their two test observations only verify the software. Changing these rows invalidates the reference test assertions. The historical file is larger than 100 MB and requires independent access through [START](https://www.start.umd.edu/gtd-download). The [provider FAQ](https://www.start.umd.edu/gtd-faqs) explains the missing year and access conditions.
