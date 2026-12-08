from checker.classify import (
    CONDITIONAL,
    FLAG_LICENCE_AND_RESERVATION,
    NO_OBSTACLE,
    OBSTACLE,
    classify,
)
from checker.licences import check_declared_licence
from checker.manifest import DataSource
from checker.robots import RobotsFinding
from checker.tdmrep import TdmrepFinding

CLEAN_ROBOTS = RobotsFinding(status="checked")
NO_TDMREP = TdmrepFinding(status="no_signal")


def assess(licence, rightsholder="Someone", robots=CLEAN_ROBOTS, tdmrep=NO_TDMREP):
    source = DataSource("Test", "https://example.org", licence, rightsholder)
    return classify(source, check_declared_licence(licence), robots, tdmrep)


def test_public_domain_without_signals_is_no_obstacle():
    result = assess("Public domain", rightsholder="")
    assert result.level == NO_OBSTACLE


def test_attribution_licence_is_conditional():
    assert assess("CC-BY-4.0").level == CONDITIONAL


def test_non_commercial_licence_is_conditional():
    result = assess("CC-BY-NC-4.0")
    assert result.level == CONDITIONAL
    assert any("commercial" in reason for reason in result.reasons)


def test_missing_licence_is_incomplete_documentation():
    assert assess("").level == OBSTACLE


def test_unrecognised_licence_is_incomplete_documentation():
    assert assess("My own terms").level == OBSTACLE


def test_all_rights_reserved_is_obstacle():
    assert assess("All rights reserved").level == OBSTACLE


def test_reservation_without_permissive_licence_is_obstacle():
    robots = RobotsFinding(status="checked", disallowed=["GPTBot"])
    result = assess("All rights reserved", robots=robots)
    assert result.level == OBSTACLE
    assert FLAG_LICENCE_AND_RESERVATION not in result.flags


def test_licence_with_robots_reservation_is_flagged_not_blocked():
    robots = RobotsFinding(status="checked", disallowed=["GPTBot", "CCBot"])
    result = assess("CC-BY-4.0", robots=robots)
    assert result.level == CONDITIONAL
    assert FLAG_LICENCE_AND_RESERVATION in result.flags


def test_licence_with_tdmrep_reservation_is_flagged():
    tdmrep = TdmrepFinding(status="reserved", channel="tdmrep.json")
    result = assess("CC0", rightsholder="", tdmrep=tdmrep)
    assert result.level == CONDITIONAL
    assert FLAG_LICENCE_AND_RESERVATION in result.flags


def test_unchecked_source_is_never_no_obstacle():
    robots = RobotsFinding(status="error", detail="Timeout")
    result = assess("Public domain", rightsholder="", robots=robots)
    assert result.level == CONDITIONAL


def test_missing_rightsholder_is_reported():
    result = assess("CC-BY-4.0", rightsholder="")
    assert any("rightsholder" in reason for reason in result.reasons)