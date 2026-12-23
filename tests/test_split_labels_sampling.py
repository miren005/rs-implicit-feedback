import numpy as np
import pytest

from conftest import DAY, T0
from rsif.labels import AllPositive
from rsif.sampling import UniformSampler
from rsif.split import GlobalTimeSplit


def test_global_time_split_and_unseen(frame):
    rows = [{"user_id": "a", "book_id": str(i % 4), "date_added": T0 + i * DAY} for i in range(10)]
    rows += [{"user_id": "z", "book_id": "0", "date_added": T0 + 9.5 * DAY},       # unseen user in test
             {"user_id": "a", "book_id": "new", "date_added": T0 + 9.6 * DAY}]     # unseen book in test
    df = frame(rows)
    sp = GlobalTimeSplit("date_added", "2015-01-09", "2015-01-07", "drop", "drop").split(df)
    assert len(sp.fit) == 6 and len(sp.validation) == 2
    assert sp.test["book_id"].astype(str).tolist() == ["0", "1"]
    assert sp.dropped["test: records of users unseen before it"] == 1
    assert sp.dropped["test: records of books unseen before it"] == 1
    assert sp.n_users == 1 and sp.n_items == 4


def test_split_rejects_validation_after_cutoff(frame):
    df = frame([{"user_id": "a", "book_id": "1"}])
    with pytest.raises(ValueError):
        GlobalTimeSplit("date_added", "2015-01-01", "2016-01-01", "drop", "drop").split(df)


def test_maturity_treatments(frame):
    df = frame([{"user_id": "a", "book_id": "1", "date_added": T0},
                {"user_id": "a", "book_id": "2", "date_added": T0 + 25 * DAY}])
    cutoff = T0 + 30 * DAY
    u, i = np.array([0, 0]), np.array([0, 1])
    lab = AllPositive({}).label(df, u, i, cutoff, maturity_days=10, treatment="downweight", downweight=0.5)
    assert lab.immature.tolist() == [False, True] and lab.weight.tolist() == [1.0, 0.5]
    lab = AllPositive({}).label(df, u, i, cutoff, maturity_days=10, treatment="default")
    assert lab.target.tolist() == [1.0, 1.0] and lab.weight.tolist() == [1.0, 1.0]


def test_uniform_sampler_never_returns_a_positive():
    rng = np.random.default_rng(0)
    users = np.repeat(np.arange(50), 15)
    items = np.concatenate([rng.choice(20, 15, replace=False) for _ in range(50)])
    s = UniformSampler(ratio=3, n_items=20, users=users, items=items)
    neg = s.sample(users, rng)
    assert neg.shape == (len(users), 3)
    assert not s.is_known(np.repeat(users, 3), neg.ravel()).any()
