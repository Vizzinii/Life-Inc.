from dataclasses import dataclass, field
from typing import Dict, List, Mapping


@dataclass
class AccessControl:
    roles: Dict[str, List[str]] = field(default_factory=dict)
    permissions: Dict[str, List[str]] = field(default_factory=dict)
    audit_logs: List[Mapping[str, str]] = field(default_factory=list)
    user_permissions: Dict[str, List[str]] = field(default_factory=dict)

    def assign_role(self, user_id: str, role: str) -> None:
        self.roles.setdefault(user_id, [])
        if role not in self.roles[user_id]:
            self.roles[user_id].append(role)
            self.log_audit_trail("assign_role", {"user_id": user_id, "role": role})

    def revoke_role(self, user_id: str, role: str) -> None:
        if role in self.roles.get(user_id, []):
            self.roles[user_id].remove(role)
            self.log_audit_trail("revoke_role", {"user_id": user_id, "role": role})

    def set_role_permissions(self, role: str, permissions: List[str]) -> None:
        self.permissions[role] = list(dict.fromkeys(permissions))
        self.log_audit_trail("set_role_permissions", {"role": role})

    def grant_permission(self, user_id: str, permission: str) -> None:
        self.user_permissions.setdefault(user_id, [])
        if permission not in self.user_permissions[user_id]:
            self.user_permissions[user_id].append(permission)
            self.log_audit_trail("grant_permission", {"user_id": user_id, "permission": permission})

    def revoke_permission(self, user_id: str, permission: str) -> None:
        if permission in self.user_permissions.get(user_id, []):
            self.user_permissions[user_id].remove(permission)
            self.log_audit_trail("revoke_permission", {"user_id": user_id, "permission": permission})

    def check_permission(self, user_id: str, permission: str) -> bool:
        if permission in self.user_permissions.get(user_id, []):
            return True
        for role in self.roles.get(user_id, []):
            if permission in self.permissions.get(role, []):
                return True
        return False

    def log_audit_trail(self, action: str, detail: Mapping[str, str]) -> None:
        record = {"action": action, **detail}
        self.audit_logs.append(record)
