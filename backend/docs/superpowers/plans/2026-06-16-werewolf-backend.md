# AI狼人杀 后端系统实现计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 实现一套6人AI狼人杀游戏后端系统，包含记忆库、Tool系统、Agent管理和游戏状态机。

**Architecture:** 中央Game Manager管理游戏流程，Agent通过Tool与系统交互，Memory Service统一管理私人/公共记忆。

**Tech Stack:** Python 3.10+ / Anthropic Claude SDK / pytest

---

## 文件结构

```
backend/
├── werewolf/                    # 主包
│   ├── __init__.py
│   ├── memory/                  # 记忆库系统
│   │   ├── __init__.py
│   │   ├── service.py           # MemoryService主类
│   │   └── store.py             # 存储实现（内存/文件）
│   ├── tools/                   # Tool系统
│   │   ├── __init__.py
│   │   ├── registry.py          # ToolRegistry主类
│   │   ├── base.py              # Tool基类和schema
│   │   ├── kill.py              # kill tool
│   │   ├── check.py             # check tool
│   │   ├── vote.py              # vote tool
│   │   └── suggest.py           # suggest tool
│   ├── agents/                  # Agent系统
│   │   ├── __init__.py
│   │   ├── agent.py             # Agent主类
│   │   ├── prompt_builder.py    # 提示词构建
│   │   └── player_adapter.py    # 真人玩家适配器
│   ├── gm/                      # 游戏管理器
│   │   ├── __init__.py
│   │   ├── state_machine.py     # 状态机
│   │   └── phases.py            # 各阶段处理器
│   └── game/                    # 游戏核心
│       ├── __init__.py
│       ├── game.py              # 游戏主类
│       ├── roles.py             # 角色和职业定义
│       └── events.py            # 游戏事件
├── tests/                       # 测试
│   ├── __init__.py
│   ├── test_memory.py
│   ├── test_tools.py
│   ├── test_agent.py
│   └── test_game.py
├── docs/                        # 文档
└── main.py                      # 入口
```

---

## Task 1: 项目初始化和基础结构

**Files:**
- Create: `backend/werewolf/__init__.py`
- Create: `backend/pyproject.toml`
- Create: `backend/tests/__init__.py`

- [ ] **Step 1: 创建项目配置文件**

```toml
# backend/pyproject.toml
[project]
name = "werewolf"
version = "0.1.0"
description = "AI狼人杀游戏后端"
requires-python = ">=3.10"
dependencies = [
    "anthropic>=0.40.0",
]

[project.optional-dependencies]
dev = [
    "pytest>=8.0.0",
    "pytest-asyncio>=0.23.0",
]
```

- [ ] **Step 2: 创建主包初始化文件**

```python
# backend/werewolf/__init__.py
"""AI狼人杀游戏后端包"""

__version__ = "0.1.0"
```

```python
# backend/tests/__init__.py
"""测试包"""
```

- [ ] **Step 3: 安装依赖**

```bash
cd backend
pip install -e ".[dev]"
```

- [ ] **Step 4: 验证安装**

```bash
python -c "import werewolf; print(werewolf.__version__)"
```

Expected: `0.1.0`

- [ ] **Step 5: 提交**

```bash
git add .
git commit -m "chore: initialize project structure"
```

---

## Task 2: 角色和职业定义

**Files:**
- Create: `backend/werewolf/game/__init__.py`
- Create: `backend/werewolf/game/roles.py`
- Create: `backend/tests/test_roles.py`

- [ ] **Step 1: 编写角色定义的测试**

```python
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
```

- [ ] **Step 2: 运行测试验证失败**

```bash
cd backend
pytest tests/test_roles.py -v
```

Expected: FAIL - `ModuleNotFoundError: No module named 'werewolf.game'`

- [ ] **Step 3: 实现角色和职业定义**

```python
# backend/werewolf/game/__init__.py
"""游戏核心模块"""
```

```python
# backend/werewolf/game/roles.py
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
```

- [ ] **Step 4: 运行测试验证通过**

```bash
pytest tests/test_roles.py -v
```

Expected: 所有测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend/werewolf/game/ backend/tests/test_roles.py
git commit -m "feat: add role and permission definitions"
```

---

## Task 3: 记忆库系统 - 存储层

**Files:**
- Create: `backend/werewolf/memory/__init__.py`
- Create: `backend/werewolf/memory/store.py`
- Create: `backend/tests/test_memory.py`

- [ ] **Step 1: 编写存储层测试**

```python
# backend/tests/test_memory.py
import pytest
from werewolf.memory.store import MemoryStore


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
```

- [ ] **Step 2: 运行测试验证失败**

```bash
pytest tests/test_memory.py::TestMemoryStore -v
```

Expected: FAIL - `ModuleNotFoundError`

- [ ] **Step 3: 实现存储层**

```python
# backend/werewolf/memory/__init__.py
"""记忆库模块"""
```

```python
# backend/werewolf/memory/store.py
"""记忆存储实现"""

from dataclasses import dataclass, field
from typing import Any
import copy


@dataclass
class MemoryStore:
    """内存记忆存储"""

    # 私人记忆: role_id -> list of records
    _private: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    # 公共记忆
    _public: list[dict[str, Any]] = field(default_factory=list)

    def create_private(self, role_id: str) -> None:
        """创建私人记忆空间"""
        if role_id not in self._private:
            self._private[role_id] = []

    def has_private(self, role_id: str) -> bool:
        """检查私人记忆是否存在"""
        return role_id in self._private

    def write_private(self, role_id: str, record: dict[str, Any]) -> None:
        """写入私人记忆"""
        if role_id not in self._private:
            raise KeyError(f"Private memory for {role_id} not found")
        self._private[role_id].append(copy.deepcopy(record))

    def read_private(self, role_id: str) -> list[dict[str, Any]]:
        """读取私人记忆"""
        if role_id not in self._private:
            raise KeyError(f"Private memory for {role_id} not found")
        return copy.deepcopy(self._private[role_id])

    def write_public(self, record: dict[str, Any]) -> None:
        """写入公共记忆"""
        self._public.append(copy.deepcopy(record))

    def read_public(self) -> list[dict[str, Any]]:
        """读取公共记忆"""
        return copy.deepcopy(self._public)

    def get_all_for_role(self, role_id: str) -> list[dict[str, Any]]:
        """获取指定角色的所有可见记忆"""
        result = []
        # 加入私人记忆
        if role_id in self._private:
            result.extend(copy.deepcopy(self._private[role_id]))
        # 加入公共记忆
        result.extend(copy.deepcopy(self._public))
        return result

    def clear(self) -> None:
        """清空所有记忆（测试用）"""
        self._private.clear()
        self._public.clear()
