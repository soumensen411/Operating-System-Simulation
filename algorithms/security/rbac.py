"""Role-Based Access Control (RBAC) Simulation:
Users -> Assigned Roles -> Permissions on Objects.
"""
from __future__ import annotations

from typing import Dict, List, Set, Tuple
from core.models import SecurityResult


class RBACSimulator:
    """Simulates Role-Based Access Control (RBAC) with User-Role assignment
    and Role-Permission assignment.
    """

    def __init__(self):
        self.users: List[str] = ["Alice", "Bob", "Charlie", "David"]
        self.roles: List[str] = [
            "System Administrator",
            "Security Auditor",
            "Software Developer",
            "Support Staff",
        ]
        self.objects: List[str] = [
            "/etc/shadow",
            "/var/log/syslog",
            "production_db",
            "source_repo",
            "billing_records",
        ]
        # user -> set of roles
        self.user_roles: Dict[str, Set[str]] = {}
        # (role, object) -> set of rights {"R", "W", "X"}
        self.role_permissions: Dict[Tuple[str, str], Set[str]] = {}
        self._init_defaults()

    def _init_defaults(self):
        # User -> Roles
        self.user_roles["Alice"] = {"System Administrator"}
        self.user_roles["Bob"] = {"Security Auditor"}
        self.user_roles["Charlie"] = {"Software Developer"}
        self.user_roles["David"] = {"Support Staff"}

        # SysAdmin permissions
        for obj in self.objects:
            self.role_permissions[("System Administrator", obj)] = {"R", "W", "X"}

        # Security Auditor permissions
        self.role_permissions[("Security Auditor", "/var/log/syslog")] = {"R"}
        self.role_permissions[("Security Auditor", "billing_records")] = {"R"}
        self.role_permissions[("Security Auditor", "source_repo")] = {"R"}

        # Software Developer permissions
        self.role_permissions[("Software Developer", "source_repo")] = {"R", "W", "X"}
        self.role_permissions[("Software Developer", "/var/log/syslog")] = {"R"}

        # Support Staff permissions
        self.role_permissions[("Support Staff", "billing_records")] = {"R"}

    def assign_role(self, user: str, role: str) -> None:
        if user not in self.users:
            self.users.append(user)
        if role not in self.roles:
            raise ValueError(f"Role '{role}' does not exist.")
        self.user_roles.setdefault(user, set()).add(role)

    def revoke_role(self, user: str, role: str) -> None:
        if user in self.user_roles:
            self.user_roles[user].discard(role)

    def get_user_roles(self, user: str) -> Set[str]:
        return self.user_roles.get(user, set())

    def get_role_permissions(self, role: str, obj: str) -> Set[str]:
        return self.role_permissions.get((role, obj), set())

    def set_role_permission(self, role: str, obj: str, rights: Set[str]) -> None:
        if role not in self.roles:
            raise ValueError(f"Role '{role}' does not exist.")
        if obj not in self.objects:
            raise ValueError(f"Object '{obj}' does not exist.")
        cleaned = {r.upper() for r in rights if r.upper() in {"R", "W", "X"}}
        if cleaned:
            self.role_permissions[(role, obj)] = cleaned
        else:
            self.role_permissions.pop((role, obj), None)

    def check_access(self, user: str, obj: str, operation: str) -> SecurityResult:
        """Evaluate if user has permission through any assigned role."""
        op_code = operation[0].upper()
        steps: List[str] = [
            f"Subject: User '{user}'",
            f"Target Resource: '{obj}'",
            f"Requested Operation: '{operation}' ({op_code})",
        ]

        roles = self.get_user_roles(user)
        if not roles:
            steps.append(f"User '{user}' has no assigned roles.")
            steps.append("DECISION: ACCESS DENIED. (No active roles).")
            return SecurityResult(user, obj, operation, False, "RBAC", steps)

        steps.append(f"User '{user}' holds active roles: {sorted(list(roles))}")
        granted = False
        authorizing_role = None

        for role in sorted(list(roles)):
            perms = self.get_role_permissions(role, obj)
            steps.append(f"Checking Role '{role}' on '{obj}': {sorted(list(perms)) if perms else 'None'}")
            if op_code in perms:
                granted = True
                authorizing_role = role
                steps.append(f"MATCH: Role '{role}' authorizes '{op_code}' on '{obj}'.")
                break

        if granted:
            steps.append(f"DECISION: ACCESS GRANTED via Role '{authorizing_role}'.")
        else:
            steps.append(f"DECISION: ACCESS DENIED. None of the user's roles permit '{op_code}' on '{obj}'.")

        return SecurityResult(user, obj, operation, granted, "RBAC", steps)
