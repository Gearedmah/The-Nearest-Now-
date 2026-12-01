import ridge as R


def test_grid_contains_coarse_points():
    assert 3.0 in R.KAPPAS and 6.0 in R.KAPPAS and 5.0 in R.KAPPAS
    assert 0.0 in R.LAMBDAS and 0.5 in R.LAMBDAS and len(R.KAPPAS) * len(R.LAMBDAS) == 851


def test_components_eight_neighbour():
    assert R.components([(0, 0), (1, 1), (5, 5)]) == [[(0, 0), (1, 1)], [(5, 5)]]
    assert R.components([]) == []


def test_spearman():
    assert R.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1.0
    assert R.spearman([1, 2, 3, 4], [4, 3, 2, 1]) == -1.0
    assert abs(R.spearman([1, 2, 3], [1, 1, 2]) - 0.8660254) < 1e-6
