"""FastAPI后端服务"""

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
import asyncio
import threading

from werewolf.game.game import Game
from werewolf.game.roles import RoleType

app = FastAPI(title="AI狼人杀")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# 全局游戏实例
game: Optional[Game] = None
pending_action: Optional[dict] = None
action_result: Optional[any] = None
action_event = threading.Event()


class InitRequest(BaseModel):
    api_key: str
    player_role: str  # WEREWOLF, SEER, VILLAGER
    player_id: int | None = None  # None = 随机分配


class ActionRequest(BaseModel):
    action_type: str
    target_id: Optional[int] = None
    content: Optional[str] = None


class GameResponse(BaseModel):
    phase: str
    round_number: int
    alive_roles: list[int]
    player_role: Optional[str]
    player_id: Optional[int]
    role_assignments: dict[int, str]
    memory_context: dict
    pending_action: Optional[dict] = None


def player_action_callback(action_type: str, data: dict) -> any:
    """玩家操作回调 - 等待前端输入"""
    global pending_action, action_result
    pending_action = {"type": action_type, "data": data}
    action_event.clear()
    action_event.wait(timeout=300)  # 等待5分钟
    pending_action = None
    return action_result


@app.get("/", response_class=HTMLResponse)
async def root():
    """返回前端页面"""
    return FileResponse("static/index.html")


@app.post("/api/init")
async def init_game(req: InitRequest):
    """初始化游戏"""
    global game
    import random

    role_map = {
        "WEREWOLF": RoleType.WEREWOLF,
        "SEER": RoleType.SEER,
        "VILLAGER": RoleType.VILLAGER
    }
    role_type = role_map.get(req.player_role, RoleType.VILLAGER)

    # 随机分配玩家编号
    player_id = req.player_id if req.player_id else random.randint(1, 6)

    game = Game(player_count=6)
    game.player_action_callback = player_action_callback

    result = game.initialize(
        player_role_id=player_id,
        player_role_type=role_type,
        api_key=req.api_key
    )

    return {
        "success": True,
        "player_role": result["player_role"],
        "player_id": player_id,
        "role_assignments": result["role_assignments"]
    }


@app.get("/api/state")
async def get_state():
    """获取游戏状态"""
    if not game:
        raise HTTPException(status_code=400, detail="游戏未初始化")

    player_id = game.get_player_role_number()
    context = game.memory.get_context(f"role_{player_id}") if player_id else {"private": [], "public": []}

    # 获取狼人同伴信息
    wolf_partners = []
    if game.player and game.player.role_type == RoleType.WEREWOLF:
        for rid in game.state.alive_role_ids:
            if rid != player_id and game.state.role_assignments.get(rid) == "WEREWOLF":
                wolf_partners.append(rid)

    return {
        "phase": game.state.current_phase.name,
        "round_number": game.state.round_number,
        "alive_roles": list(game.state.alive_role_ids),
        "player_role": game.player.role_type.name if game.player else None,
        "player_id": player_id,
        "role_assignments": game.state.role_assignments,
        "memory_context": context,
        "pending_action": pending_action,
        "wolf_partners": wolf_partners
    }


@app.post("/api/action")
async def submit_action(req: ActionRequest):
    """提交玩家操作"""
    global action_result

    if not pending_action:
        raise HTTPException(status_code=400, detail="没有待处理的操作")

    action_type = pending_action["type"]

    if action_type == "wolf_night":
        action_result = req.target_id
    elif action_type == "seer_night":
        action_result = req.target_id
    elif action_type == "discussion":
        action_result = req.content
    elif action_type == "vote":
        action_result = req.target_id
    else:
        action_result = None

    action_event.set()
    return {"success": True}


@app.post("/api/run")
async def run_game():
    """运行游戏（在后台线程）"""
    if not game:
        raise HTTPException(status_code=400, detail="游戏未初始化")

    # 在新线程中运行游戏
    def run():
        try:
            result = game.run()
        except Exception as e:
            print(f"Game error: {e}")

    thread = threading.Thread(target=run)
    thread.daemon = True
    thread.start()

    return {"success": True, "message": "游戏已开始"}


@app.get("/api/log")
async def get_log():
    """获取游戏日志"""
    if not game:
        return []
    return game.get_game_log()


# 挂载静态文件
app.mount("/static", StaticFiles(directory="static"), name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
