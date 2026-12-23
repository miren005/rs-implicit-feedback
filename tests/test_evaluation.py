import numpy as np
import pytest

from rsif.evaluation import Evaluator

# 2 users, 4 books. User 0 trained on book 0; held out book 1 (rated 5) and book 3 (rated 2).
# User 1 trained on book 2; held out book 0 rated 3 only (no relevant book).
SCORES = np.array([[10.0, 1.0, 5.0, 3.0],
                   [9.0, 8.0, 7.0, 6.0]])
ARGS = dict(n_items=4, train_users=np.array([0, 1]), train_items=np.array([0, 2]),
            test_users=np.array([0, 0, 1]), test_items=np.array([1, 3, 0]), test_ratings=np.array([5, 2, 3]))


def make(without):
    return Evaluator(["ndcg@3", "recall@3", "hr@1", "coverage@2"], min_rating=4, ranking="full",
                     mask_train_items=True, users_without_hits=without)


def test_hand_computed_metrics():
    m, per_user = make("exclude").evaluate(lambda u: SCORES[u], **ARGS)
    # user 0, book 0 masked: ranking 2, 3, 1 -> relevant book 1 at rank 3: ndcg = (1/log2(4)) / 1 = 0.5
    assert m["ndcg@3"] == pytest.approx(0.5)
    assert m["recall@3"] == pytest.approx(1.0)
    assert m["hr@1"] == pytest.approx(0.0)
    # top-2: user 0 -> {2, 3}; user 1 (book 2 masked) -> {0, 1}: all 4 books covered
    assert m["coverage@2"] == pytest.approx(1.0)
    assert m["users evaluated"] == 2 and m["users with a relevant held-out book"] == 1


def test_users_without_hits_zero_halves_the_mean():
    m, _ = make("zero").evaluate(lambda u: SCORES[u], **ARGS)
    assert m["ndcg@3"] == pytest.approx(0.25)


def test_sampled_ranking_not_implemented():
    with pytest.raises(NotImplementedError):
        Evaluator(["ndcg@10"], 4, {"sampled": 100}, True, "exclude")
