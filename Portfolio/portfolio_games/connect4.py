import runpy
from pathlib import Path

GAME_PATH = Path(__file__).resolve().with_name("connect4_game.py")

if not GAME_PATH.exists():
    raise FileNotFoundError(f"Could not find the Connect 4 game at {GAME_PATH}")

runpy.run_path(str(GAME_PATH), run_name="__main__")
