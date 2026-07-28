import random
import sys
from typing import List, Optional, Tuple

try:
    import pygame
except ImportError:  # pragma: no cover - environment dependent
    pygame = None


ROWS = 6
COLS = 7
CELL_SIZE = 90
MARGIN = 80
BOARD_TOP = 150
WINDOW_WIDTH = 900
WINDOW_HEIGHT = 760

BLACK = (20, 20, 20)
WHITE = (245, 245, 245)
RED = (220, 30, 50)
YELLOW = (255, 208, 0)
BLUE = (20, 70, 140)
GREEN = (40, 180, 80)
GREY = (70, 70, 70)
LIGHT_GREY = (140, 140, 140)


class ConnectFourGame:
    def __init__(self, rows: int = ROWS, cols: int = COLS) -> None:
        self.rows = rows
        self.cols = cols
        self.board = [[0 for _ in range(cols)] for _ in range(rows)]
        self.current_player = 1
        self.winner: Optional[int] = None
        self.game_over = False
        self.last_move: Optional[Tuple[int, int]] = None
        self.mode = "local"
        self.difficulty = 4

    def reset(self) -> None:
        self.board = [[0 for _ in range(self.cols)] for _ in range(self.rows)]
        self.current_player = 1
        self.winner = None
        self.game_over = False
        self.last_move = None

    def drop_piece(self, col: int, player: Optional[int] = None) -> int:
        if self.game_over:
            raise ValueError("Game is already over")
        if not 0 <= col < self.cols:
            raise ValueError("Invalid column")

        player_to_place = self.current_player if player is None else player
        for row in range(self.rows - 1, -1, -1):
            if self.board[row][col] == 0:
                self.board[row][col] = player_to_place
                self.last_move = (row, col)
                self._resolve_state(player_to_place)
                return row

        raise ValueError("Column is full")

    def _resolve_state(self, player: int) -> None:
        if self._has_won(player):
            self.winner = player
            self.game_over = True
            return

        if self.is_full():
            self.game_over = True
            return

        self.current_player = 3 - player

    def is_full(self) -> bool:
        return all(cell != 0 for row in self.board for cell in row)

    def _has_won(self, player: int) -> bool:
        directions = [(1, 0), (0, 1), (1, 1), (1, -1)]
        for row in range(self.rows):
            for col in range(self.cols):
                if self.board[row][col] != player:
                    continue
                for dr, dc in directions:
                    if self._count_direction(row, col, dr, dc, player) >= 4:
                        return True
        return False

    def check_winner(self) -> Optional[int]:
        for row in range(self.rows):
            for col in range(self.cols):
                player = self.board[row][col]
                if player == 0:
                    continue
                for dr, dc in [(1, 0), (0, 1), (1, 1), (1, -1)]:
                    if self._count_direction(row, col, dr, dc, player) >= 4:
                        return player
        return None

    def _count_direction(self, row: int, col: int, dr: int, dc: int, player: int) -> int:
        count = 1
        for step in range(1, 4):
            new_row = row + dr * step
            new_col = col + dc * step
            if 0 <= new_row < self.rows and 0 <= new_col < self.cols and self.board[new_row][new_col] == player:
                count += 1
            else:
                break
        return count

    def get_valid_moves(self) -> List[int]:
        return [col for col in range(self.cols) if self.board[0][col] == 0]

    def get_best_move(self, depth: Optional[int] = None) -> int:
        depth = self.difficulty if depth is None else depth
        moves = self.get_valid_moves()
        if not moves:
            raise ValueError("No valid moves")

        for move in moves:
            child = self._simulate_move(move)
            if child.check_winner() == 2:
                return move

        for move in moves:
            child = self._simulate_move(move)
            if child.check_winner() == 1:
                return move

        ordered_moves = sorted(moves, key=lambda col: abs(col - 3))
        best_score = -10**9
        best_move = ordered_moves[0]
        for move in ordered_moves:
            child = self._simulate_move(move)
            score = self._minimax(child, max(1, depth - 1), False, 2)
            if score > best_score:
                best_score = score
                best_move = move
        return best_move

    def _simulate_move(self, col: int) -> "ConnectFourGame":
        game = ConnectFourGame(self.rows, self.cols)
        game.board = [row[:] for row in self.board]
        game.current_player = self.current_player
        game.winner = self.winner
        game.game_over = self.game_over
        game.mode = self.mode
        game.difficulty = self.difficulty
        game.drop_piece(col)
        return game

    def _minimax(self, game: "ConnectFourGame", depth: int, maximizing: bool, ai_player: int) -> int:
        if depth == 0 or game.game_over:
            return self._evaluate_board(game, ai_player)

        moves = game.get_valid_moves()
        if not moves:
            return 0

        if maximizing:
            value = -10**9
            for move in moves:
                child = game._simulate_move(move)
                value = max(value, self._minimax(child, depth - 1, False, ai_player))
            return value

        value = 10**9
        for move in moves:
            child = game._simulate_move(move)
            value = min(value, self._minimax(child, depth - 1, True, ai_player))
        return value

    def _evaluate_board(self, game: "ConnectFourGame", ai_player: int) -> int:
        score = 0
        center_column = [game.board[row][3] for row in range(game.rows)]
        score += center_column.count(ai_player) * 6
        score -= center_column.count(3 - ai_player) * 6

        for row in range(game.rows):
            for col in range(game.cols - 3):
                score += self._score_window([game.board[row][col + offset] for offset in range(4)], ai_player)

        for row in range(game.rows - 3):
            for col in range(game.cols):
                score += self._score_window([game.board[row + offset][col] for offset in range(4)], ai_player)

        for row in range(game.rows - 3):
            for col in range(game.cols - 3):
                score += self._score_window([game.board[row + offset][col + offset] for offset in range(4)], ai_player)

        for row in range(3, game.rows):
            for col in range(game.cols - 3):
                score += self._score_window([game.board[row - offset][col + offset] for offset in range(4)], ai_player)

        return score

    def _score_window(self, window: List[int], ai_player: int) -> int:
        player = ai_player
        opponent = 3 - ai_player
        player_count = window.count(player)
        opponent_count = window.count(opponent)
        empty_count = window.count(0)

        if player_count > 0 and opponent_count > 0:
            return 0
        if player_count == 4:
            return 100000
        if player_count == 3 and empty_count == 1:
            return 100
        if player_count == 2 and empty_count == 2:
            return 10
        if opponent_count == 3 and empty_count == 1:
            return -120
        if opponent_count == 2 and empty_count == 2:
            return -12
        return 0


