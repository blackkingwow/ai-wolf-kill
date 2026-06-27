import pytest
from werewolf.agents.prompt_builder import PromptBuilder
from werewolf.game.roles import RoleType


class TestPromptBuilder:
    def test_build_system_prompt_werewolf(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(role_id="role_1", role_number=1, role_type=RoleType.WEREWOLF)
        assert "狼人" in prompt
        assert "保全自身" in prompt
        assert "你的编号是" in prompt
        assert "1号" in prompt

    def test_build_system_prompt_seer(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(role_id="role_3", role_number=3, role_type=RoleType.SEER)
        assert "预言家" in prompt
        assert "找出狼人" in prompt

    def test_build_system_prompt_villager(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(role_id="role_4", role_number=4, role_type=RoleType.VILLAGER)
        assert "平民" in prompt

    def test_build_system_includes_prohibited_rules(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(role_id="role_1", role_number=1, role_type=RoleType.WEREWOLF)
        assert "禁止" in prompt or "不要" in prompt
        assert "私人记忆" in prompt or "后台" in prompt

    def test_build_user_message_with_context(self):
        builder = PromptBuilder()
        context = {
            "private": [{"event": "role_assigned", "role_type": "WEREWOLF"}],
            "public": [{"event": "speech", "speaker": 2, "content": "我觉得1号可疑"}]
        }
        message = builder.build_user_message(phase="night_wolf", round_number=1, context=context)
        assert "狼人夜" in message or "夜晚" in message
