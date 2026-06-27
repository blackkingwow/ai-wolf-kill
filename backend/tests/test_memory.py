import pytest
from werewolf.memory.store import MemoryStore
from werewolf.memory.service import MemoryService, MemoryType


class TestMemoryStore:
    def test_create_private_memory(self):
        store = MemoryStore()
        store.create_private("role_1")
        assert store.has_private("role_1")
        assert not store.has_private("role_2")

    def test_write_and_read_private(self):
        store = MemoryStore()
        store.create_private("role_1")
        store.write_private("role_1", {"event": "night_kill", "target": 3})
        records = store.read_private("role_1")
        assert len(records) == 1
        assert records[0]["event"] == "night_kill"

    def test_private_isolation(self):
        store = MemoryStore()
        store.create_private("role_1")
        store.create_private("role_2")
        store.write_private("role_1", {"from": "role_1"})
        store.write_private("role_2", {"from": "role_2"})
        assert len(store.read_private("role_1")) == 1
        assert len(store.read_private("role_2")) == 1
        assert store.read_private("role_1")[0]["from"] == "role_1"

    def test_write_and_read_public(self):
        store = MemoryStore()
        store.write_public({"type": "death", "victim": 4})
        store.write_public({"type": "speech", "speaker": 1, "content": "..."})
        records = store.read_public()
        assert len(records) == 2

    def test_get_all_for_role(self):
        store = MemoryStore()
        store.create_private("role_1")
        store.write_private("role_1", {"private": True})
        store.write_public({"public": True})
        all_records = store.get_all_for_role("role_1")
        assert len(all_records) == 2


class TestMemoryService:
    def test_init_creates_all_role_memories(self):
        service = MemoryService(role_count=6)
        for i in range(1, 7):
            assert service.store.has_private(f"role_{i}")

    def test_record_to_private(self):
        service = MemoryService(role_count=6)
        service.record(MemoryType.PRIVATE, role_id="role_1", event="role_assigned", role_type="WEREWOLF")
        records = service.store.read_private("role_1")
        assert len(records) == 1
        assert records[0]["event"] == "role_assigned"

    def test_record_to_public(self):
        service = MemoryService(role_count=6)
        service.record(MemoryType.PUBLIC, event="death_announced", victim=4, round_number=1)
        records = service.store.read_public()
        assert len(records) == 1
        assert records[0]["event"] == "death_announced"

    def test_get_context_for_role(self):
        service = MemoryService(role_count=6)
        service.record(MemoryType.PRIVATE, "role_1", event="private_event")
        service.record(MemoryType.PUBLIC, event="public_event")
        context = service.get_context("role_1")
        assert "private" in context
        assert "public" in context
        assert len(context["private"]) == 1
        assert len(context["public"]) == 1

    def test_get_context_for_nonexistent_role(self):
        service = MemoryService(role_count=6)
        with pytest.raises(KeyError):
            service.get_context("role_99")

    def test_record_death_event(self):
        service = MemoryService(role_count=6)
        service.record_death(victim_id=4, round_number=2)
        records = service.store.read_public()
        assert len(records) == 1
        assert records[0]["event"] == "death"
        assert records[0]["victim"] == 4

    def test_record_speech(self):
        service = MemoryService(role_count=6)
        service.record_speech(speaker_id=1, content="我觉得2号很可疑")
        records = service.store.read_public()
        assert records[0]["event"] == "speech"
        assert records[0]["speaker"] == 1

    def test_record_vote(self):
        service = MemoryService(role_count=6)
        service.record_vote(voter_id=1, target_id=2, is_player=False)
        records = service.store.read_public()
        assert records[0]["event"] == "vote"
        assert records[0]["voter"] == 1
        assert records[0]["target"] == 2
        assert records[0]["weight"] == 1.0

    def test_record_player_vote_with_weight(self):
        service = MemoryService(role_count=6)
        service.record_vote(voter_id=3, target_id=1, is_player=True)
        records = service.store.read_public()
        assert records[0]["weight"] == 1.5