```

- [ ] **Step 4: 运行测试验证通过**

```bash
pytest tests/test_memory.py::TestMemoryStore -v
```

Expected: 所有测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend/werewolf/memory/ backend/tests/test_memory.py
git commit -m "feat: implement memory storage layer"
```

---

## Task 4: 记忆库系统 - MemoryService

**Files:**
- Create: `backend/werewolf/memory/service.py`
- Modify: `backend/tests/test_memory.py` (追加测试)

- [ ] **Step 1: 编写MemoryService测试**

```python
# 追加到 backend/tests/test_memory.py

from werewolf.memory.service import MemoryService, MemoryType


class TestMemoryService:
    def test_init_creates_all_role_memories(self):
        service = MemoryService(role_count=6)
        for i in range(1, 7):
            assert service.store.has_private(f"role_{i}")

    def test_record_to_private(self):
        service = MemoryService(role_count=6)
        service.record(
            MemoryType.PRIVATE,
            role_id="role_1",
            event="role_assigned",
            role_type="WEREWOLF"
        )
        records = service.store.read_private("role_1")
        assert len(records) == 1
        assert records[0]["event"] == "role_assigned"

    def test_record_to_public(self):
        service = MemoryService(role_count=6)
        service.record(
            MemoryType.PUBLIC,
            event="death_announced",
            victim=4,
            round_number=1
        )
        records = service.store.read_public()
        assert len(records) == 1
        assert records[0]["event"] == "death_announced"

    def test_get_context_for_role(self):
        service = MemoryService(role_count=6)
        # 写入私人记忆
        service.record(MemoryType.PRIVATE, "role_1", event="private_event")
        # 写入公共记忆
        service.record(MemoryType.PUBLIC, event="public_event")
        # 获取上下文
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
```

- [ ] **Step 2: 运行测试验证失败**

```bash
pytest tests/test_memory.py::TestMemoryService -v
```

Expected: FAIL - `ModuleNotFoundError: No module named 'werewolf.memory.service'`

- [ ] **Step 3: 实现MemoryService**

```python
# backend/werewolf/memory/service.py
"""记忆服务主类"""

from enum import Enum, auto
from dataclasses import dataclass
from typing import Any
from .store import MemoryStore


class MemoryType(Enum):
    """记忆类型"""
    PRIVATE = auto()
    PUBLIC = auto()


@dataclass
class MemoryService:
    """记忆服务 - 统一管理私人和公共记忆"""

    role_count: int
    store: MemoryStore = None

    def __post_init__(self):
        if self.store is None:
            self.store = MemoryStore()
        # 为每个角色创建私人记忆空间
        for i in range(1, self.role_count + 1):
            self.store.create_private(f"role_{i}")

    def record(
        self,
        memory_type: MemoryType,
        role_id: str | None = None,
        event: str = "",
        **kwargs: Any
    ) -> None:
        """记录一条记忆"""
        record = {"event": event, **kwargs}

        if memory_type == MemoryType.PRIVATE:
            if role_id is None:
                raise ValueError("role_id required for private memory")
            self.store.write_private(role_id, record)
        else:
            self.store.write_public(record)

    def get_context(self, role_id: str) -> dict[str, list[dict[str, Any]]]:
        """获取指定角色的上下文记忆"""
        if not self.store.has_private(role_id):
            raise KeyError(f"Role {role_id} not found")

        return {
            "private": self.store.read_private(role_id),
            "public": self.store.read_public()
        }

    # === 便捷方法 ===

    def record_role_assigned(self, role_id: str, role_type: str) -> None:
        """记录角色分配"""
        self.record(
            MemoryType.PRIVATE,
            role_id=role_id,
            event="role_assigned",
            role_type=role_type
        )

    def record_wolf_suggestion(
        self,
        wolf_id: str,
        target_id: int,
        reason: str
    ) -> None:
        """记录狼人建议"""
        self.record(
            MemoryType.PRIVATE,
            role_id=wolf_id,
            event="wolf_suggestion",
            target=target_id,
            reason=reason
        )

    def record_check_result(
        self,
        seer_id: str,
        target_id: int,
        result: str
    ) -> None:
        """记录预言家查验结果"""
        self.record(
            MemoryType.PRIVATE,
            role_id=seer_id,
            event="check_result",
            target=target_id,
            result=result
        )

    def record_death(self, victim_id: int, round_number: int) -> None:
        """记录死亡公告"""
        self.record(
            MemoryType.PUBLIC,
            event="death",
            victim=victim_id,
            round=round_number
        )

    def record_safe_night(self, round_number: int) -> None:
        """记录平安夜"""
        self.record(
            MemoryType.PUBLIC,
            event="safe_night",
            round=round_number
        )

    def record_speech(self, speaker_id: int, content: str) -> None:
        """记录发言"""
        self.record(
            MemoryType.PUBLIC,
            event="speech",
            speaker=speaker_id,
            content=content
        )

    def record_vote(
        self,
        voter_id: int,
        target_id: int | None,
        is_player: bool
    ) -> None:
        """记录投票"""
        weight = 1.5 if is_player else 1.0
        self.record(
            MemoryType.PUBLIC,
            event="vote",
            voter=voter_id,
            target=target_id,
            weight=weight
        )

    def record_execution(self, executed_id: int, role_type: str) -> None:
        """记录处决公告"""
        self.record(
            MemoryType.PUBLIC,
            event="execution",
            executed=executed_id,
            role_type=role_type
        )
```

- [ ] **Step 4: 运行测试验证通过**

```bash
pytest tests/test_memory.py -v
```

Expected: 所有测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend/werewolf/memory/service.py backend/tests/test_memory.py
git commit -m "feat: implement MemoryService with event recording"
```

---

## Task 5: Tool系统 - 基础架构

**Files:**
- Create: `backend/werewolf/tools/__init__.py`
- Create: `backend/werewolf/tools/base.py`
- Create: `backend/werewolf/tools/registry.py`
- Create: `backend/tests/test_tools.py`

- [ ] **Step 1: 编写Tool基础架构测试**

```python
# backend/tests/test_tools.py
import pytest
from werewolf.tools.base import Tool, ToolResult
from werewolf.tools.registry import ToolRegistry
from werewolf.game.roles import RoleType, Permission


