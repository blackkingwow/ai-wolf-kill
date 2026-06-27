"""角色和职业定义"""

from enum import Enum, auto
from dataclasses import dataclass, field


class RoleType(Enum):
    """职业类型"""
    WEREWOLF = auto()   # 狼人
    SEER = auto()       # 预言家
    VILLAGER = auto()   # 平民


class Permission(Enum):
    """能力权限标签"""
    NIGHT_KILL = auto()    # 夜间杀人
    NIGHT_CHECK = auto()   # 夜间查验
    VOTE = auto()          # 投票
    SUGGEST_KILL = auto()  # 建议杀人（仅玩家狼人时）


# 职业到权限的映射
ROLE_PERMISSIONS = {
    RoleType.WEREWOLF: {Permission.NIGHT_KILL, Permission.VOTE, Permission.SUGGEST_KILL},
    RoleType.SEER: {Permission.NIGHT_CHECK, Permission.VOTE},
    RoleType.VILLAGER: {Permission.VOTE},
}


@dataclass
class Role:
    """角色实例"""
    role_id: int
    role_type: RoleType
    is_player: bool
    is_alive: bool = True

    def die(self) -> None:
        """角色死亡"""
        self.is_alive = False

    def has_permission(self, permission: Permission) -> bool:
        """检查是否拥有指定权限"""
        if not self.is_alive:
            return False
        return permission in ROLE_PERMISSIONS.get(self.role_type, set())

    def get_permissions(self) -> set[Permission]:
        """获取所有权限"""
        if not self.is_alive:
            return set()
        return ROLE_PERMISSIONS.get(self.role_type, set())