def get_board_rect(window_width: int = WINDOW_WIDTH, window_height: int = WINDOW_HEIGHT, rows: int = ROWS, cols: int = COLS, cell_size: int = CELL_SIZE, top_offset: int = BOARD_TOP) -> Tuple[int, int, int, int]:
    board_width = cols * cell_size
    board_height = rows * cell_size
    left = (window_width - board_width) // 2
    top = max(120, min(top_offset, window_height - board_height - 70))
    return left, top, board_width, board_height


def draw_button(surface, rect, label: str, active: bool = False) -> None:
    color = GREEN if active else GREY
    pygame.draw.rect(surface, color, rect, border_radius=12)
    pygame.draw.rect(surface, WHITE, rect, 2, border_radius=12)
    font = pygame.font.SysFont("arial", 24)
    text = font.render(label, True, WHITE)
    surface.blit(text, text.get_rect(center=rect.center))


def draw_menu(screen, selected_mode: str, difficulty: int) -> None:
    screen.fill(BLACK)
    title_font = pygame.font.SysFont("arial", 48, bold=True)
    subtitle_font = pygame.font.SysFont("arial", 24)

    title = title_font.render("Connect 4", True, WHITE)
    screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 80)))

    subtitle = subtitle_font.render("Choose a game mode", True, LIGHT_GREY)
    screen.blit(subtitle, subtitle.get_rect(center=(WINDOW_WIDTH // 2, 140)))

    local_rect = pygame.Rect((WINDOW_WIDTH // 2) - 250, 220, 220, 70)
    ai_rect = pygame.Rect((WINDOW_WIDTH // 2) + 30, 220, 220, 70)
    draw_button(screen, local_rect, "Local Match", selected_mode == "local")
    draw_button(screen, ai_rect, "Play vs AI", selected_mode == "ai")

    difficulty_title = subtitle_font.render("AI Difficulty", True, WHITE)
    screen.blit(difficulty_title, difficulty_title.get_rect(center=(WINDOW_WIDTH // 2, 330)))

    buttons = [
        (pygame.Rect(120, 370, 180, 70), "Easy", 2),
        (pygame.Rect(360, 370, 180, 70), "Medium", 4),
        (pygame.Rect(600, 370, 180, 70), "Hard", 6),
    ]
    for rect, label, depth in buttons:
        draw_button(screen, rect, label, difficulty == depth)

    start_rect = pygame.Rect((WINDOW_WIDTH // 2) - 150, 520, 300, 80)
    draw_button(screen, start_rect, "Start Game", True)


def draw_board(screen, game: ConnectFourGame) -> None:
    screen.fill(BLACK)
    title_font = pygame.font.SysFont("arial", 34, bold=True)
    label_font = pygame.font.SysFont("arial", 22)

    title = title_font.render("Connect 4", True, WHITE)
    screen.blit(title, title.get_rect(center=(WINDOW_WIDTH // 2, 40)))

    instruction = label_font.render("Click a column or press 1-7", True, LIGHT_GREY)
    screen.blit(instruction, instruction.get_rect(center=(WINDOW_WIDTH // 2, 85)))

    if game.winner is not None:
        status_text = f"Player {game.winner} wins!"
    elif game.game_over:
        status_text = "It's a draw!"
    else:
        status_text = f"Current turn: Player {game.current_player}"
    status = label_font.render(status_text, True, WHITE)
    screen.blit(status, status.get_rect(center=(WINDOW_WIDTH // 2, 120)))

    board_rect = pygame.Rect(*get_board_rect())
    pygame.draw.rect(screen, BLUE, board_rect, border_radius=18)

    for row in range(ROWS):
        for col in range(COLS):
            center_x = board_rect.left + col * CELL_SIZE + CELL_SIZE // 2
            center_y = board_rect.top + row * CELL_SIZE + CELL_SIZE // 2
            pygame.draw.circle(screen, BLACK, (center_x, center_y), 36)
            if game.board[row][col] == 1:
                pygame.draw.circle(screen, RED, (center_x, center_y), 32)
            elif game.board[row][col] == 2:
                pygame.draw.circle(screen, YELLOW, (center_x, center_y), 32)

    if game.winner is not None or game.game_over:
        back_rect = pygame.Rect((WINDOW_WIDTH // 2) - 90, WINDOW_HEIGHT - 80, 180, 44)
        draw_button(screen, back_rect, "Main Menu", False)


def run() -> None:
    if pygame is None:
        raise RuntimeError("pygame is required to run this game. Install it with: pip install pygame")

    pygame.init()
    pygame.display.set_caption("Connect 4")
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    clock = pygame.time.Clock()

    game = ConnectFourGame()
    selected_mode = "local"
    difficulty = 4
    screen_state = "menu"
    ai_ready_at = 0

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if screen_state == "menu":
                if event.type == pygame.MOUSEBUTTONDOWN:
                    pos = event.pos
                    if pygame.Rect(220, 220, 220, 60).collidepoint(pos):
                        selected_mode = "local"
                    elif pygame.Rect(460, 220, 220, 60).collidepoint(pos):
                        selected_mode = "ai"
                    elif pygame.Rect(140, 370, 180, 60).collidepoint(pos):
                        difficulty = 2
                    elif pygame.Rect(360, 370, 180, 60).collidepoint(pos):
                        difficulty = 4
                    elif pygame.Rect(580, 370, 180, 60).collidepoint(pos):
                        difficulty = 6
                    elif pygame.Rect(300, 520, 300, 70).collidepoint(pos):
                        game.reset()
                        game.mode = selected_mode
                        game.difficulty = difficulty
                        if selected_mode == "ai":
                            game.current_player = 1
                        screen_state = "game"
                        ai_ready_at = 0
                continue

            if event.type == pygame.MOUSEBUTTONDOWN:
                pos = event.pos
                if game.winner is not None or game.game_over:
                    back_rect = pygame.Rect((WINDOW_WIDTH // 2) - 90, WINDOW_HEIGHT - 80, 180, 44)
                    if back_rect.collidepoint(pos):
                        game.reset()
                        screen_state = "menu"
                        ai_ready_at = 0
                    continue

                if not game.game_over:
                    board_rect = pygame.Rect(*get_board_rect())
                    if board_rect.collidepoint(pos):
                        col = (pos[0] - board_rect.left) // CELL_SIZE
                        try:
                            game.drop_piece(col)
                            if game.mode == "ai" and not game.game_over and game.current_player == 2:
                                ai_ready_at = pygame.time.get_ticks() + 700
                        except ValueError:
                            pass

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    screen_state = "menu"
                elif event.key == pygame.K_RETURN and game.game_over:
                    screen_state = "menu"
                elif event.key in range(pygame.K_1, pygame.K_8) and not game.game_over:
                    col = event.key - pygame.K_1
                    try:
                        game.drop_piece(col)
                        if game.mode == "ai" and not game.game_over and game.current_player == 2:
                            ai_ready_at = pygame.time.get_ticks() + 700
                    except ValueError:
                        pass

        if screen_state == "menu":
            draw_menu(screen, selected_mode, difficulty)
        else:
            draw_board(screen, game)
            if game.mode == "ai" and not game.game_over and game.current_player == 2 and pygame.time.get_ticks() >= ai_ready_at:
                move = game.get_best_move(depth=game.difficulty)
                game.drop_piece(move)
                ai_ready_at = 0

        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    run()
