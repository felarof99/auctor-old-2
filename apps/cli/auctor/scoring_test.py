from auctor.scoring import loc_bucket, work_score, MAX_SCORE


def test_loc_bucket_small():
    assert loc_bucket(5) == ("small", 1)
    assert loc_bucket(10) == ("small", 1)


def test_loc_bucket_medium():
    assert loc_bucket(11) == ("medium", 3)
    assert loc_bucket(50) == ("medium", 3)


def test_loc_bucket_large():
    assert loc_bucket(51) == ("large", 5)
    assert loc_bucket(200) == ("large", 5)


def test_loc_bucket_xlarge():
    assert loc_bucket(201) == ("xlarge", 9)
    assert loc_bucket(1000) == ("xlarge", 9)


def test_work_score_default_complexity():
    # small loc (1) × medium complexity (5) = 5/81
    assert work_score(5) == 5 / MAX_SCORE


def test_work_score_with_complexity():
    # large loc (5) × high complexity (7) = 35/81
    assert work_score(100, "high") == 35 / MAX_SCORE


def test_work_score_max():
    # xlarge (9) × critical (9) = 81/81 = 1.0
    assert work_score(500, "critical") == 1.0


def test_work_score_min():
    # small (1) × low (1) = 1/81
    assert work_score(1, "low") == 1 / MAX_SCORE
