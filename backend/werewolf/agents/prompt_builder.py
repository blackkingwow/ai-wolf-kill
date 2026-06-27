"""提示词构建器"""

from werewolf.game.roles import RoleType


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

## 重要规则
- **绝对不能投票给你的狼人同伴**（同伴编号会在下面告诉你）
- 投票时只能投非狼人角色
- 发言时要帮同伴打掩护，但不要表现得太明显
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

PHASE_INSTRUCTIONS = {
    "night_wolf": "现在是**狼人夜**。请使用 `kill` tool 选择今晚要击杀的目标。",
    "night_seer": "现在是**预言家夜**。请使用 `check` tool 选择要查验的目标。",
    "discussion": """现在是**讨论阶段**。轮到你发言。

## 发言要求
- **简短自然**：30-60字，像真人聊天一样说话
- **不要自我介绍**：不要说"我是X号"、"X号发言"之类的话
- **不要格式化**：不要用列表、不用分点、不用"首先其次最后"
- **要有态度**：表达你的怀疑或辩护，可以说"我觉得X号有问题"、"别投我我是好人"
- **狼人也必须发言**：你是狼人时更要积极伪装，不能沉默

直接输出你的发言内容，不要加任何前缀或解释。""",
    "vote": """现在是**投票阶段**。请使用 `vote` tool 投票。

## 投票规则
- 投给你认为最可能是狼人的角色
- **如果你是狼人，绝对不能投给你的同伴**（同伴编号已在系统提示中告诉你）
- 可以投null表示弃权
- 不要犹豫，直接投票"""
}

PROHIBITED_RULES = """
## 禁区规则（必须遵守）
- 禁止假装知道其他角色的私人记忆
- 禁止假装知道狼人夜的目标选择（除非你是狼人）
- 禁止假装知道预言家的查验结果（除非你是预言家且选择公开）
- 只能基于公共记忆中的发言和投票记录进行推理
- 禁止引用"系统"、"后台"或任何游戏外信息来论证你的判断
- 不要因为别人"说话像人"或"说话像AI"就投票，只看逻辑和发言内容
"""


class PromptBuilder:
    """Agent提示词构建器"""

    def build_system_prompt(self, role_id: str, role_number: int, role_type: RoleType, partner_id: int | None = None) -> str:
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
        if role_type == RoleType.WEREWOLF and partner_id is not None:
            parts.append(f"**你的狼人同伴是 {partner_id}号。**")
        parts.append(PROHIBITED_RULES)
        return "\n".join(parts)

    def build_user_message(self, phase: str, round_number: int, context: dict, additional_info: str = "") -> str:
        parts = [
            "## 当前状态",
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
