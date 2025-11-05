import pygame
from random import random, choice
from sys import exit

# Game configuration
GRID_SIZE = 4
TILE_SIZE = 110
TILE_PADDING = 15
BOARD_PADDING = 20
BACKGROUND_COLOR = (187, 173, 160)
EMPTY_TILE_COLOR = (205, 193, 180)
FONT_NAME = None
FPS = 60
WIN_TILE = 2048


COLORS = {
	2: (238, 228, 218),
	4: (237, 224, 200),
	8: (242, 177, 121),
	16: (245, 149, 99),
	32: (246, 124, 95),
	64: (246, 94, 59),
	128: (237, 207, 114),
	256: (237, 204, 97),
	512: (237, 200, 80),
	1024: (237, 197, 63),
	2048: (237, 194, 46),
}


def init_grid():
	grid = [[0] * GRID_SIZE for _ in range(GRID_SIZE)]
	add_random_tile(grid)
	add_random_tile(grid)
	return grid


def add_random_tile(grid):
	empty = [(r, c) for r in range(GRID_SIZE) for c in range(GRID_SIZE) if grid[r][c] == 0]
	if not empty:
		return False
	r, c = choice(empty)
	grid[r][c] = 4 if random() < 0.1 else 2
	return True


def transpose(grid):
	return [list(row) for row in zip(*grid)]


def reverse(grid):
	return [list(reversed(row)) for row in grid]


def compress(row):
	"""Move non-zeroes left, preserving order."""
	new = [v for v in row if v != 0]
	new += [0] * (len(row) - len(new))
	return new


def merge(row):
	"""Merge a compressed row to the left and return new row and score gained."""
	score = 0
	for i in range(len(row) - 1):
		if row[i] != 0 and row[i] == row[i + 1]:
			row[i] *= 2
			row[i + 1] = 0
			score += row[i]
	return row, score


def move_left(grid):
	moved = False
	score = 0
	new_grid = []
	for row in grid:
		compressed = compress(row)
		merged, s = merge(compressed)
		final = compress(merged)
		new_grid.append(final)
		if final != row:
			moved = True
		score += s
	return new_grid, moved, score


def move_right(grid):
	rev = reverse(grid)
	new, moved, score = move_left(rev)
	return reverse(new), moved, score


def move_up(grid):
	trans = transpose(grid)
	new, moved, score = move_left(trans)
	return transpose(new), moved, score


def move_down(grid):
	trans = transpose(grid)
	new, moved, score = move_right(trans)
	return transpose(new), moved, score


def can_move(grid):
	# If any empty, can move
	for r in range(GRID_SIZE):
		for c in range(GRID_SIZE):
			if grid[r][c] == 0:
				return True
	# If any adjacent equal
	for r in range(GRID_SIZE):
		for c in range(GRID_SIZE - 1):
			if grid[r][c] == grid[r][c + 1]:
				return True
	for c in range(GRID_SIZE):
		for r in range(GRID_SIZE - 1):
			if grid[r][c] == grid[r + 1][c]:
				return True
	return False


def draw_board(screen, font, grid, score, hide_cells=None):
	"""Draw board. hide_cells is an optional set of (r,c) tuples that will not be
	drawn (used while animated tiles are overlayed)."""
	if hide_cells is None:
		hide_cells = set()
	screen.fill(BACKGROUND_COLOR)
	board_size = GRID_SIZE * TILE_SIZE + (GRID_SIZE + 1) * TILE_PADDING
	left = BOARD_PADDING
	top = BOARD_PADDING

	# Draw tiles
	for r in range(GRID_SIZE):
		for c in range(GRID_SIZE):
			if (r, c) in hide_cells:
				# leave background tile empty here so animated tile can be drawn
				val = 0
			else:
				val = grid[r][c]
			rect_x = left + c * (TILE_SIZE + TILE_PADDING)
			rect_y = top + r * (TILE_SIZE + TILE_PADDING)
			rect = pygame.Rect(rect_x, rect_y, TILE_SIZE, TILE_SIZE)

			color = COLORS.get(val, EMPTY_TILE_COLOR) if val != 0 else EMPTY_TILE_COLOR
			pygame.draw.rect(screen, color, rect, border_radius=6)

			if val != 0:
				text_color = (119, 110, 101) if val <= 4 else (255, 255, 255)
				txt = font.render(str(val), True, text_color)
				txt_rect = txt.get_rect(center=rect.center)
				screen.blit(txt, txt_rect)

	# Score
	score_surf = font.render(f"Score: {score}", True, (255, 255, 255))
	screen.blit(score_surf, (left, top + GRID_SIZE * (TILE_SIZE + TILE_PADDING) + 10))


