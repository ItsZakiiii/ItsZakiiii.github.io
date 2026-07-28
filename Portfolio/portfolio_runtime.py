import io
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from typing import Dict, Optional

import pyautogui
import pygetwindow as gw
from flask import Flask, Response, jsonify, request
from PIL import Image

BASE_DIR = Path(__file__).resolve().parent
GAMES: Dict[str, Dict[str, str]] = {
    "connect4": {
        "title": "Connect 4",
        "script": str((BASE_DIR / "portfolio_games" / "connect4.py").resolve()),
        "label": "Connect 4",
    },
    "colorsimulator": {
        "title": "Color Simulator - Bouncing Circles",
        "script": str((BASE_DIR / "portfolio_games" / "color_simulator.py").resolve()),
        "label": "Color Simulator",
    },
}

app = Flask(__name__)
PROCESSES: Dict[str, subprocess.Popen] = {}
START_LOCK = threading.Lock()


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return response


def normalize_key(key: str) -> str:
    mapping = {
        "ArrowUp": "up",
        "ArrowDown": "down",
        "ArrowLeft": "left",
        "ArrowRight": "right",
        "Enter": "enter",
        "Escape": "esc",
        " ": "space",
    }
    return mapping.get(key, key)


def find_window(game_key: str):
    title = GAMES[game_key]["title"]
    windows = gw.getWindowsWithTitle(title)
    if windows:
        return windows[0]
    return None


def ensure_game_running(game_key: str):
    with START_LOCK:
        proc = PROCESSES.get(game_key)
        if proc is not None and proc.poll() is None:
            return proc

        spec = GAMES[game_key]
        creationflags = subprocess.CREATE_NEW_CONSOLE if os.name == "nt" else 0
        proc = subprocess.Popen(
            [sys.executable, spec["script"]],
            cwd=str(Path(spec["script"]).parent),
            creationflags=creationflags,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
        )
        PROCESSES[game_key] = proc
        time.sleep(1.5)
        return proc


@app.get("/health")
def health():
    return jsonify({"status": "ok", "games": list(GAMES.keys())})


@app.route("/start/<game_key>", methods=["GET", "POST", "OPTIONS"])
def start_game(game_key: str):
    if request.method == "OPTIONS":
        return "", 200
    if game_key not in GAMES:
        return jsonify({"error": "unknown game"}), 404
    ensure_game_running(game_key)
    return jsonify({"status": "started", "game": game_key})


@app.get("/screenshot/<game_key>")
def screenshot(game_key: str):
    if game_key not in GAMES:
        return jsonify({"error": "unknown game"}), 404

    ensure_game_running(game_key)
    window = find_window(game_key)
    if window is None:
        return Response(b"", status=404, mimetype="image/png")

    left = max(0, int(window.left))
    top = max(0, int(window.top))
    width = max(200, int(window.width))
    height = max(200, int(window.height))

    try:
        image = pyautogui.screenshot(region=(left, top, width, height))
    except Exception:
        return Response(b"", status=500, mimetype="image/png")

    image_bytes = io.BytesIO()
    image.save(image_bytes, format="PNG")
    image_bytes.seek(0)
    return Response(image_bytes.getvalue(), mimetype="image/png")


@app.post("/control/<game_key>")
def control_game(game_key: str):
    if game_key not in GAMES:
        return jsonify({"error": "unknown game"}), 404

    ensure_game_running(game_key)
    data = request.get_json(silent=True) or {}
    action = data.get("type")

    if action == "click":
        window = find_window(game_key)
        if window is None:
            return jsonify({"status": "no-window"})
        rel_x = float(data.get("x", 0))
        rel_y = float(data.get("y", 0))
        abs_x = int(window.left + rel_x * max(1, window.width))
        abs_y = int(window.top + rel_y * max(1, window.height))
        pyautogui.click(abs_x, abs_y)
        return jsonify({"status": "clicked"})

    if action == "key":
        key = normalize_key(str(data.get("key", "")))
        key_action = data.get("action", "press")
        if key_action == "down":
            pyautogui.keyDown(key)
        elif key_action == "up":
            pyautogui.keyUp(key)
        else:
            pyautogui.press(key)
        return jsonify({"status": "key"})

    return jsonify({"status": "ignored"})


@app.get("/live/<game_key>")
def live_page(game_key: str):
    if game_key not in GAMES:
        return "Unknown game", 404

    label = GAMES[game_key]["label"]
    return f"""
<!DOCTYPE html>
<html lang=\"en\">
<head>
  <meta charset=\"UTF-8\" />
  <meta name=\"viewport\" content=\"width=device-width, initial-scale=1.0\" />
  <title>{label} Runtime</title>
  <style>
    body {{ margin:0; font-family:Arial,sans-serif; background:#0f172a; color:#f8fafc; display:flex; justify-content:center; align-items:center; min-height:100vh; padding:16px; }}
    .shell {{ width:min(100%, 900px); background:#111827; border:1px solid #334155; border-radius:16px; padding:16px; box-shadow:0 10px 30px rgba(0,0,0,.35); }}
    .header {{ display:flex; justify-content:space-between; align-items:center; gap:10px; margin-bottom:12px; }}
    .header h2 {{ margin:0; color:#ff004f; font-size:1.15rem; }}
    .header button {{ border:none; border-radius:999px; padding:8px 12px; background:#ff004f; color:white; cursor:pointer; font-weight:700; }}
    .frame-wrap {{ position:relative; border-radius:12px; overflow:hidden; background:#020617; border:1px solid #475569; }}
    img {{ display:block; width:100%; height:auto; cursor:crosshair; }}
    .hint {{ margin-top:10px; font-size:0.95rem; color:#cbd5e1; }}
  </style>
</head>
<body>
  <div class=\"shell\">
    <div class=\"header\">
      <h2>{label}</h2>
      <button id=\"startBtn\">Launch Game</button>
    </div>
    <div class=\"frame-wrap\">
      <img id=\"stream\" alt=\"{label} window\" />
    </div>
    <div class=\"hint\">Click inside the image to interact with the running game window. Keyboard input is forwarded to the game as well.</div>
  </div>

  <script>
    const gameKey = '{game_key}';
    const stream = document.getElementById('stream');
    const startBtn = document.getElementById('startBtn');

    function refreshFrame() {{
      stream.src = `/screenshot/${{gameKey}}?t=${{Date.now()}}`;
    }}

    async function startGame() {{
      await fetch(`/start/${{gameKey}}`, {{ method: 'POST' }});
      refreshFrame();
    }}

    stream.addEventListener('click', async (event) => {{
      const rect = stream.getBoundingClientRect();
      const x = (event.clientX - rect.left) / rect.width;
      const y = (event.clientY - rect.top) / rect.height;
      await fetch(`/control/${{gameKey}}`, {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ type: 'click', x, y }})
      }});
      refreshFrame();
    }});

    window.addEventListener('keydown', async (event) => {{
      event.preventDefault();
      await fetch(`/control/${{gameKey}}`, {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ type: 'key', action: 'down', key: event.key }})
      }});
    }});

    window.addEventListener('keyup', async (event) => {{
      event.preventDefault();
      await fetch(`/control/${{gameKey}}`, {{
        method: 'POST',
        headers: {{ 'Content-Type': 'application/json' }},
        body: JSON.stringify({{ type: 'key', action: 'up', key: event.key }})
      }});
    }});

    startBtn.addEventListener('click', startGame);
    startGame();
    setInterval(refreshFrame, 300);
  </script>
</body>
</html>
"""


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=False)
