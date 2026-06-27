# backend/tests/test_roles.py
import pytest
from werewolf.game.roles import Role, RoleType, Permission


class TestRole:
    def test_create_werewolf_role(self):
        role = Role(role_id=1, role_type=RoleType.WEREWOLF, is_player=False)
        assert role.role_id == 1
        assert role.role_type == RoleType.WEREWOLF
        assert role.is_player is False
        assert role.is_alive is True

    def test_create_player_seer_role(self):
        role = Role(role_id=3, role_type=RoleType.SEER, is_player=True)
        assert role.is_player is True
        assert role.is_alive is True

    def test_role_death(self):
        role = Role(role_id=2, role_type=RoleType.VILLAGER, is_player=False)
        assert role.is_alive is True
        role.die()
        assert role.is_alive is False

    def test_werewolf_has_kill_permission(self):
        role = Role(role_id=1, role_type=RoleType.WEREWOLF, is_player=False)
        assert role.has_permission(Permission.NIGHT_KILL)

    def test_seer_has_check_permission(self):
        role = Role(role_id=3, role_type=RoleType.SEER, is_player=False)
        assert role.has_permission(Permission.NIGHT_CHECK)

    def test_villager_has_vote_permission(self):
        role = Role(role_id=4, role_type=RoleType.VILLAGER, is_player=False)
        assert role.has_permission(Permission.VOTE)
        assert not role.has_permission(Permission.NIGHT_KILL)

    def test_all_roles_have_vote_permission(self):
        for role_type in RoleType:
            role = Role(role_id=1, role_type=role_type, is_player=False)
            assert role.has_permission(Permission.VOTE)
