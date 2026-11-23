"""Access Matrix, Access Control List (ACL), and Capability List (C-List)
simulation of OS protection domains and access rights.
"""
from __future__ import annotations

from typing import Dict, List, Optional, Set, Tuple
from core.models import SecurityResult


class AccessMatrixSimulator:
    """Simulates an OS Access Matrix with row-wise capability decomposition,
    column-wise ACL decomposition, and access enforcement.
    """

    VALID_RIGHTS = {"R", "W", "X", "O"}  # Read, Write, Execute, Owner

    def __init__(self):
        self.domains: List[str] = ["Kernel (D1)", "Admin (D2)", "User_Alice (D3)", "Guest (D4)"]
        self.objects: List[str] = [
            "/etc/shadow",
            "/var/log/syslog",
            "database.db",
            "/home/alice/notes.txt",
            "printer_spooler",
        ]
        # (domain, object) -> set of rights
        self.matrix: Dict[Tuple[str, str], Set[str]] = {}
        # domain -> set of target domains it can switch to
        self.domain_switches: Dict[str, Set[str]] = {}
        self._init_defaults()

    def _init_defaults(self):
        # Kernel: full control
        for obj in self.objects:
            self.matrix[("Kernel (D1)", obj)] = {"R", "W", "X", "O"}

        # Admin: read/write logs and database, read notes, execute printer
        self.matrix[("Admin (D2)", "/var/log/syslog")] = {"R", "W"}
        self.matrix[("Admin (D2)", "database.db")] = {"R", "W"}
        self.matrix[("Admin (D2)", "printer_spooler")] = {"X"}
        self.matrix[("Admin (D2)", "/home/alice/notes.txt")] = {"R"}

        # User_Alice: owner of her notes, can read logs, can use printer
        self.matrix[("User_Alice (D3)", "/home/alice/notes.txt")] = {"R", "W", "O"}
        self.matrix[("User_Alice (D3)", "/var/log/syslog")] = {"R"}
        self.matrix[("User_Alice (D3)", "printer_spooler")] = {"X"}

        # Guest: read notes only
        self.matrix[("Guest (D4)", "/home/alice/notes.txt")] = {"R"}

        # Domain switching
        self.domain_switches["User_Alice (D3)"] = {"Admin (D2)"}

    def get_rights(self, domain: str, obj: str) -> Set[str]:
        return self.matrix.get((domain, obj), set())

    def set_rights(self, domain: str, obj: str, rights: Set[str]) -> None:
        if domain not in self.domains:
            raise ValueError(f"Domain '{domain}' not found.")
        if obj not in self.objects:
            raise ValueError(f"Object '{obj}' not found.")
        cleaned = {r.upper() for r in rights if r.upper() in self.VALID_RIGHTS}
        if cleaned:
            self.matrix[(domain, obj)] = cleaned
        else:
            self.matrix.pop((domain, obj), None)

    def add_domain(self, domain: str) -> None:
        domain = domain.strip()
        if not domain:
            raise ValueError("Domain name cannot be empty.")
        if domain in self.domains:
            raise ValueError(f"Domain '{domain}' already exists.")
        self.domains.append(domain)

    def add_object(self, obj: str) -> None:
        obj = obj.strip()
        if not obj:
            raise ValueError("Object name cannot be empty.")
        if obj in self.objects:
            raise ValueError(f"Object '{obj}' already exists.")
        self.objects.append(obj)

    def delete_domain(self, domain: str) -> None:
        if domain in self.domains:
            self.domains.remove(domain)
            keys = [k for k in self.matrix if k[0] == domain]
            for k in keys:
                del self.matrix[k]
            self.domain_switches.pop(domain, None)

    def delete_object(self, obj: str) -> None:
        if obj in self.objects:
            self.objects.remove(obj)
            keys = [k for k in self.matrix if k[1] == obj]
            for k in keys:
                del self.matrix[k]

    def check_access(self, domain: str, obj: str, operation: str, model_type: str = "Access Matrix") -> SecurityResult:
        """Verify access right using Access Matrix, ACL, or Capability List."""
        op_code = operation[0].upper()
        if op_code not in self.VALID_RIGHTS:
            raise ValueError(f"Unknown operation '{operation}'. Must be Read (R), Write (W), Execute (X), or Owner (O).")

        steps: List[str] = []
        steps.append(f"Subject requesting access: '{domain}'")
        steps.append(f"Target resource object: '{obj}'")
        steps.append(f"Requested operation: '{operation}' ({op_code})")

        if model_type == "Access Matrix":
            steps.append(f"[Access Matrix View] Inspecting cell [{domain}, {obj}]...")
            rights = self.get_rights(domain, obj)
            steps.append(f"Found matrix entry rights: {sorted(list(rights)) if rights else 'None'}")
            granted = op_code in rights
        elif model_type == "ACL":
            steps.append(f"[ACL View] Decomposing matrix column for object '{obj}'...")
            acl = self.get_acl_for_object(obj)
            domain_entry = next((entry for entry in acl if entry[0] == domain), None)
            if domain_entry:
                steps.append(f"Found ACL entry for '{domain}': {sorted(list(domain_entry[1]))}")
                granted = op_code in domain_entry[1]
            else:
                steps.append(f"No entry for '{domain}' in ACL for '{obj}' (Default Deny).")
                granted = False
        else:  # Capability List
            steps.append(f"[Capability List View] Decomposing matrix row for subject '{domain}'...")
            clist = self.get_capability_list_for_domain(domain)
            cap_entry = next((entry for entry in clist if entry[0] == obj), None)
            if cap_entry:
                steps.append(f"Subject possesses capability ticket for '{obj}': {sorted(list(cap_entry[1]))}")
                granted = op_code in cap_entry[1]
            else:
                steps.append(f"Subject '{domain}' has no capability ticket for '{obj}' (Default Deny).")
                granted = False

        if granted:
            steps.append(f"DECISION: ACCESS GRANTED. '{domain}' is authorized for '{operation}' on '{obj}'.")
        else:
            steps.append(f"DECISION: ACCESS DENIED. Missing '{op_code}' permission.")

        return SecurityResult(
            subject=domain,
            object_name=obj,
            operation=operation,
            granted=granted,
            model_used=model_type,
            audit_trail=steps,
        )

    def get_acl_for_object(self, obj: str) -> List[Tuple[str, Set[str]]]:
        """Column decomposition: returns list of (Domain, Rights) for this object."""
        result = []
        for d in self.domains:
            r = self.get_rights(d, obj)
            if r:
                result.append((d, r))
        return result

    def get_capability_list_for_domain(self, domain: str) -> List[Tuple[str, Set[str]]]:
        """Row decomposition: returns list of (Object, Rights) for this domain."""
        result = []
        for o in self.objects:
            r = self.get_rights(domain, o)
            if r:
                result.append((o, r))
        return result
