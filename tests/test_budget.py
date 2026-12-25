
import pytest

from tracegate.budget import Budget, BudgetExceededError


def test_initial_budget():
    budget = Budget(10)

    assert budget.max_calls == 10
    assert budget.used_calls == 0
    assert budget.remaining == 10
    assert budget.exhausted is False
    assert budget.usage == {}


def test_consume_budget():
    budget = Budget(10)

    budget.consume("coder")

    assert budget.used_calls == 1
    assert budget.remaining == 9
    assert budget.usage == {"coder": 1}


def test_shared_budget():
    budget = Budget(10)

    budget.consume("coder")
    budget.consume("coder")
    budget.consume("reviewer")

    assert budget.used_calls == 3
    assert budget.remaining == 7

    assert budget.usage == {
        "coder": 2,
        "reviewer": 1,
    }


def test_budget_exhaustion():
    budget = Budget(2)

    budget.consume("coder")
    budget.consume("reviewer")

    assert budget.exhausted is True
    assert budget.remaining == 0


def test_budget_prevents_extra_calls():
    budget = Budget(1)

    budget.consume("coder")

    with pytest.raises(BudgetExceededError):
        budget.consume("reviewer")

    assert budget.used_calls == 1
    assert budget.remaining == 0
    assert budget.usage == {"coder": 1}


def test_budget_snapshot():
    budget = Budget(5)

    budget.consume("coder")
    budget.consume("reviewer")

    assert budget.snapshot() == {
        "max_calls": 5,
        "used_calls": 2,
        "remaining": 3,
        "exhausted": False,
        "usage": {
            "coder": 1,
            "reviewer": 1,
        },
    }


def test_snapshot_does_not_modify_budget():
    budget = Budget(5)

    budget.consume("coder")

    snapshot = budget.snapshot()
    snapshot["usage"]["coder"] = 100
    snapshot["used_calls"] = 100

    assert budget.usage == {"coder": 1}
    assert budget.used_calls == 1


@pytest.mark.parametrize(
    "max_calls",
    [0, -1, 1.5, "10", None, True],
)
def test_invalid_budget(max_calls):
    with pytest.raises(ValueError):
        Budget(max_calls)
