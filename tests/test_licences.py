from checker.licences import check_declared_licence, normalise_declared_licence


def test_normalise_ignores_case_spaces_and_version():
    assert normalise_declared_licence("cc by 4.0") == "CC-BY"
    assert normalise_declared_licence("CC_BY-SA-3.0") == "CC-BY-SA"
    assert normalise_declared_licence("CC-BY-NC-ND-4.0") == "CC-BY-NC-ND"
    assert normalise_declared_licence("CC0-1.0") == "CC0"
    assert normalise_declared_licence("CC0") == "CC0"


def test_missing_licence():
    assert check_declared_licence("").status_licence == "missing"
    assert check_declared_licence("   ").status_licence == "missing"


def test_unrecognised_licence():
    finding = check_declared_licence("Some Custom Licence")
    assert finding.status_licence == "unrecognised"
    assert finding.licence_info is None


def test_cc_by_nc_excludes_commercial_use():
    finding = check_declared_licence("CC-BY-NC-4.0")
    assert finding.status_licence == "recognised"
    assert finding.licence_info.permits_reproduction
    assert not finding.licence_info.commercial_use
    assert finding.licence_info.attribution_required


def test_all_rights_reserved_grants_nothing():
    finding = check_declared_licence("All rights reserved")
    assert finding.status_licence == "recognised"
    assert not finding.licence_info.permits_reproduction


def test_public_domain_has_no_conditions():
    info = check_declared_licence("Public domain").licence_info
    assert info.permits_reproduction
    assert not info.attribution_required