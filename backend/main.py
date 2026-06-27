"""AI狼人杀入口"""

from werewolf.game.game import Game
from werewolf.game.roles import RoleType


def main():
    print("=" * 50)
    print("🐺 AI狼人杀游戏")
    print("=" * 50)

    print("\n请选择你的职业:")
    print("1. 狼人 - 夜晚击杀，伪装好人")
    print("2. 预言家 - 夜晚查验身份")
    print("3. 平民 - 靠推理找出狼人")

    choice = input("\n输入选项 (1/2/3): ").strip()
    role_map = {"1": RoleType.WEREWOLF, "2": RoleType.SEER, "3": RoleType.VILLAGER}
    player_role = role_map.get(choice, RoleType.VILLAGER)

    player_role_id = 3

    game = Game(player_count=6)
    api_key = input("\n请输入 Anthropic API Key: ").strip()

    result = game.initialize(
        player_role_id=player_role_id,
        player_role_type=player_role,
        api_key=api_key
    )

    print(f"\n你是 {player_role_id}号，职业是: {result['player_role']}")
    print("职业分配完成，游戏即将开始...")

    print("\n[游戏逻辑待实现]")


if __name__ == "__main__":
    main()