class TestTool:
    def test_tool_definition(self):
        tool = Tool(
            name="kill",
            description="Kill a target role",
            parameters={"target_id": {"type": "integer", "description": "Target role ID"}}
        )
        assert tool.name == "kill"
        schema = tool.to_claude_schema()
        assert schema["name"] == "kill"

    def test_tool_result_success(self):
        result = ToolResult(success=True, data={"killed": 3})
        assert result.success
        assert result.data["killed"] == 3

    def test_tool_result_failure(self):
        result = ToolResult(success=False, error="Invalid target")
        assert not result.success
        assert result.error == "Invalid target"


class TestToolRegistry:
    def test_register_tool(self):
        registry = ToolRegistry()
        tool = Tool(
            name="kill",
            description="Kill a target",
            parameters={"target_id": {"type": "integer"}}
        )
        registry.register("kill", tool)
        assert registry.has("kill")

    def test_get_tools_for_phase(self):
        registry = ToolRegistry()
        # 注册kill tool
        kill_tool = Tool(
            name="kill",
            description="Kill a target",
            parameters={"target_id": {"type": "integer"}},
            required_permissions={Permission.NIGHT_KILL}
        )
        registry.register("kill", kill_tool)

        # 狼人应该能获取kill
        tools = registry.get_tools_for_phase(
            role_type=RoleType.WEREWOLF,
            phase="night_wolf"
        )
        assert len(tools) == 1
        assert tools[0].name == "kill"

        # 平民不能获取kill
        tools = registry.get_tools_for_phase(
            role_type=RoleType.VILLAGER,
            phase="night_wolf"
        )
        assert len(tools) == 0

    def test_get_vote_tool_for_all_roles(self):
        registry = ToolRegistry()
        vote_tool = Tool(
            name="vote",
            description="Vote for a target",
            parameters={"target_id": {"type": "integer"}},
            required_permissions={Permission.VOTE}
        )
        registry.register("vote", vote_tool)

        # 所有职业都应该能投票
        for role_type in RoleType:
            tools = registry.get_tools_for_phase(
                role_type=role_type,
                phase="vote"
            )
            assert len(tools) == 1
```

- [ ] **Step 2: 运行测试验证失败**

```bash
pytest tests/test_tools.py -v
```

Expected: FAIL - `ModuleNotFoundError`

- [ ] **Step 3: 实现Tool基础架构**

```python
# backend/werewolf/tools/__init__.py
"""Tool系统模块"""
```

```python
# backend/werewolf/tools/base.py
"""Tool基类和数据结构"""

from dataclasses import dataclass, field
from typing import Any
from werewolf.game.roles import Permission


@dataclass
class ToolResult:
    """Tool执行结果"""
    success: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str = ""


@dataclass
class Tool:
    """Tool定义"""
    name: str
    description: str
    parameters: dict[str, dict[str, Any]]
    required_permissions: set[Permission] = field(default_factory=set)
    handler: Any = None  # Callable[[dict, Any], ToolResult]

    def to_claude_schema(self) -> dict[str, Any]:
        """转换为Claude SDK tool schema格式"""
        properties = {}
        required = []
        for param_name, param_def in self.parameters.items():
            properties[param_name] = {
                "type": param_def.get("type", "string"),
                "description": param_def.get("description", "")
            }
            if param_def.get("required", False):
                required.append(param_name)

        schema = {
            "name": self.name,
            "description": self.description,
            "input_schema": {
                "type": "object",
                "properties": properties
            }
        }
        if required:
            schema["input_schema"]["required"] = required
        return schema
```

```python
# backend/werewolf/tools/registry.py
"""Tool注册中心"""

from dataclasses import dataclass, field
from typing import Any
from .base import Tool
from werewolf.game.roles import RoleType, Permission, ROLE_PERMISSIONS


@dataclass
class ToolRegistry:
    """Tool注册中心"""

    _tools: dict[str, Tool] = field(default_factory=dict)

    def register(self, name: str, tool: Tool) -> None:
        """注册一个tool"""
        self._tools[name] = tool

    def has(self, name: str) -> bool:
        """检查tool是否已注册"""
        return name in self._tools

    def get(self, name: str) -> Tool:
        """获取tool"""
        if name not in self._tools:
            raise KeyError(f"Tool '{name}' not registered")
        return self._tools[name]

    def get_tools_for_phase(
        self,
        role_type: RoleType,
        phase: str
    ) -> list[Tool]:
        """获取某角色在某阶段可用的tools"""
        permissions = ROLE_PERMISSIONS.get(role_type, set())
        available = []

        for tool in self._tools.values():
            # 检查工具所需权限是否都被满足
            if tool.required_permissions.issubset(permissions):
                # 检查阶段匹配
                if self._matches_phase(tool.name, phase):
                    available.append(tool)

        return available

    def _matches_phase(self, tool_name: str, phase: str) -> bool:
        """检查tool是否适用于当前阶段"""
        phase_tool_mapping = {
            "night_wolf": ["kill", "suggest"],
            "night_seer": ["check"],
            "vote": ["vote"],
        }
        allowed_tools = phase_tool_mapping.get(phase, [])
        return tool_name in allowed_tools

    def get_claude_tools_for_phase(
        self,
        role_type: RoleType,
        phase: str
    ) -> list[dict[str, Any]]:
        """获取Claude SDK格式的tool列表"""
        tools = self.get_tools_for_phase(role_type, phase)
        return [tool.to_claude_schema() for tool in tools]
```

- [ ] **Step 4: 运行测试验证通过**

```bash
pytest tests/test_tools.py::TestTool -v
pytest tests/test_tools.py::TestToolRegistry -v
```

Expected: 所有测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend/werewolf/tools/ backend/tests/test_tools.py
git commit -m "feat: implement tool base architecture and registry"
```

---

## Task 6: Tool系统 - 具体Tool实现

**Files:**
- Create: `backend/werewolf/tools/kill.py`
- Create: `backend/werewolf/tools/check.py`
- Create: `backend/werewolf/tools/vote.py`
- Create: `backend/werewolf/tools/suggest.py`
- Modify: `backend/tests/test_tools.py` (追加测试)

- [ ] **Step 1: 编写具体Tool测试**

