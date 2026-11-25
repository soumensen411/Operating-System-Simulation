import pytest

from algorithms.security.access_matrix import (
    acl,
    capabilities,
    parse_requests,
    parse_rights,
    run_requests,
)
from algorithms.security.authentication import (
    crack_seconds,
    entropy_bits,
    format_duration,
    hash_password,
    strength,
    verify_password,
)
from algorithms.security.permissions import (
    apply_umask,
    check_access,
    parse_mode,
    to_octal,
    to_symbolic,
)

D, O = ["D1", "D2"], ["F1", "F2"]
M = {("D1", "F1"): parse_rights("rwo"), ("D2", "F1"): parse_rights("r"),
     ("D2", "F2"): parse_rights("rw")}


def test_check_grant_and_revoke():
    res = run_requests(D, O, M, parse_requests(
        "D2 write F1; D1 grant w F1 D2; D2 write F1; D1 revoke w F1 D2; D2 write F1"))
    assert [s.granted for s in res.steps] == [False, True, True, True, False]
    assert res.metrics["matrix_changes"] == 2


def test_only_owner_may_grant():
    res = run_requests(D, O, M, parse_requests("D2 grant r F2 D1"))
    assert not res.steps[0].granted and "owner" in res.steps[0].reason


def test_unknown_names_are_denied_not_raised():
    res = run_requests(D, O, M, parse_requests("D9 read F1; D1 read F9"))
    assert [s.granted for s in res.steps] == [False, False]


def test_acl_and_capability_views():
    assert acl(D, O, M, "F1") == [("D1", "rwo"), ("D2", "r")]
    assert capabilities(D, O, M, "D2") == [("F1", "r"), ("F2", "rw")]


def test_bad_input():
    for bad in ("", "D1 fly F1", "D1 grant z F1 D2", "D1 read"):
        with pytest.raises(ValueError):
            parse_requests(bad)
    with pytest.raises(ValueError):
        parse_rights("rq")


def test_mode_conversions():
    assert parse_mode("754") == parse_mode("rwxr-xr--") == 0o754
    assert to_symbolic(0o640) == "rw-r-----" and to_octal(0o7) == "007"
    assert apply_umask(0o666, 0o022) == 0o644
    with pytest.raises(ValueError):
        parse_mode("999")


def test_check_access_picks_first_matching_class():
    # owner is denied even though 'other' would allow it
    ok, cls, _ = check_access(0o407, owner=1, group=2, uid=1, gids=[2], right="w")
    assert (ok, cls) == (False, "owner")
    assert check_access(0o070, 1, 2, 5, [2], "r")[:2] == (True, "group")
    assert check_access(0o000, 1, 2, 0, [0], "r")[0] is True
    assert check_access(0o644, 1, 2, 0, [0], "x")[0] is False


def test_password_math():
    assert entropy_bits("") == 0 and strength(entropy_bits("password")) == "Very weak"
    assert entropy_bits("Zx9!qLm2#Vb8") > entropy_bits("abcdefgh")
    assert format_duration(crack_seconds(20, 1e10)) == "under a second"
    assert "year" in format_duration(crack_seconds(80, 1e6))


def test_salted_hash_round_trip():
    s1, h1 = hash_password("secret", iterations=1000)
    s2, h2 = hash_password("secret", iterations=1000)
    assert h1 != h2
    assert verify_password("secret", s1, h1, 1000)
    assert not verify_password("Secret", s1, h1, 1000)
