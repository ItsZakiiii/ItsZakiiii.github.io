import random
import time
import tkinter as tk
import math

WIDTH = 800
HEIGHT = 800
PLAYER_SIZE = 30
PLAYER_COLOR = "#ffffff"
PLAYER_SPEED = 8
high_score = 0

class Ball:
    def __init__(self, canvas, x, y, vx, vy, radius, color):
        self.canvas = canvas
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.radius = radius
        self.color = color
        self.id = canvas.create_oval(
            x - radius,
            y - radius,
            x + radius,
            y + radius,
            fill=color,
            outline=""
        )

    def move(self):
        self.x += self.vx
        self.y += self.vy
        self.canvas.move(self.id, self.vx, self.vy)

    def bounce_wall(self):
        if self.x - self.radius <= 0 and self.vx < 0:
            self.vx = -self.vx
        if self.x + self.radius >= WIDTH and self.vx > 0:
            self.vx = -self.vx
        if self.y - self.radius <= 0 and self.vy < 0:
            self.vy = -self.vy
        if self.y + self.radius >= HEIGHT and self.vy > 0:
            self.vy = -self.vy

    def overlaps(self, other):
        dx = self.x - other.x
        dy = self.y - other.y
        distance_sq = dx * dx + dy * dy
        min_dist = self.radius + other.radius
        return distance_sq < min_dist * min_dist

    def collide(self, other):
        dx = other.x - self.x
        dy = other.y - self.y
        distance = math.hypot(dx, dy)
        if distance == 0:
            return

        overlap = self.radius + other.radius - distance
        if overlap <= 0:
            return

        nx = dx / distance
        ny = dy / distance

        self.x -= nx * overlap / 2
        self.y -= ny * overlap / 2
        other.x += nx * overlap / 2
        other.y += ny * overlap / 2
        self.canvas.coords(
            self.id,
            self.x - self.radius,
            self.y - self.radius,
            self.x + self.radius,
            self.y + self.radius,
        )
        self.canvas.coords(
            other.id,
            other.x - other.radius,
            other.y - other.radius,
            other.x + other.radius,
            other.y + other.radius,
        )

        tx = -ny
        ty = nx

        dp_tan_self = self.vx * tx + self.vy * ty
        dp_tan_other = other.vx * tx + other.vy * ty

        dp_norm_self = self.vx * nx + self.vy * ny
        dp_norm_other = other.vx * nx + other.vy * ny

        m1 = self.radius ** 2
        m2 = other.radius ** 2

        momentum_self = (dp_norm_self * (m1 - m2) + 2 * m2 * dp_norm_other) / (m1 + m2)
        momentum_other = (dp_norm_other * (m2 - m1) + 2 * m1 * dp_norm_self) / (m1 + m2)

        self.vx = tx * dp_tan_self + nx * momentum_self
        self.vy = ty * dp_tan_self + ny * momentum_self
        other.vx = tx * dp_tan_other + nx * momentum_other
        other.vy = ty * dp_tan_other + ny * momentum_other


def random_color():
    return "#%02x%02x%02x" % (
        random.randint(50, 255),
        random.randint(50, 255),
        random.randint(50, 255),
    )


def create_balls(canvas, num_circles, min_radius, max_radius, max_speed, exclude_center=None):
    balls = []
    attempts = 0
    while len(balls) < num_circles and attempts < 5000:
        radius = random.randint(min_radius, max_radius)
        x = random.randint(radius, WIDTH - radius)
        y = random.randint(radius, HEIGHT - radius)
        vx = random.uniform(-max_speed, max_speed)
        vy = random.uniform(-max_speed, max_speed)

        if abs(vx) < 1:
            vx = math.copysign(1, vx or 1)
        if abs(vy) < 1:
            vy = math.copysign(1, vy or 1)

        if exclude_center is not None:
            center_x, center_y, exclude_radius = exclude_center
            distance = math.hypot(x - center_x, y - center_y)
            if distance < exclude_radius + radius:
                attempts += 1
                continue

        new_ball = Ball(canvas, x, y, vx, vy, radius, random_color())
        overlap = any(new_ball.overlaps(existing) for existing in balls)
        if not overlap:
            balls.append(new_ball)
        else:
            canvas.delete(new_ball.id)
        attempts += 1

    return balls