```python
# 追加到 backend/tests/test_tools.py

from werewolf.tools.kill import create_kill_tool
from werewolf.tools.check import create_check_tool
from werewolf.tools.vote import create_vote_tool
from werewolf.tools.suggest import create_suggest_tool


class TestKillTool:
    def test_create_kill_tool(self):
        tool = create_kill_tool()
        assert tool.name == "kill"
        assert "target_id" in tool.parameters

    def test_kill_handler(self):
        tool = create_kill_tool()
        game_state = {"alive_roles": {1, 2, 3, 4, 5, 6}, "pending_kill": None}
        result = tool.handler({"target_id": 3}, game_state)
        assert result.success
        assert game_state["pending_kill"] == 3


class TestCheckTool:
    def test_create_check_tool(self):
        tool = create_check_tool()
        assert tool.name == "check"

    def test_check_handler(self):
        tool = create_check_tool()
        game_state = {"role_assignments": {1: "WEREWOLF", 2: "VILLAGER", 3: "SEER"}}
        result = tool.handler({"target_id": 1}, game_state)
        assert result.success
        assert result.data["result"] == "WEREWOLF"


class TestVoteTool:
    def test_create_vote_tool(self):
        tool = create_vote_tool()
        assert tool.name == "vote"

    def test_vote_handler_with_target(self):
        tool = create_vote_tool()
        game_state = {"votes": {}}
        result = tool.handler({"target_id": 2}, game_state, voter_id=1)
        assert result.success
        assert game_state["votes"][1] == 2

    def test_vote_handler_abstain(self):
        tool = create_vote_tool()
        game_state = {"votes": {}}
        result = tool.handler({"target_id": None}, game_state, voter_id=1)
        assert result.success
        assert game_state["votes"][1] is None


class TestSuggestTool:
    def test_create_suggest_tool(self):
        tool = create_suggest_tool()
        assert tool.name == "suggest"

    def test_suggest_handler(self):
        tool = create_suggest_tool()
        game_state = {"suggestions": []}
        result = tool.handler(
            {"target_id": 2, "reason": "发言可疑"},
            game_state,
            wolf_id="role_1"
        )
        assert result.success
        assert len(game_state["suggestions"]) == 1
```

- [ ] **Step 2: 运行测试验证失败**

```bash
pytest tests/test_tools.py::TestKillTool -v
```

Expected: FAIL - `ModuleNotFoundError`

- [ ] **Step 3: 实现具体Tools**

```python
# backend/werewolf/tools/kill.py
"""Kill tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def kill_handler(args: dict[str, Any], game_state: dict[str, Any]) -> ToolResult:
    """Kill tool处理函数"""
    target_id = args.get("target_id")
    if target_id is None:
        return ToolResult(success=False, error="target_id required")

    alive = game_state.get("alive_roles", set())
    if target_id not in alive:
        return ToolResult(success=False, error=f"Role {target_id} is not alive")

    game_state["pending_kill"] = target_id
    return ToolResult(success=True, data={"killed": target_id})


def create_kill_tool() -> Tool:
    """创建kill tool"""
    return Tool(
        name="kill",
        description="在狼人夜杀死一名角色",
        parameters={
            "target_id": {
                "type": "integer",
                "description": "要杀死的目标角色编号",
                "required": True
            }
        },
        required_permissions={Permission.NIGHT_KILL},
        handler=kill_handler
    )
```

```python
# backend/werewolf/tools/check.py
"""Check tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def check_handler(args: dict[str, Any], game_state: dict[str, Any]) -> ToolResult:
    """Check tool处理函数"""
    target_id = args.get("target_id")
    if target_id is None:
        return ToolResult(success=False, error="target_id required")

    assignments = game_state.get("role_assignments", {})
    if target_id not in assignments:
        return ToolResult(success=False, error=f"Role {target_id} not found")

    result = assignments[target_id]
    return ToolResult(success=True, data={"target": target_id, "result": result})


def create_check_tool() -> Tool:
    """创建check tool"""
    return Tool(
        name="check",
        description="在预言家夜查验一名角色的真实职业",
        parameters={
            "target_id": {
                "type": "integer",
                "description": "要查验的角色编号",
                "required": True
            }
        },
        required_permissions={Permission.NIGHT_CHECK},
        handler=check_handler
    )
```

```python
# backend/werewolf/tools/vote.py
"""Vote tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def vote_handler(
    args: dict[str, Any],
    game_state: dict[str, Any],
    voter_id: int = None
) -> ToolResult:
    """Vote tool处理函数"""
    target_id = args.get("target_id")  # None表示弃权
    votes = game_state.get("votes", {})
    votes[voter_id] = target_id
    game_state["votes"] = votes
    return ToolResult(success=True, data={"voter": voter_id, "target": target_id})


def create_vote_tool() -> Tool:
    """创建vote tool"""
    return Tool(
        name="vote",
        description="投票给一名角色，或弃权(不投任何人)",
        parameters={
            "target_id": {
                "type": "integer",
                "description": "要投票的角色编号，设为null表示弃权",
                "required": True
            }
        },
        required_permissions={Permission.VOTE},
        handler=vote_handler
    )
```

```python
# backend/werewolf/tools/suggest.py
"""Suggest tool实现"""

from .base import Tool, ToolResult
from werewolf.game.roles import Permission
from typing import Any


def suggest_handler(
    args: dict[str, Any],
    game_state: dict[str, Any],
    wolf_id: str = None
) -> ToolResult:
    """Suggest tool处理函数"""
    target_id = args.get("target_id")
    reason = args.get("reason", "")

    suggestions = game_state.get("suggestions", [])
    suggestions.append({
        "wolf_id": wolf_id,
        "target": target_id,
        "reason": reason
    })
    game_state["suggestions"] = suggestions

    return ToolResult(
        success=True,
        data={"wolf_id": wolf_id, "target": target_id, "reason": reason}
    )


def create_suggest_tool() -> Tool:
    """创建suggest tool"""
    return Tool(
        name="suggest",
        description="向主刀狼人建议击杀目标及理由",
        parameters={
            "target_id": {
                "type": "integer",
                "description": "建议击杀的目标角色编号",
                "required": True
            },
            "reason": {
                "type": "string",
                "description": "建议理由",
                "required": True
            }
        },
        required_permissions={Permission.SUGGEST_KILL},
        handler=suggest_handler
    )
```

- [ ] **Step 4: 运行测试验证通过**

```bash
pytest tests/test_tools.py -v
```

Expected: 所有测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend/werewolf/tools/ backend/tests/test_tools.py
git commit -m "feat: implement kill, check, vote, suggest tools"
```

---

## Task 7: Agent系统 - 提示词构建

**Files:**
- Create: `backend/werewolf/agents/__init__.py`
- Create: `backend/werewolf/agents/prompt_builder.py`
- Create: `backend/tests/test_prompt_builder.py`

- [ ] **Step 1: 编写提示词构建测试**

```python
# backend/tests/test_prompt_builder.py
import pytest
from werewolf.agents.prompt_builder import PromptBuilder
from werewolf.game.roles import RoleType


