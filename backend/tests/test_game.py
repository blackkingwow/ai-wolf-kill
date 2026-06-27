import pytest
from werewolf.gm.state_machine import GameState, Phase


class TestGameState:
    def test_initial_state(self):
        state = GameState(player_count=6)
        assert state.current_phase == Phase.INIT
        assert state.round_number == 0
        assert len(state.alive_role_ids) == 6

    def test_phase_transitions(self):
        state = GameState(player_count=6)
        state.advance_phase()
        assert state.current_phase == Phase.NIGHT_WOLF
        state.advance_phase()
        assert state.current_phase == Phase.NIGHT_WOLF_RESOLVE
        state.advance_phase()
        assert state.current_phase == Phase.NIGHT_SEER

    def test_role_death(self):
        state = GameState(player_count=6)
        state.mark_dead(role_id=4)
        assert 4 not in state.alive_role_ids
        assert len(state.alive_role_ids) == 5

    def test_check_game_over_no_werewolves(self):
        state = GameState(player_count=6)
        state.role_assignments = {1: "WEREWOLF", 2: "WEREWOLF", 3: "SEER", 4: "VILLAGER", 5: "VILLAGER", 6: "VILLAGER"}
        state.mark_dead(1)
        state.mark_dead(2)
        result = state.check_game_over()
        assert result["is_over"]
        assert result["winner"] == "good"

    def test_check_game_over_werewolves_dominate(self):
        state = GameState(player_count=6)
        state.role_assignments = {1: "WEREWOLF", 2: "WEREWOLF", 3: "SEER", 4: "VILLAGER", 5: "VILLAGER", 6: "VILLAGER"}
        state.mark_dead(3)
        state.mark_dead(4)
        state.mark_dead(5)
        result = state.check_game_over()
        assert result["is_over"]
        assert result["winner"] == "wolf"

    def test_calculate_votes(self):
        state = GameState(player_count=6)
        state.votes = {1: 3, 2: 3, 3: 1, 4: 3, 5: 1}
        results = state.calculate_votes(is_player=lambda x: x == 3)
        assert results[3] == 3.0  # 1+1+1 (from roles 1,2,4)
        assert results[1] == 2.5  # 1.5 (from player 3) + 1 (from role 5)

    def test_game_not_over(self):
        state = GameState(player_count=6)
        state.role_assignments = {1: "WEREWOLF", 2: "WEREWOLF", 3: "SEER", 4: "VILLAGER", 5: "VILLAGER", 6: "VILLAGER"}
        result = state.check_game_over()
        assert not result["is_over"]


class TestGame:
    def test_game_initialization(self):
        from werewolf.game.game import Game
        from werewolf.game.roles import RoleType
        game = Game(player_count=6)
        result = game.initialize(player_role_id=3, player_role_type=RoleType.SEER, api_key="test-key")
        assert result["player_role"] == "SEER"
        assert len(result["role_assignments"]) == 6
        assert game.player is not None
        assert len(game.agents) == 5

    def test_role_distribution_correct_counts(self):
        from werewolf.game.game import Game
        from werewolf.game.roles import RoleType
        game = Game(player_count=6)
        result = game.initialize(player_role_id=1, player_role_type=RoleType.WEREWOLF, api_key="test-key")
        assignments = result["role_assignments"]
        assert list(assignments.values()).count("WEREWOLF") == 2
        assert list(assignments.values()).count("SEER") == 1
        assert list(assignments.values()).count("VILLAGER") == 3

    def test_is_player(self):
        from werewolf.game.game import Game
        from werewolf.game.roles import RoleType
        game = Game(player_count=6)
        game.initialize(player_role_id=3, player_role_type=RoleType.SEER, api_key="test-key")
        assert game.is_player(3) is True
        assert game.is_player(1) is False


class TestGameLoop:
    def test_game_log_event(self):
        from werewolf.game.game import Game
        from werewolf.game.roles import RoleType
        game = Game(player_count=6)
        game.initialize(player_role_id=3, player_role_type=RoleType.SEER, api_key="test-key")
        game._log_event("test_event", {"key": "value"})
        log = game.get_game_log()
        assert len(log) == 1
        assert log[0]["type"] == "test_event"

    def test_resolve_wolf_kill(self):
        from werewolf.game.game import Game
        from werewolf.gm.phases import PhaseContext
        from werewolf.game.roles import RoleType
        game = Game(player_count=6)
        game.initialize(player_role_id=3, player_role_type=RoleType.SEER, api_key="test-key")
        game.state.pending_kill = 4
        ctx = PhaseContext(state=game.state, memory=game.memory, agents=game.agents, player=game.player, claude_client=None)
        game._resolve_wolf_kill(ctx)
        assert not game.state.is_alive(4)
        assert game.state.pending_kill is None

    def test_resolve_vote_executes_highest(self):
        from werewolf.game.game import Game
        from werewolf.gm.phases import PhaseContext
        from werewolf.game.roles import RoleType
        game = Game(player_count=6)
        game.initialize(player_role_id=3, player_role_type=RoleType.SEER, api_key="test-key")
        game.state.votes = {1: 2, 2: 1, 3: 2, 4: 2, 5: 1, 6: 2}
        ctx = PhaseContext(state=game.state, memory=game.memory, agents=game.agents, player=game.player, claude_client=None)
        executed = game._resolve_vote(ctx)
        assert executed == 2  # 2号得票最多
        assert not game.state.is_alive(2)

    def test_game_over_player_killed(self):
        from werewolf.game.game import Game
        from werewolf.game.roles import RoleType
        game = Game(player_count=6)
        game.initialize(player_role_id=3, player_role_type=RoleType.SEER, api_key="test-key")
        # 模拟玩家被杀
        game.state.mark_dead(3)
        game.player.die()
        assert not game.check_player_alive()
