from python_starter import add


def test_positive_numbers() -> None:
    assert add(2, 3) == 5


def test_opposite_numbers() -> None:
    assert add(-2, 2) == 0