def player_collides_with_ball(player, ball):
    size = player["size"] if isinstance(player, dict) else player.size
    x = player["x"] if isinstance(player, dict) else player.x
    y = player["y"] if isinstance(player, dict) else player.y
    half = size / 2
    closest_x = max(x - half, min(ball.x, x + half))
    closest_y = max(y - half, min(ball.y, y + half))
    dx = ball.x - closest_x
    dy = ball.y - closest_y
    return dx * dx + dy * dy < ball.radius * ball.radius


def reset_to_title(root):
    for widget in list(root.winfo_children()):
        widget.destroy()
    show_title_screen(root)


def animate(canvas, balls, player, game_state):
    if game_state["game_over"]:
        return

    for ball in balls:
        ball.move()
        ball.bounce_wall()

    for i in range(len(balls)):
        for j in range(i + 1, len(balls)):
            if balls[i].overlaps(balls[j]):
                balls[i].collide(balls[j])

    if any(player_collides_with_ball(player, ball) for ball in balls):
        game_state["game_over"] = True
        game_state["end_time"] = time.time()
        game_state["score"] = int(game_state["end_time"] - game_state["start_time"])
        if game_state["score"] > game_state["high_score"]:
            game_state["high_score"] = game_state["score"]
        global high_score
        high_score = game_state["high_score"]
        canvas.create_text(
            WIDTH / 2,
            HEIGHT / 2,
            text=f"Game Over\nScore: {game_state['score']}\nHigh Score: {game_state['high_score']}",
            font=("Helvetica", 26, "bold"),
            fill="#ffffff",
            justify="center"
        )
        game_state["root"].after(1500, lambda: reset_to_title(game_state["root"]))
        return

    game_state["update_player"]()
    elapsed = int(time.time() - game_state["start_time"])
    game_state["score"] = elapsed
    game_state["timer_text"].config(text=f"Time: {elapsed}s")
    game_state["high_score_text"].config(text=f"High Score: {game_state['high_score']}s")

    canvas.after(16, lambda: animate(canvas, balls, player, game_state))


def start_simulation(root, config):
    config_frame = root.nametowidget("config_frame")
    config_frame.destroy()

    canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="#111111")
    canvas.pack()

    balls = create_balls(
        canvas,
        int(config["num_balls"].get()),
        int(config["min_size"].get()),
        int(config["max_size"].get()),
        int(config["speed"].get()),
        exclude_center=(WIDTH / 2, HEIGHT / 2, PLAYER_SIZE * 3),
    )

    player = {
        "x": WIDTH / 2,
        "y": HEIGHT / 2,
        "size": PLAYER_SIZE,
        "id": canvas.create_rectangle(
            WIDTH / 2 - PLAYER_SIZE / 2,
            HEIGHT / 2 - PLAYER_SIZE / 2,
            WIDTH / 2 + PLAYER_SIZE / 2,
            HEIGHT / 2 + PLAYER_SIZE / 2,
            fill=PLAYER_COLOR,
            outline="",
        ),
    }

    global high_score
    game_state = {
        "root": root,
        "start_time": time.time(),
        "end_time": None,
        "score": 0,
        "high_score": high_score,
        "game_over": False,
        "timer_text": tk.Label(root, text="Time: 0s", font=("Helvetica", 14), fg="#ffffff", bg="#111111"),
        "high_score_text": tk.Label(root, text=f"High Score: {high_score}s", font=("Helvetica", 14), fg="#ffffff", bg="#111111"),
    }

    status_frame = tk.Frame(root, bg="#111111")
    status_frame.pack(fill="x")
    game_state["timer_text"].pack(side="left", padx=12, pady=8)
    game_state["high_score_text"].pack(side="left", padx=12, pady=8)

    key_state = {
        "w": False,
        "a": False,
        "s": False,
        "d": False,
    }

    def move_player(dx, dy):
        if game_state["game_over"]:
            return
        new_x = player["x"] + dx
        new_y = player["y"] + dy
        half = player["size"] / 2
        new_x = max(half, min(WIDTH - half, new_x))
        new_y = max(half, min(HEIGHT - half, new_y))
        canvas.move(player["id"], new_x - player["x"], new_y - player["y"])
        player["x"] = new_x
        player["y"] = new_y

    def on_key_press(event):
        key = event.keysym.lower()
        if key in key_state:
            key_state[key] = True

    def on_key_release(event):
        key = event.keysym.lower()
        if key in key_state:
            key_state[key] = False

    def update_player_from_keys():
        if game_state["game_over"]:
            return
        dx = 0
        dy = 0
        if key_state["w"]:
            dy -= PLAYER_SPEED
        if key_state["s"]:
            dy += PLAYER_SPEED
        if key_state["a"]:
            dx -= PLAYER_SPEED
        if key_state["d"]:
            dx += PLAYER_SPEED
        if dx != 0 or dy != 0:
            move_player(dx, dy)

    root.bind("<KeyPress>", on_key_press)
    root.bind("<KeyRelease>", on_key_release)
    root.focus_set()

    game_state["update_player"] = update_player_from_keys
    animate(canvas, balls, player, game_state)


