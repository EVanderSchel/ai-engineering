import paths


def test_directories_live_inside_the_project():
    assert paths.DATA_DIR.parent == paths.ROOT
    assert paths.RESULTS_DIR.parent == paths.ROOT
