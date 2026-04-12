from auctor.scoring import classify_complexity, classify_work_type, loc_bucket, work_score, MAX_SCORE


def test_loc_bucket_small():
    """Tests that LOC up to 10 is classified as small with score 1."""
    assert loc_bucket(5) == ("small", 1)
    assert loc_bucket(10) == ("small", 1)


def test_loc_bucket_medium():
    """Tests that LOC 11-50 is classified as medium with score 3."""
    assert loc_bucket(11) == ("medium", 3)
    assert loc_bucket(50) == ("medium", 3)


def test_loc_bucket_large():
    """Tests that LOC 51-200 is classified as large with score 5."""
    assert loc_bucket(51) == ("large", 5)
    assert loc_bucket(200) == ("large", 5)


def test_loc_bucket_xlarge():
    """Tests that LOC above 200 is classified as xlarge with score 9."""
    assert loc_bucket(201) == ("xlarge", 9)
    assert loc_bucket(1000) == ("xlarge", 9)


def test_work_score_default_complexity():
    """Tests that work_score defaults to medium complexity when none is specified."""
    # small loc (1) × medium complexity (5) = 5/81
    assert work_score(5) == 5 / MAX_SCORE


def test_work_score_with_complexity():
    """Tests that work_score correctly multiplies LOC bucket by explicit complexity level."""
    # large loc (5) × high complexity (7) = 35/81
    assert work_score(100, "high") == 35 / MAX_SCORE


def test_work_score_max():
    """Tests that xlarge LOC with critical complexity produces the maximum score of 1.0."""
    # xlarge (9) × critical (9) = 81/81 = 1.0
    assert work_score(500, "critical") == 1.0


def test_work_score_min():
    """Tests that small LOC with low complexity produces the minimum score of 1/81."""
    # small (1) × low (1) = 1/81
    assert work_score(1, "low") == 1 / MAX_SCORE


def test_classify_complexity_feat():
    """Tests that feat and feat(scope) prefixes classify as high complexity."""
    assert classify_complexity("feat: add login") == "high"
    assert classify_complexity("feat(auth): add login") == "high"


def test_classify_complexity_fix():
    """Tests that fix prefixes classify as medium complexity."""
    assert classify_complexity("fix: typo in readme") == "medium"
    assert classify_complexity("fix(ui): button color") == "medium"


def test_classify_complexity_docs():
    """Tests that docs, chore, and test prefixes classify as low complexity."""
    assert classify_complexity("docs: update readme") == "low"
    assert classify_complexity("chore: bump deps") == "low"
    assert classify_complexity("test: add unit tests") == "low"


def test_classify_complexity_refactor():
    """Tests that refactor and perf prefixes classify as high complexity."""
    assert classify_complexity("refactor: extract helper") == "high"
    assert classify_complexity("perf: optimize query") == "high"


def test_classify_complexity_unknown_defaults_medium():
    """Tests that non-conventional commit messages default to medium complexity."""
    assert classify_complexity("random commit message") == "medium"
    assert classify_complexity("WIP stuff") == "medium"


def test_classify_work_type_feature():
    """Tests that feat, refactor, and perf prefixes classify as feature work type."""
    assert classify_work_type("feat: add login") == "feature"
    assert classify_work_type("refactor: extract module") == "feature"
    assert classify_work_type("perf: optimize query") == "feature"


def test_classify_work_type_bug():
    """Tests that fix, hotfix, and revert prefixes classify as bug work type."""
    assert classify_work_type("fix: null pointer") == "bug"
    assert classify_work_type("hotfix: crash on startup") == "bug"
    assert classify_work_type("revert: bad deploy") == "bug"


def test_classify_work_type_ktlo():
    """Tests that docs, chore, test, ci, and build prefixes classify as ktlo work type."""
    assert classify_work_type("docs: update readme") == "ktlo"
    assert classify_work_type("chore: bump deps") == "ktlo"
    assert classify_work_type("test: add coverage") == "ktlo"
    assert classify_work_type("ci: fix pipeline") == "ktlo"
    assert classify_work_type("build: update config") == "ktlo"


def test_classify_work_type_unknown_defaults_feature():
    """Tests that non-conventional commit messages default to feature work type."""
    assert classify_work_type("add new dashboard") == "feature"