def show_title_screen(root):
    frame = tk.Frame(root, name="config_frame", padx=24, pady=24, bg="#222222")
    frame.pack(fill="both", expand=True)

    title_label = tk.Label(
        frame,
        text="Color Simulator",
        font=("Helvetica", 28, "bold"),
        fg="#ffffff",
        bg="#222222",
    )
    title_label.pack(pady=(0, 20))

    controls = {
        "num_balls": {
            "label": "Number of balls",
            "from_": 5,
            "to": 60,
            "default": 20,
        },
        "speed": {
            "label": "Ball speed",
            "from_": 1,
            "to": 12,
            "default": 4,
        },
        "min_size": {
            "label": "Minimum ball size",
            "from_": 5,
            "to": 40,
            "default": 15,
        },
        "max_size": {
            "label": "Maximum ball size",
            "from_": 10,
            "to": 80,
            "default": 35,
        },
    }

    config_vars = {}

    for key, values in controls.items():
        row = tk.Frame(frame, bg="#222222")
        row.pack(fill="x", pady=8)

        label = tk.Label(
            row,
            text=values["label"],
            font=("Helvetica", 12),
            fg="#ffffff",
            bg="#222222",
            width=18,
            anchor="w",
        )
        label.pack(side="left")

        variable = tk.IntVar(value=values["default"])
        scale = tk.Scale(
            row,
            variable=variable,
            from_=values["from_"],
            to=values["to"],
            orient="horizontal",
            length=320,
            bg="#222222",
            fg="#ffffff",
            troughcolor="#444444",
            highlightthickness=0,
            sliderlength=20,
        )
        scale.pack(side="right", padx=(10, 0))
        config_vars[key] = variable

    warning_label = tk.Label(
        frame,
        text="Max size should be larger than min size.",
        font=("Helvetica", 10),
        fg="#ffcc00",
        bg="#222222",
    )
    warning_label.pack(pady=(10, 0))

    def on_start():
        min_size = config_vars["min_size"].get()
        max_size = config_vars["max_size"].get()
        if min_size >= max_size:
            warning_label.config(text="Minimum size must be smaller than maximum size.")
            return
        start_simulation(root, config_vars)

    start_button = tk.Button(
        frame,
        text="Start Simulation",
        command=on_start,
        font=("Helvetica", 14, "bold"),
        bg="#5cb85c",
        fg="#ffffff",
        activebackground="#4cae4c",
        padx=20,
        pady=10,
        relief="flat",
    )
    start_button.pack(pady=(20, 0))

    subtitle = tk.Label(
        frame,
        text="Choose ball count, speed, and size range before launching.",
        font=("Helvetica", 10),
        fg="#cccccc",
        bg="#222222",
    )
    subtitle.pack(pady=(10, 0))

    return config_vars


def main():
    root = tk.Tk()
    root.title("Color Simulator - Bouncing Circles")
    root.resizable(False, False)

    show_title_screen(root)

    root.mainloop()


if __name__ == "__main__":
    main()
