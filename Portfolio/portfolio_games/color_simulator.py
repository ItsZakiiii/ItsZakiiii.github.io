import runpy
from pathlib import Path

GAME_PATH = Path(__file__).resolve().with_name("color_simulator_game.py")

if not GAME_PATH.exists():
    raise FileNotFoundError(f"Could not find the Color Simulator game at {GAME_PATH}")

runpy.run_path(str(GAME_PATH), run_name="__main__")
