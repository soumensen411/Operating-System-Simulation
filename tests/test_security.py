import pytest
from algorithms.security.access_matrix import AccessMatrixSimulator
from algorithms.security.rbac import RBACSimulator


def test_access_matrix_basic():
    sim = AccessMatrixSimulator()
    # Kernel has full access
    res_kernel = sim.check_access("Kernel (D1)", "/etc/shadow", "Write", "Access Matrix")
    assert res_kernel.granted is True

    # Guest has no write on shadow
    res_guest = sim.check_access("Guest (D4)", "/etc/shadow", "Write", "Access Matrix")
    assert res_guest.granted is False


def test_acl_and_capability_views():
    sim = AccessMatrixSimulator()
    # Test ACL decomposition
    acl = sim.get_acl_for_object("/etc/shadow")
    assert any(domain == "Kernel (D1)" and "W" in rights for domain, rights in acl)

    res_acl = sim.check_access("Admin (D2)", "database.db", "Read", "ACL")
    assert res_acl.granted is True

    # Test Capability decomposition
    clist = sim.get_capability_list_for_domain("User_Alice (D3)")
    assert any(obj == "/home/alice/notes.txt" and "W" in rights for obj, rights in clist)

    res_cap = sim.check_access("User_Alice (D3)", "/home/alice/notes.txt", "Write", "Capability List")
    assert res_cap.granted is True


def test_dynamic_permission_mutation():
    sim = AccessMatrixSimulator()
    sim.set_rights("Guest (D4)", "database.db", {"R", "W"})
    res = sim.check_access("Guest (D4)", "database.db", "Write", "Access Matrix")
    assert res.granted is True

    sim.set_rights("Guest (D4)", "database.db", set())
    res2 = sim.check_access("Guest (D4)", "database.db", "Write", "Access Matrix")
    assert res2.granted is False


def test_rbac_simulation():
    rbac = RBACSimulator()
    # Alice is System Administrator
    res_alice = rbac.check_access("Alice", "/etc/shadow", "Write")
    assert res_alice.granted is True

    # Charlie is Software Developer -> should have Write on source_repo, but Denied on /etc/shadow
    res_charlie_repo = rbac.check_access("Charlie", "source_repo", "Write")
    assert res_charlie_repo.granted is True

    res_charlie_shadow = rbac.check_access("Charlie", "/etc/shadow", "Write")
    assert res_charlie_shadow.granted is False


def test_rbac_role_assignment():
    rbac = RBACSimulator()
    rbac.assign_role("Eve", "Security Auditor")
    res = rbac.check_access("Eve", "/var/log/syslog", "Read")
    assert res.granted is True

    res_denied = rbac.check_access("Eve", "/var/log/syslog", "Write")
    assert res_denied.granted is False
