from rust_demo import sum_squares


def test_sum_squares():
    assert sum_squares(0) == 0
    assert sum_squares(1) == 1
    assert sum_squares(10) == 385
    assert sum_squares(100) == sum(i * i for i in range(1, 101))