class TestPromptBuilder:
    def test_build_system_prompt_werewolf(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(
            role_id="role_1",
            role_number=1,
            role_type=RoleType.WEREWOLF
        )
        assert "狼人" in prompt
        assert "保全自身" in prompt
        assert "你的编号是1号" in prompt

    def test_build_system_prompt_seer(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(
            role_id="role_3",
            role_number=3,
            role_type=RoleType.SEER
        )
        assert "预言家" in prompt
        assert "找出狼人" in prompt

    def test_build_system_prompt_villager(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(
            role_id="role_4",
            role_number=4,
            role_type=RoleType.VILLAGER
        )
        assert "平民" in prompt

    def test_build_system_includes_prohibited_rules(self):
        builder = PromptBuilder()
        prompt = builder.build_system_prompt(
            role_id="role_1",
            role_number=1,
            role_type=RoleType.WEREWOLF
        )
        assert "禁止" in prompt or "不要" in prompt
        assert "私人记忆" in prompt or "后台" in prompt

    def test_build_user_message_with_context(self):
        builder = PromptBuilder()
        context = {
            "private": [
                {"event": "role_assigned", "role_type": "WEREWOLF"}
            ],
            "public": [
                {"event": "speech", "speaker": 2, "content": "我觉得1号可疑"}
            ]
        }
        message = builder.build_user_message(
            phase="night_wolf",
            round_number=1,
            context=context
        )
        assert "狼人夜" in message or "夜晚" in message
```

- [ ] **Step 2: 运行测试验证失败**

```bash
pytest tests/test_prompt_builder.py -v
```

Expected: FAIL - `ModuleNotFoundError`

- [ ] **Step 3: 实现提示词构建器**

```python
# backend/werewolf/agents/__init__.py
"""Agent系统模块"""
```

```python
# backend/werewolf/agents/prompt_builder.py
"""提示词构建器"""

from werewolf.game.roles import RoleType


# 职业描述模板
ROLE_DESCRIPTIONS = {
    RoleType.WEREWOLF: """你是一名**狼人**。

## 职责
- 每晚与其他狼人共同决定击杀一名角色
- 在白天发言时伪装成好人，避免被投票出局

## 胜利条件
- 当所有好人（平民+预言家）被消灭，或狼人数 >= 存活好人数

## 失败条件
- 你被投票处决

## 优先级
1. 保全自身不被发现（最高优先）
2. 消灭所有好人
""",

    RoleType.SEER: """你是一名**预言家**。

## 职责
- 每晚可以查验一名角色的真实职业
- 根据查验结果和他人发言，在白天找出狼人

## 胜利条件
- 所有狼人被投票处决

## 失败条件
- 你被狼人杀死或被投票处决

## 优先级
1. 找出狼人（最高优先）
2. 保全自身

## 策略提示
- 你可以选择公开查验结果来引导投票
- 但要考虑自身安全，过早暴露可能被狼人盯上
""",

    RoleType.VILLAGER: """你是一名**平民**。

## 职责
- 没有特殊能力，只能通过发言和投票参与
- 通过分析他人发言找出狼人

## 胜利条件
- 所有狼人被投票处决

## 失败条件
- 你被狼人杀死或被投票处决

## 优先级
1. 尽力找出狼人（最高优先）
2. 保全自身不被狼人杀死
"""
}

# 阶段指令模板
PHASE_INSTRUCTIONS = {
    "night_wolf": "现在是**狼人夜**。请使用 `kill` tool 选择今晚要击杀的目标。",
    "night_seer": "现在是**预言家夜**。请使用 `check` tool 选择要查验的目标。",
    "discussion": "现在是**讨论阶段**。请按顺序发言，分析局势并指出你认为可疑的角色。",
    "vote": "现在是**投票阶段**。请使用 `vote` tool 投票给你认为最可能是狼人的角色，或弃权。"
}

# 禁区规则
PROHIBITED_RULES = """
## 禁区规则（必须遵守）
- 禁止假装知道其他角色的私人记忆
- 禁止假装知道狼人夜的目标选择（除非你是狼人）
- 禁止假装知道预言家的查验结果（除非你是预言家且选择公开）
- 只能基于公共记忆中的发言和投票记录进行推理
- 禁止引用"系统"、"后台"或任何游戏外信息来论证你的判断
"""


class PromptBuilder:
    """Agent提示词构建器"""

    def build_system_prompt(
        self,
        role_id: str,
        role_number: int,
        role_type: RoleType,
        partner_id: int | None = None
    ) -> str:
        """构建system prompt"""
        parts = [
            "# 游戏规则",
            "你正在参与一局6人AI狼人杀游戏。",
            "共有6名角色：1名真人玩家 + 5名AI。",
            "职业配置：狼人×2、预言家×1、平民×3。",
            "",
            "# 你的身份",
            f"你的编号是 **{role_number}号**。",
            ROLE_DESCRIPTIONS[role_type],
        ]

        # 狼人同伴信息
        if role_type == RoleType.WEREWOLF and partner_id is not None:
            parts.append(f"**你的狼人同伴是 {partner_id}号。**")

        parts.append(PROHIBITED_RULES)
        return "\n".join(parts)

    def build_user_message(
        self,
        phase: str,
        round_number: int,
        context: dict,
        additional_info: str = ""
    ) -> str:
        """构建user message（每轮调用时）"""
        parts = [
            f"## 当前状态",
            f"- 轮次: 第{round_number}轮",
            f"- 阶段: {phase}",
            "",
            "## 你的私人记忆",
            self._format_memory(context.get("private", [])),
            "",
            "## 公共记忆（发言和事件记录）",
            self._format_memory(context.get("public", [])),
            "",
            "## 当前指令",
            PHASE_INSTRUCTIONS.get(phase, "请等待下一步指令。"),
        ]

        if additional_info:
            parts.extend(["", additional_info])

        return "\n".join(parts)

    def _format_memory(self, records: list[dict]) -> str:
        """格式化记忆记录为文本"""
        if not records:
            return "(无记录)"

        lines = []
        for record in records:
            event = record.get("event", "unknown")
            if event == "role_assigned":
                lines.append(f"- 你的职业: {record.get('role_type', '')}")
            elif event == "death":
                lines.append(f"- 第{record.get('round', '?')}轮: {record.get('victim', '?')}号死亡")
            elif event == "safe_night":
                lines.append(f"- 第{record.get('round', '?')}轮: 平安夜，无人死亡")
            elif event == "speech":
                lines.append(f"- {record.get('speaker', '?')}号发言: {record.get('content', '')}")
            elif event == "vote":
                target = record.get('target')
                target_str = f"{target}号" if target else "弃权"
                lines.append(f"- {record.get('voter', '?')}号投票给{target_str}")
            elif event == "execution":
                lines.append(f"- {record.get('executed', '?')}号被处决，身份是{record.get('role_type', '')}")
            elif event == "check_result":
                lines.append(f"- 查验{record.get('target', '?')}号: 结果是{record.get('result', '')}")
            elif event == "wolf_suggestion":
                lines.append(f"- 同伴建议: 杀{record.get('target', '?')}号，理由: {record.get('reason', '')}")
            else:
                lines.append(f"- {event}: {record}")

        return "\n".join(lines) if lines else "(无记录)"
```

- [ ] **Step 4: 运行测试验证通过**

```bash
pytest tests/test_prompt_builder.py -v
```

Expected: 所有测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend/werewolf/agents/ backend/tests/test_prompt_builder.py
git commit -m "feat: implement prompt builder with role descriptions"
```

---

## Task 8: Agent系统 - Agent主类

**Files:**
- Create: `backend/werewolf/agents/agent.py`
- Create: `backend/werewolf/agents/player_adapter.py`
- Create: `backend/tests/test_agent.py`

- [ ] **Step 1: 编写Agent测试**

```python
# backend/tests/test_agent.py
import pytest
from werewolf.agents.agent import Agent
from werewolf.game.roles import Role, RoleType


class TestAgent:
    def test_create_agent(self):
        role = Role(role_id=1, role_type=RoleType.WEREWOLF, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        assert agent.role_id == "role_1"
        assert agent.role_type == RoleType.WEREWOLF

    def test_agent_builds_prompt(self):
        role = Role(role_id=2, role_type=RoleType.SEER, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        system_prompt = agent.get_system_prompt()
        assert "预言家" in system_prompt

    def test_agent_get_tools_for_phase(self):
        role = Role(role_id=1, role_type=RoleType.WEREWOLF, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        tools = agent.get_tools_for_phase("night_wolf")
        tool_names = [t["name"] for t in tools]
        assert "kill" in tool_names

    def test_villager_no_night_tools(self):
        role = Role(role_id=4, role_type=RoleType.VILLAGER, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        tools = agent.get_tools_for_phase("night_wolf")
        assert len(tools) == 0

    def test_all_roles_can_vote(self):
        role = Role(role_id=4, role_type=RoleType.VILLAGER, is_player=False)
        agent = Agent(role=role, api_key="test-key")
        tools = agent.get_tools_for_phase("vote")
        tool_names = [t["name"] for t in tools]
        assert "vote" in tool_names


class TestPlayerAdapter:
    def test_player_adapter_creation(self):
        from werewolf.agents.player_adapter import PlayerAdapter
        role = Role(role_id=3, role_type=RoleType.SEER, is_player=True)
        adapter = PlayerAdapter(role=role)
        assert adapter.is_player is True

    def test_player_gets_same_tools(self):
        from werewolf.agents.player_adapter import PlayerAdapter
        role = Role(role_id=3, role_type=RoleType.SEER, is_player=True)
        adapter = PlayerAdapter(role=role)
        tools = adapter.get_tools_for_phase("night_seer")
        tool_names = [t["name"] for t in tools]
        assert "check" in tool_names
```

- [ ] **Step 2: 运行测试验证失败**

```bash
pytest tests/test_agent.py -v
```

Expected: FAIL - `ModuleNotFoundError`

- [ ] **Step 3: 实现Agent主类**

```python
# backend/werewolf/agents/agent.py
"""Agent主类"""

from dataclasses import dataclass
from typing import Any
from werewolf.game.roles import Role, RoleType
from werewolf.agents.prompt_builder import PromptBuilder
from werewolf.tools.registry import ToolRegistry
from werewolf.tools.kill import create_kill_tool
from werewolf.tools.check import create_check_tool
from werewolf.tools.vote import create_vote_tool
from werewolf.tools.suggest import create_suggest_tool


@dataclass
class Agent:
    """AI Agent"""

    role: Role
    api_key: str
    _prompt_builder: PromptBuilder = None
    _tool_registry: ToolRegistry = None
    _conversation_history: list[dict] = None

    def __post_init__(self):
        if self._prompt_builder is None:
            self._prompt_builder = PromptBuilder()
        if self._tool_registry is None:
            self._tool_registry = ToolRegistry()
            # 注册所有tools
            self._tool_registry.register("kill", create_kill_tool())
            self._tool_registry.register("check", create_check_tool())
            self._tool_registry.register("vote", create_vote_tool())
            self._tool_registry.register("suggest", create_suggest_tool())
        if self._conversation_history is None:
            self._conversation_history = []

    @property
    def role_id(self) -> str:
        return f"role_{self.role.role_id}"

    @property
    def role_type(self) -> RoleType:
        return self.role.role_type

    @property
    def is_alive(self) -> bool:
        return self.role.is_alive

    def get_system_prompt(self) -> str:
        """获取system prompt"""
        return self._prompt_builder.build_system_prompt(
            role_id=self.role_id,
            role_number=self.role.role_id,
            role_type=self.role.role_type
        )

    def get_tools_for_phase(self, phase: str) -> list[dict[str, Any]]:
        """获取当前阶段可用的tools（Claude SDK格式）"""
        return self._tool_registry.get_claude_tools_for_phase(
            self.role.role_type,
            phase
        )

    def build_message(
        self,
        phase: str,
        round_number: int,
        context: dict
    ) -> str:
        """构建本轮的user message"""
        return self._prompt_builder.build_user_message(
            phase=phase,
            round_number=round_number,
            context=context
        )

    def add_to_history(self, role: str, content: str) -> None:
        """添加对话历史"""
        self._conversation_history.append({"role": role, "content": content})

    def get_history(self) -> list[dict]:
        """获取对话历史"""
        return self._conversation_history.copy()

    def die(self) -> None:
        """标记角色死亡"""
        self.role.die()
```

- [ ] **Step 4: 实现PlayerAdapter**

```python
# backend/werewolf/agents/player_adapter.py
"""真人玩家适配器"""

from dataclasses import dataclass
from typing import Any
from werewolf.game.roles import Role, RoleType
from werewolf.agents.prompt_builder import PromptBuilder
from werewolf.tools.registry import ToolRegistry
from werewolf.tools.kill import create_kill_tool
from werewolf.tools.check import create_check_tool
from werewolf.tools.vote import create_vote_tool


@dataclass
class PlayerAdapter:
    """真人玩家适配器 - 与Agent接口一致"""

    role: Role
    _prompt_builder: PromptBuilder = None
    _tool_registry: ToolRegistry = None

    def __post_init__(self):
        if self._prompt_builder is None:
            self._prompt_builder = PromptBuilder()
        if self._tool_registry is None:
            self._tool_registry = ToolRegistry()
            self._tool_registry.register("kill", create_kill_tool())
            self._tool_registry.register("check", create_check_tool())
            self._tool_registry.register("vote", create_vote_tool())

    @property
    def role_id(self) -> str:
        return f"role_{self.role.role_id}"

    @property
    def role_type(self) -> RoleType:
        return self.role.role_type

    @property
    def is_player(self) -> bool:
        return self.role.is_player

    @property
    def is_alive(self) -> bool:
        return self.role.is_alive

    def get_system_prompt(self) -> str:
        """获取system prompt"""
        return self._prompt_builder.build_system_prompt(
            role_id=self.role_id,
            role_number=self.role.role_id,
            role_type=self.role.role_type
        )

    def get_tools_for_phase(self, phase: str) -> list[dict[str, Any]]:
        """获取当前阶段可用的tools"""
        return self._tool_registry.get_claude_tools_for_phase(
            self.role.role_type,
            phase
        )

    def build_message(
        self,
        phase: str,
        round_number: int,
        context: dict
    ) -> str:
        """构建本轮的user message"""
        return self._prompt_builder.build_user_message(
            phase=phase,
            round_number=round_number,
            context=context
        )

    def die(self) -> None:
        """标记角色死亡"""
        self.role.die()
```

- [ ] **Step 5: 运行测试验证通过**

```bash
pytest tests/test_agent.py -v
```

Expected: 所有测试 PASS

- [ ] **Step 6: 提交**

```bash
git add backend/werewolf/agents/ backend/tests/test_agent.py
git commit -m "feat: implement Agent and PlayerAdapter classes"
```

---

## Task 9: 游戏管理器 - 状态机

**Files:**
- Create: `backend/werewolf/gm/__init__.py`
- Create: `backend/werewolf/gm/state_machine.py`
- Create: `backend/tests/test_state_machine.py`

- [ ] **Step 1: 编写状态机测试**

```python
# backend/tests/test_game.py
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
        # 杀死两个狼人
        state.mark_dead(1)
        state.mark_dead(2)
        result = state.check_game_over()
        assert result["is_over"]
        assert result["winner"] == "good"

    def test_check_game_over_werewolves_dominate(self):
        state = GameState(player_count=6)
        state.role_assignments = {1: "WEREWOLF", 2: "WEREWOLF", 3: "SEER", 4: "VILLAGER", 5: "VILLAGER", 6: "VILLAGER"}
        # 杀死3个好人，剩下2狼1好人
        state.mark_dead(3)
        state.mark_dead(4)
        state.mark_dead(5)
        result = state.check_game_over()
        assert result["is_over"]
        assert result["winner"] == "wolf"
```

- [ ] **Step 2: 运行测试验证失败**

```bash
pytest tests/test_game.py::TestGameState -v
```

Expected: FAIL

- [ ] **Step 3: 实现状态机**

```python
# backend/werewolf/gm/__init__.py
"""游戏管理器模块"""
```

```python
# backend/werewolf/gm/state_machine.py
"""游戏状态机"""

from enum import Enum, auto
from dataclasses import dataclass, field


class Phase(Enum):
    """游戏阶段"""
    INIT = auto()
    NIGHT_WOLF = auto()           # 狼人夜
    NIGHT_WOLF_RESOLVE = auto()   # 狼人结算
    NIGHT_SEER = auto()           # 预言家夜
    DAWN = auto()                 # 天亮公告
    DISCUSSION = auto()           # 讨论
    VOTE = auto()                 # 投票
    VOTE_RESOLVE = auto()         # 投票结算
    GAME_OVER = auto()            # 游戏结束


# 阶段顺序
PHASE_ORDER = [
    Phase.INIT,
    Phase.NIGHT_WOLF,
    Phase.NIGHT_WOLF_RESOLVE,
    Phase.NIGHT_SEER,
    Phase.DAWN,
    Phase.DISCUSSION,
    Phase.VOTE,
    Phase.VOTE_RESOLVE,
]


@dataclass
class GameState:
    """游戏状态"""

    player_count: int
    current_phase: Phase = Phase.INIT
    phase_index: int = 0
    round_number: int = 0
    alive_role_ids: set[int] = field(default_factory=set)
    role_assignments: dict[int, str] = field(default_factory=dict)  # role_id -> role_type
    pending_kill: int | None = None
    votes: dict[int, int | None] = field(default_factory=dict)  # voter_id -> target_id

    def __post_init__(self):
        self.alive_role_ids = set(range(1, self.player_count + 1))

    def advance_phase(self) -> Phase:
        """推进到下一阶段"""
        if self.current_phase == Phase.GAME_OVER:
            return self.current_phase

        self.phase_index += 1

        if self.phase_index >= len(PHASE_ORDER):
            # 一轮结束，开始新一轮
            self.phase_index = 1  # 跳过INIT
            self.round_number += 1

        self.current_phase = PHASE_ORDER[self.phase_index]
        return self.current_phase

    def set_phase(self, phase: Phase) -> None:
        """直接设置阶段"""
        self.current_phase = phase
        if phase in PHASE_ORDER:
            self.phase_index = PHASE_ORDER.index(phase)

    def mark_dead(self, role_id: int) -> None:
        """标记角色死亡"""
        self.alive_role_ids.discard(role_id)

    def is_alive(self, role_id: int) -> bool:
        """检查角色是否存活"""
        return role_id in self.alive_role_ids

    def get_alive_werewolves(self) -> list[int]:
        """获取存活的狼人"""
        return [
            rid for rid in self.alive_role_ids
            if self.role_assignments.get(rid) == "WEREWOLF"
        ]

    def get_alive_good_roles(self) -> list[int]:
        """获取存活的好人"""
        return [
            rid for rid in self.alive_role_ids
            if self.role_assignments.get(rid) in ("SEER", "VILLAGER")
        ]

    def check_game_over(self) -> dict:
        """检查游戏是否结束"""
        alive_wolves = len(self.get_alive_werewolves())
        alive_good = len(self.get_alive_good_roles())

        # 狼全死 -> 好人胜
        if alive_wolves == 0:
            return {"is_over": True, "winner": "good", "reason": "所有狼人被消灭"}

        # 狼 >= 好人 -> 狼胜
        if alive_wolves >= alive_good:
            return {"is_over": True, "winner": "wolf", "reason": "狼人数量 >= 好人数量"}

        return {"is_over": False, "winner": None, "reason": None}

    def calculate_votes(self, is_player: callable) -> dict[int, float]:
        """计算投票结果（玩家票×1.5）"""
        results = {}
        for voter_id, target_id in self.votes.items():
            if target_id is None:
                continue  # 弃权
            weight = 1.5 if is_player(voter_id) else 1.0
            results[target_id] = results.get(target_id, 0) + weight
        return results
```

- [ ] **Step 4: 运行测试验证通过**

```bash
pytest tests/test_game.py::TestGameState -v
```

Expected: 所有测试 PASS

- [ ] **Step 5: 提交**

```bash
git add backend/werewolf/gm/ backend/tests/test_game.py
git commit -m "feat: implement game state machine"
```

---

## Task 10: 游戏主类 - 整合

**Files:**
- Create: `backend/werewolf/game/game.py`
- Create: `backend/main.py`

- [ ] **Step 1: 实现Game主类**

```python
# backend/werewolf/game/game.py
"""游戏主类"""

import random
from dataclasses import dataclass, field
from typing import Any
from werewolf.game.roles import Role, RoleType
from werewolf.memory.service import MemoryService
from werewolf.agents.agent import Agent
from werewolf.agents.player_adapter import PlayerAdapter
from werewolf.gm.state_machine import GameState, Phase


@dataclass
class Game:
    """游戏主类 - 整合所有组件"""

    player_count: int = 6
    state: GameState = None
    memory: MemoryService = None
    agents: dict[str, Agent] = field(default_factory=dict)
    player: PlayerAdapter = None
    role_assignments: dict[int, RoleType] = field(default_factory=dict)

    def __post_init__(self):
        self.state = GameState(player_count=self.player_count)
        self.memory = MemoryService(role_count=self.player_count)

    def initialize(
        self,
        player_role_id: int,
        player_role_type: RoleType,
        api_key: str
    ) -> dict[str, Any]:
        """初始化游戏"""
        # 分配职业
        roles = self._distribute_roles(player_role_id, player_role_type)

        # 创建agents
        for role_id, role_type in roles.items():
            is_player = (role_id == player_role_id)
            role = Role(role_id=role_id, role_type=role_type, is_player=is_player)
            self.state.role_assignments[role_id] = role_type.name

            if is_player:
                self.player = PlayerAdapter(role=role)
            else:
                agent = Agent(role=role, api_key=api_key)
                self.agents[f"role_{role_id}"] = agent

            # 写入私人记忆
            self.memory.record_role_assigned(f"role_{role_id}", role_type.name)

        # 写入公共记忆
        from werewolf.memory.service import MemoryType
        self.memory.record(
            MemoryType.PUBLIC,
            event="game_start",
            message="游戏开始"
        )

        return {
            "role_assignments": {k: v.name for k, v in roles.items()},
            "player_role": player_role_type.name
        }

    def _distribute_roles(
        self,
        player_role_id: int,
        player_role_type: RoleType
    ) -> dict[int, RoleType]:
        """分配职业"""
        # 6人局: 2狼 + 1预言 + 3平民
        role_pool = [
            RoleType.WEREWOLF, RoleType.WEREWOLF,
            RoleType.SEER,
            RoleType.VILLAGER, RoleType.VILLAGER, RoleType.VILLAGER
        ]

        # 移除玩家选择的职业
        role_pool.remove(player_role_type)

        # 随机打乱剩余职业
        random.shuffle(role_pool)

        # 分配
        assignments = {player_role_id: player_role_type}
        remaining_ids = [i for i in range(1, 7) if i != player_role_id]

        for role_id, role_type in zip(remaining_ids, role_pool):
            assignments[role_id] = role_type

        self.role_assignments = assignments
        return assignments

    def get_player_role_number(self) -> int:
        """获取玩家角色编号"""
        if self.player:
            return self.player.role.role_id
        return None

    def is_player(self, role_id: int) -> bool:
        """检查是否为玩家"""
        return self.player and self.player.role.role_id == role_id

    def check_player_alive(self) -> bool:
        """检查玩家是否存活"""
        if self.player:
            return self.player.is_alive
        return False
```

- [ ] **Step 2: 创建入口文件**

```python
# backend/main.py
"""AI狼人杀入口"""

from werewolf.game.game import Game
from werewolf.game.roles import RoleType


def main():
    """主入口"""
    print("=" * 50)
    print("🐺 AI狼人杀游戏")
    print("=" * 50)

    # 选择职业（简化版，后续接前端）
    print("\n请选择你的职业:")
    print("1. 狼人 - 夜晚击杀，伪装好人")
    print("2. 预言家 - 夜晚查验身份")
    print("3. 平民 - 靠推理找出狼人")

    choice = input("\n输入选项 (1/2/3): ").strip()
    role_map = {"1": RoleType.WEREWOLF, "2": RoleType.SEER, "3": RoleType.VILLAGER}
    player_role = role_map.get(choice, RoleType.VILLAGER)

    # 假设玩家是3号
    player_role_id = 3

    # 初始化游戏
    game = Game(player_count=6)
    api_key = input("\n请输入 Anthropic API Key: ").strip()

    result = game.initialize(
        player_role_id=player_role_id,
        player_role_type=player_role,
        api_key=api_key
    )

    print(f"\n你是 {player_role_id}号，职业是: {result['player_role']}")
    print("职业分配完成，游戏即将开始...")

    # TODO: 进入主循环（后续实现）
    print("\n[游戏逻辑待实现]")


if __name__ == "__main__":
    main()
```

- [ ] **Step 3: 测试初始化**

```bash
cd backend
python main.py
```

Expected: 能正常初始化并显示职业分配

- [ ] **Step 4: 提交**

```bash
git add backend/werewolf/game/game.py backend/main.py
git commit -m "feat: implement Game class and main entry"
```

---

## 总结

以上计划完成后，你将拥有：

1. **记忆库系统** - 完整的私人/公共记忆管理
2. **Tool系统** - 4个tool（kill/check/vote/suggest）+ 权限系统
3. **Agent系统** - AI Agent和Player适配器
4. **游戏状态机** - 完整的阶段流转和胜负判定
5. **Game主类** - 整合所有组件

下一步是实现各阶段的具体逻辑（狼人夜、预言家夜、讨论、投票等），这将涉及Claude API调用。
