import numpy as np

import giving_hall as H
import rooms as R


def test_the_total_is_kept():
    assert H.run(R.pick(R.settings(), np.arange(6)), settle=20, span=30)["worst"] < 1e-9
