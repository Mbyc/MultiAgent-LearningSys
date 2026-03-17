from app.services.bkt_service import _bayes_update


def test_bayes_update_increases_on_correct_answer() -> None:
    updated = _bayes_update(0.1, 0.3, 0.2, 0.1, correct=True)
    assert updated > 0.1


def test_bayes_update_decreases_on_incorrect_answer() -> None:
    updated = _bayes_update(0.8, 0.3, 0.2, 0.1, correct=False)
    assert updated < 0.8
