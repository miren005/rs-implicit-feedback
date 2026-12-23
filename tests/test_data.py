import numpy as np

from conftest import DAY, T0
from rsif.data import ExplicitUsers, FilterPipeline, MinInteractions, ValidRecords, YearWindow


def test_valid_records(frame):
    df = frame([
        {"user_id": "a", "book_id": "1"},                                                      # fine
        {"user_id": "a", "book_id": "2", "rating": 4},                                         # rated, not read
        {"user_id": "a", "book_id": "3", "is_read": True, "started_at": T0 + DAY, "read_at": T0},  # read before start
        {"user_id": "a", "book_id": "4", "date_added": T0, "date_updated": T0 - 1},            # updated before added
        {"user_id": "a", "book_id": "5", "date_added": 0.0, "date_updated": 0.0},              # 1970: out of range
        {"user_id": "a", "book_id": "6", "unparseable": True},
    ])
    keep = ValidRecords({"valid_date_range": ["2006-01-01", "2017-12-31"]}).keep(df)
    assert keep.tolist() == [True, False, False, False, False, False]


def test_year_window(frame):
    df = frame([{"user_id": "a", "book_id": "1"}])
    assert YearWindow({"years": [2015, 2016]}).keep(df).all()
    assert not YearWindow({"years": [2016, 2017]}).keep(df).any()
    assert YearWindow({"years": None}).keep(df).all()


def test_explicit_users_dataset_scope(frame):
    df = frame([{"user_id": "a", "book_id": "1", "rating": 3, "is_read": True},
                {"user_id": "a", "book_id": "2"},
                {"user_id": "b", "book_id": "1", "reviewed": True},
                {"user_id": "c", "book_id": "1"}])
    assert ExplicitUsers({"scope": "dataset"}).keep(df).tolist() == [True, True, True, False]


def test_min_interactions_iterative(frame):
    # user c has 2 records but book 9 only has c; removing book 9 leaves c with 1 -> c goes when iterative
    rows = [{"user_id": u, "book_id": b} for u in "ab" for b in "12"] + [{"user_id": "c", "book_id": "1"},
                                                                          {"user_id": "c", "book_id": "9"}]
    df = frame(rows)
    one_pass = MinInteractions({"min_user": 2, "min_item": 2, "iterative": False}).keep(df)
    core = MinInteractions({"min_user": 2, "min_item": 2, "iterative": True}).keep(df)
    assert one_pass.sum() == 5 and core.sum() == 4


def test_pipeline_logs_each_step(frame):
    df = frame([{"user_id": "a", "book_id": "1"}, {"user_id": "a", "book_id": "2", "rating": 5}])
    out, log = FilterPipeline([{"name": "valid_records", "decision": "DD-01",
                                "valid_date_range": ["2006-01-01", "2017-12-31"]}]).run(df)
    assert len(out) == 1
    assert log["records removed"].tolist() == [0, 1]
    assert np.array_equal(log["step"].to_numpy(), np.array(["input", "valid_records"]))
