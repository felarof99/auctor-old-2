from auctor.scoring import classify_complexity, classify_work_type, loc_bucket, work_score, MAX_SCORE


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


def test_classify_complexity_feat():
    assert classify_complexity("feat: add login") == "high"
    assert classify_complexity("feat(auth): add login") == "high"


def test_classify_complexity_fix():
    assert classify_complexity("fix: typo in readme") == "medium"
    assert classify_complexity("fix(ui): button color") == "medium"


def test_classify_complexity_docs():
    assert classify_complexity("docs: update readme") == "low"
    assert classify_complexity("chore: bump deps") == "low"
    assert classify_complexity("test: add unit tests") == "low"


def test_classify_complexity_refactor():
    assert classify_complexity("refactor: extract helper") == "high"
    assert classify_complexity("perf: optimize query") == "high"


def test_classify_complexity_unknown_defaults_medium():
    assert classify_complexity("random commit message") == "medium"
    assert classify_complexity("WIP stuff") == "medium"


def test_classify_work_type_feature():
    assert classify_work_type("feat: add login") == "feature"
    assert classify_work_type("refactor: extract module") == "feature"
    assert classify_work_type("perf: optimize query") == "feature"


def test_classify_work_type_bug():
    assert classify_work_type("fix: null pointer") == "bug"
    assert classify_work_type("hotfix: crash on startup") == "bug"
    assert classify_work_type("revert: bad deploy") == "bug"


def test_classify_work_type_ktlo():
    assert classify_work_type("docs: update readme") == "ktlo"
    assert classify_work_type("chore: bump deps") == "ktlo"
    assert classify_work_type("test: add coverage") == "ktlo"
    assert classify_work_type("ci: fix pipeline") == "ktlo"
    assert classify_work_type("build: update config") == "ktlo"


def test_classify_work_type_unknown_defaults_feature():
    assert classify_work_type("add new dashboard") == "feature"
