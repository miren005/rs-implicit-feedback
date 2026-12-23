import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

T0 = pd.Timestamp("2015-01-01", tz="UTC").timestamp()
DAY = 86400.0


@pytest.fixture
def frame():
    """Factory for a small interactions frame in the loader's layout."""
    def make(rows):
        df = pd.DataFrame(rows)
        defaults = {"is_read": False, "rating": 0, "reviewed": False, "date_updated": np.nan, "started_at": np.nan,
                    "read_at": np.nan, "unparseable": False}
        for k, v in {**defaults, "date_added": T0}.items():
            df[k] = df[k].fillna(v).infer_objects() if k in df else v
        df["date_updated"] = df["date_updated"].fillna(df["date_added"])
        df["year_added"] = pd.to_datetime(df["date_added"], unit="s", utc=True).dt.year.astype("int16")
        df["rating"] = df["rating"].astype("int8")
        df["user_id"] = df["user_id"].astype(str).astype("category")
        df["book_id"] = df["book_id"].astype(str).astype("category")
        return df
    return make
