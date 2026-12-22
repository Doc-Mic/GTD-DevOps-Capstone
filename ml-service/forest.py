"""Retrospective replication of the semester classifier. Return aggregate scores only."""
import os

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

FEATURES = [
    "iyear", "imonth", "iday", "extended", "country", "region", "latitude", "longitude",
    "specificity", "vicinity", "multiple", "success", "suicide", "attacktype1",
    "targtype1", "targsubtype1", "natlty1", "weaptype1", "weapsubtype1",
]
NUMERIC = ["iyear", "imonth", "iday", "latitude", "longitude"]
CATEGORICAL = [name for name in FEATURES if name not in NUMERIC]


class Forest:
    def __init__(self, path):
        columns = FEATURES + ["gname", "region_txt", "nkill", "nwound"]
        df = pd.read_csv(path, encoding="ISO-8859-1", low_memory=False, usecols=columns)
        self.demo = len(df) == 8 and set(df.gname) == {"Fiction A", "Fiction B"}
        df = df[df.gname.notna() & df.gname.ne("Unknown")]
        sizes = df.gname.value_counts()
        df = df[df.gname.isin(sizes[sizes >= (2 if self.demo else 500)].index)]
        if df.gname.nunique() < 2:
            raise ValueError("Insufficient eligible labels for the semester model.")
        x = df[FEATURES].apply(pd.to_numeric, errors="coerce").replace([-9, -99], np.nan)
        train, self.test, y, self.truth = train_test_split(
            x, df.gname.astype(str), test_size=0.2, random_state=42, stratify=df.gname)
        self.region = df.region_txt.loc[self.test.index]
        outcomes = df.loc[self.test.index, ["nkill", "nwound"]].apply(pd.to_numeric, errors="coerce")
        self.paired = outcomes.ge(0).all(axis=1)
        self.n_train, self.labels = len(train), y.nunique()
        self.majority = y.value_counts().idxmax()
        prep = ColumnTransformer([
            ("numeric", SimpleImputer(strategy="median"), NUMERIC),
            ("categorical", make_pipeline(SimpleImputer(strategy="most_frequent"),
                                          OneHotEncoder(handle_unknown="ignore")), CATEGORICAL)])
        self.model = make_pipeline(prep, RandomForestClassifier(
            n_estimators=200, class_weight="balanced_subsample", random_state=42,
            n_jobs=int(os.getenv("FOREST_JOBS", "2")), min_samples_leaf=1))
        self.model.fit(train, y)

    def evaluate(self, start, end, region=None):
        mask = self.test.iyear.between(start, end)
        if region:
            mask &= self.region.eq(region)
        actual = self.truth[mask].to_numpy()
        predicted = self.model.predict(self.test[mask]) if len(actual) else np.array([], dtype=str)
        paired = self.paired[mask].to_numpy()
        correct = actual == predicted

        def score(selection):
            n = int(selection.sum())
            hits = int(correct[selection].sum())
            return dict(count=n, correct=hits, accuracy=hits / n if n else None)

        result = dict(synthetic=self.demo, train=self.n_train, holdout=len(self.test),
                      classes=self.labels, features=len(FEATURES), trees=200,
                      all=score(np.ones(len(actual), dtype=bool)), paired=score(paired),
                      incomplete=score(~paired), majorityAccuracy=None, macroF1=None,
                      macroPrecision=None, macroRecall=None)
        if len(actual):
            p, r, f, _ = precision_recall_fscore_support(
                actual, predicted, average="macro", zero_division=0)
            result.update(majorityAccuracy=float((actual == self.majority).mean()),
                          macroPrecision=float(p), macroRecall=float(r), macroF1=float(f))
        return result
