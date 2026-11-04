import pytest

from algorithms.bankers.safety import all_safe_sequences, check_safety, request_resources

ALLOC = [[0, 1, 0], [2, 0, 0], [3, 0, 2], [2, 1, 1], [0, 0, 2]]
MAXI = [[7, 5, 3], [3, 2, 2], [9, 0, 2], [2, 2, 2], [4, 3, 3]]
AVAIL = [3, 3, 2]


def test_need_matrix():
    r = check_safety(ALLOC, MAXI, AVAIL)
    assert r.need == ((7, 4, 3), (1, 2, 2), (6, 0, 0), (0, 1, 1), (4, 3, 1))


def test_textbook_safe_sequence():
    r = check_safety(ALLOC, MAXI, AVAIL)
    assert r.safe and r.sequence == (1, 3, 4, 0, 2)
    assert r.steps[-1].work == (10, 5, 7)      # total resources once all finish


def test_multiple_safe_sequences():
    seqs = all_safe_sequences(ALLOC, MAXI, AVAIL)
    assert len(seqs) > 1
    assert (1, 3, 4, 0, 2) in seqs and (1, 3, 0, 4, 2) in seqs


def test_unsafe_state():
    r = check_safety([[1], [1]], [[3], [3]], [0])   # need 2,2 > work 0
    assert not r.safe and r.sequence == ()


def test_request_chain_textbook():
    r = request_resources(ALLOC, MAXI, AVAIL, 1, [1, 0, 2])      # P1 asks (1,0,2)
    assert r.granted and r.available == [2, 3, 0] and r.allocation[1] == [3, 0, 2]
    assert r.safety.sequence == (1, 3, 4, 0, 2)
    # next, from the new state:
    assert request_resources(r.allocation, MAXI, r.available, 4, [3, 3, 0]).stage == "wait"
    r3 = request_resources(r.allocation, MAXI, r.available, 0, [0, 2, 0])
    assert r3.stage == "unsafe" and not r3.granted


def test_request_unsafe_from_initial_state():
    # P4 asks (3,3,0): available leaves Work=[0,0,2], and nobody's need fits.
    r = request_resources(ALLOC, MAXI, AVAIL, 4, [3, 3, 0])
    assert r.stage == "unsafe" and r.allocation == ALLOC and r.available == AVAIL


def test_request_exceeds_need():
    assert request_resources(ALLOC, MAXI, AVAIL, 1, [2, 0, 0]).stage == "invalid"


def test_invalid_allocation_exceeds_maximum():
    with pytest.raises(ValueError, match="Invalid state"):
        check_safety([[5]], [[3]], [1])


@pytest.mark.parametrize("a,m,v", [
    ([], [], []),
    ([[1, 0]], [[2, 2]], [1]),      # Available length mismatch
    ([[0]], [[1]], [-1]),           # negative Available
])
def test_invalid_input(a, m, v):
    with pytest.raises(ValueError):
        check_safety(a, m, v)