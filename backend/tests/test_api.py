import pytest
from unittest.mock import patch, MagicMock
from werewolf.api.client import ClaudeClient


class TestClaudeClient:
    def test_client_creation(self):
        with patch('werewolf.api.client.anthropic.Anthropic') as mock_anthropic:
            client = ClaudeClient(api_key="test-key")
            mock_anthropic.assert_called_once_with(
                api_key="test-key",
                base_url="https://api.deepseek.com/anthropic"
            )

    def test_client_custom_model_and_url(self):
        with patch('werewolf.api.client.anthropic.Anthropic') as mock_anthropic:
            client = ClaudeClient(
                api_key="test-key",
                model="deepseek-v4-pro[1m]",
                base_url="https://custom.api.com"
            )
            mock_anthropic.assert_called_once_with(
                api_key="test-key",
                base_url="https://custom.api.com"
            )

    def test_chat_parses_text_response(self):
        with patch('werewolf.api.client.anthropic.Anthropic') as mock_anthropic:
            mock_block = MagicMock()
            mock_block.type = "text"
            mock_block.text = "Hello"

            mock_response = MagicMock()
            mock_response.content = [mock_block]
            mock_response.stop_reason = "end_turn"

            mock_instance = MagicMock()
            mock_instance.messages.create.return_value = mock_response
            mock_anthropic.return_value = mock_instance

            client = ClaudeClient(api_key="test-key")
            result = client.chat(
                system_prompt="You are helpful",
                messages=[{"role": "user", "content": "Hi"}]
            )

            assert result["content"] == "Hello"
            assert result["tool_calls"] == []
            assert result["stop_reason"] == "end_turn"

    def test_chat_parses_tool_use(self):
        with patch('werewolf.api.client.anthropic.Anthropic') as mock_anthropic:
            text_block = MagicMock()
            text_block.type = "text"
            text_block.text = "I'll kill role 3"

            tool_block = MagicMock()
            tool_block.type = "tool_use"
            tool_block.id = "tool_123"
            tool_block.name = "kill"
            tool_block.input = {"target_id": 3}

            mock_response = MagicMock()
            mock_response.content = [text_block, tool_block]
            mock_response.stop_reason = "tool_use"

            mock_instance = MagicMock()
            mock_instance.messages.create.return_value = mock_response
            mock_anthropic.return_value = mock_instance

            client = ClaudeClient(api_key="test-key")
            result = client.chat(
                system_prompt="You are a wolf",
                messages=[{"role": "user", "content": "Who to kill?"}],
                tools=[{"name": "kill", "description": "Kill someone"}]
            )

            assert result["content"] == "I'll kill role 3"
            assert len(result["tool_calls"]) == 1
            assert result["tool_calls"][0]["name"] == "kill"
            assert result["tool_calls"][0]["input"]["target_id"] == 3

    def test_chat_with_tool_loop(self):
        with patch('werewolf.api.client.anthropic.Anthropic') as mock_anthropic:
            tool_block = MagicMock()
            tool_block.type = "tool_use"
            tool_block.id = "tool_1"
            tool_block.name = "vote"
            tool_block.input = {"target_id": 2}

            first_response = MagicMock()
            first_response.content = [tool_block]
            first_response.stop_reason = "tool_use"

            text_block = MagicMock()
            text_block.type = "text"
            text_block.text = "I voted for role 2"

            second_response = MagicMock()
            second_response.content = [text_block]
            second_response.stop_reason = "end_turn"

            mock_instance = MagicMock()
            mock_instance.messages.create.side_effect = [first_response, second_response]
            mock_anthropic.return_value = mock_instance

            client = ClaudeClient(api_key="test-key")

            def mock_handler(name, input_data):
                return {"success": True, "voted": input_data["target_id"]}

            result = client.chat_with_tool_loop(
                system_prompt="Vote now",
                messages=[{"role": "user", "content": "Cast your vote"}],
                tools=[{"name": "vote"}],
                tool_handler=mock_handler
            )

            assert result["content"] == "I voted for role 2"
            assert len(result["tool_results"]) == 1
            assert result["tool_results"][0]["name"] == "vote"