# --- Animation helpers -------------------------------------------------
def cell_center(r, c):
	"""Return pixel center (x, y) for a cell (row r, col c)."""
	left = BOARD_PADDING
	top = BOARD_PADDING
	rect_x = left + c * (TILE_SIZE + TILE_PADDING)
	rect_y = top + r * (TILE_SIZE + TILE_PADDING)
	center = (rect_x + TILE_SIZE // 2, rect_y + TILE_SIZE // 2)
	return center


def lerp(a, b, t):
	return a + (b - a) * t


def ease_out_quad(t):
	# ease-out quadratic
	return 1 - (1 - t) * (1 - t)


class AnimatedTile:
	def __init__(self, value, start_cell, end_cell, duration=0.12):
		self.value = value
		self.start_cell = start_cell
		self.end_cell = end_cell
		self.start_pos = cell_center(*start_cell)
		self.end_pos = cell_center(*end_cell)
		self.duration = duration
		self.time = 0.0
		self.finished = False

	def update(self, dt):
		if self.finished:
			return
		self.time += dt
		if self.time >= self.duration:
			self.time = self.duration
			self.finished = True

	def current_pos(self):
		t = self.time / self.duration if self.duration > 0 else 1.0
		e = ease_out_quad(t)
		x = lerp(self.start_pos[0], self.end_pos[0], e)
		y = lerp(self.start_pos[1], self.end_pos[1], e)
		return (int(x), int(y))



def main():
	pygame.init()
	pygame.display.set_caption('2048.py')

	total_width = GRID_SIZE * TILE_SIZE + (GRID_SIZE + 1) * TILE_PADDING + BOARD_PADDING * 2
	total_height = GRID_SIZE * TILE_SIZE + (GRID_SIZE + 1) * TILE_PADDING + BOARD_PADDING * 2 + 60
	screen = pygame.display.set_mode((total_width, total_height))
	clock = pygame.time.Clock()

	base_font = pygame.font.SysFont(FONT_NAME, 28)
	large_font = pygame.font.SysFont(FONT_NAME, 48, bold=True)

	grid = init_grid()
	score = 0
	game_over = False
	won = False

	while True:
		moved = False
		gained = 0

		for event in pygame.event.get():
			if event.type == pygame.QUIT:
				pygame.quit()
				exit()
			if event.type == pygame.KEYDOWN:
				if event.key == pygame.K_r:
					grid = init_grid()
					score = 0
					game_over = False
					won = False
				elif event.key == pygame.K_ESCAPE:
					pygame.quit()
					exit()
				elif not game_over:
					if event.key in (pygame.K_LEFT, pygame.K_a):
						grid, moved, gained = move_left(grid)
					elif event.key in (pygame.K_RIGHT, pygame.K_d):
						grid, moved, gained = move_right(grid)
					elif event.key in (pygame.K_UP, pygame.K_w):
						grid, moved, gained = move_up(grid)
					elif event.key in (pygame.K_DOWN, pygame.K_s):
						grid, moved, gained = move_down(grid)

		if moved:
			score += gained
			add_random_tile(grid)

		# Check win
		for row in grid:
			if any(val >= WIN_TILE for val in row):
				won = True

		# Check game over
		if not can_move(grid):
			game_over = True

		draw_board(screen, large_font, grid, score)

		# win/loss messages
		if won:
			s = large_font.render('You win! R to restart', True, (255, 255, 255))
			screen.blit(s, (20, total_height - 50))
		elif game_over:
			s = large_font.render('Game Over! R to restart', True, (255, 255, 255))
			screen.blit(s, (20, total_height - 50))


		pygame.display.flip()
		clock.tick(FPS)


if __name__ == '__main__':
	main()
