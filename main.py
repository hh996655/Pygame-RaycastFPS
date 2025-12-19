import pygame
import math
import sys
import random

# Game constants
WIDTH = 800
HEIGHT = 600
FPS = 60
TILE_SIZE = 64
FOV = math.pi / 3
HALF_FOV = FOV / 2
NUM_RAYS = 320
MAX_DEPTH = 800
DELTA_ANGLE = FOV / NUM_RAYS
SCALE = WIDTH // NUM_RAYS
PLAYER_SPEED = 3
ROT_SPEED = 0.005  # Increased for better responsiveness
GUN_DAMAGE = 25
SHOTGUN_DAMAGE = 15

# Color definitions
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
GRAY = (128, 128, 128)
LIGHT_GRAY = (200, 200, 200)
DARK_GRAY = (64, 64, 64)
RED = (255, 0, 0)
GREEN = (0, 255, 0)
BLUE = (0, 0, 255)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
MAGENTA = (255, 0, 255)
BROWN = (139, 69, 19)
ORANGE = (255, 165, 0)

class Player:
    def __init__(self, x, y, angle):
        self.x = x
        self.y = y
        self.angle = angle
        self.speed = PLAYER_SPEED
        self.rot_speed = ROT_SPEED
        self.health = 100
        self.score = 0
        self.current_weapon = 0
        self.weapons = ['Pistol', 'Shotgun']
        self.shot_cooldown = 0

    def move(self, keys, world_map):
        cos_a = math.cos(self.angle)
        sin_a = math.sin(self.angle)

        # Calculate movement vectors
        if keys[pygame.K_w]:
            dx = self.speed * cos_a
            dy = self.speed * sin_a
        elif keys[pygame.K_s]:
            dx = -self.speed * cos_a
            dy = -self.speed * sin_a
        else:
            dx, dy = 0, 0

        # Side movement
        if keys[pygame.K_a]:
            dx += self.speed * sin_a
            dy -= self.speed * cos_a
        if keys[pygame.K_d]:
            dx -= self.speed * sin_a
            dy += self.speed * cos_a

        # Apply collision detection
        new_x = self.x + dx
        new_y = self.y + dy

        if world_map[int(new_x // TILE_SIZE)][int(self.y // TILE_SIZE)] == 0:
            self.x = new_x
        if world_map[int(self.x // TILE_SIZE)][int(new_y // TILE_SIZE)] == 0:
            self.y = new_y

    def rotate(self, mouse_dx):
        self.angle += mouse_dx * self.rot_speed
        # Normalize angle
        while self.angle > math.pi * 2:
            self.angle -= math.pi * 2
        while self.angle < 0:
            self.angle += math.pi * 2

    def shoot(self):
        if self.shot_cooldown == 0:
            self.shot_cooldown = 20 if self.current_weapon == 0 else 30
            return True
        return False

    def update(self):
        if self.shot_cooldown > 0:
            self.shot_cooldown -= 1

class Enemy:
    def __init__(self, x, y, type):
        self.x = x
        self.y = y
        self.angle = 0
        self.type = type  # 0: 巡逻兵, 1: 追击兵
        self.health = 100
        self.speed = 1.5 if type == 0 else 2.5
        self.vision_range = 400
        self.shot_cooldown = 0
        self.patrol_points = []
        self.current_point = 0
        self.patrol_timer = 0
        self.color = RED if type == 0 else ORANGE

    def update(self, player, world_map):
        if self.health <= 0:
            return

        dx = player.x - self.x
        dy = player.y - self.y
        distance = math.hypot(dx, dy)
        self.angle = math.atan2(dy, dx)

        if self.shot_cooldown > 0:
            self.shot_cooldown -= 1

        if self.type == 0:  # 巡逻兵
            if not self.patrol_points:
                # Generate patrol points around starting position
                cx, cy = self.x, self.y
                self.patrol_points = [
                    (cx + random.randint(-150, 150), cy + random.randint(-150, 150)),
                    (cx + random.randint(-150, 150), cy + random.randint(-150, 150)),
                    (cx + random.randint(-150, 150), cy + random.randint(-150, 150)),
                    (cx + random.randint(-150, 150), cy + random.randint(-150, 150))
                ]

            target_x, target_y = self.patrol_points[self.current_point]
            pat_dx = target_x - self.x
            pat_dy = target_y - self.y
            pat_dist = math.hypot(pat_dx, pat_dy)

            if pat_dist < 20:
                self.current_point = (self.current_point + 1) % len(self.patrol_points)
                self.patrol_timer = 60

            if self.patrol_timer > 0:
                self.patrol_timer -= 1
            else:
                move_x = pat_dx / pat_dist * self.speed if pat_dist > 0 else 0
                move_y = pat_dy / pat_dist * self.speed if pat_dist > 0 else 0

                # Collision detection
                if world_map[int((self.x + move_x) // TILE_SIZE)][int(self.y // TILE_SIZE)] == 0:
                    self.x += move_x
                if world_map[int(self.x // TILE_SIZE)][int((self.y + move_y) // TILE_SIZE)] == 0:
                    self.y += move_y

        elif self.type == 1:  # 追击兵
            if distance < self.vision_range:
                move_x = dx / distance * self.speed
                move_y = dy / distance * self.speed

                # Collision detection
                if world_map[int((self.x + move_x) // TILE_SIZE)][int(self.y // TILE_SIZE)] == 0:
                    self.x += move_x
                if world_map[int(self.x // TILE_SIZE)][int((self.y + move_y) // TILE_SIZE)] == 0:
                    self.y += move_y

    def shoot(self):
        if self.shot_cooldown == 0:
            self.shot_cooldown = 60
            return True
        return False

class Map:
    def __init__(self, level=0):
        self.level = level
        self.world_map = self.generate_map()
        self.exit_pos = self.find_exit()

    def generate_map(self):
        if self.level == 0:
            return [
                [1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 0, 1, 1, 0, 0, 0, 0, 1],
                [1, 0, 0, 1, 0, 0, 0, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 1, 1, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
            ]
        elif self.level == 1:
            return [
                [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1],
                [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1]
            ]
        elif self.level == 2:
            return [
                [1, 1, 1, 1, 1, 1, 1, 1],
                [1, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 1, 1, 1, 1, 0, 1],
                [1, 0, 1, 0, 0, 1, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 1],
                [1, 0, 1, 0, 0, 1, 0, 1],
                [1, 0, 0, 0, 0, 0, 0, 1],
                [1, 1, 1, 1, 1, 1, 1, 1]
            ]

    def find_exit(self):
        return (len(self.world_map[0]) - 2) * TILE_SIZE + TILE_SIZE // 2, \
               (len(self.world_map) - 2) * TILE_SIZE + TILE_SIZE // 2

class Raycaster:
    def __init__(self, world_map):
        self.world_map = world_map

    def cast_ray(self, x, y, angle):
        sin_a = math.sin(angle)
        cos_a = math.cos(angle)
        for depth in range(0, MAX_DEPTH, 1):
            target_x = x + depth * cos_a
            target_y = y + depth * sin_a
            tile_x = int(target_x // TILE_SIZE)
            tile_y = int(target_y // TILE_SIZE)

            if tile_x < 0 or tile_x >= len(self.world_map[0]) or tile_y < 0 or tile_y >= len(self.world_map):
                return depth, 0
            if self.world_map[tile_y][tile_x] == 1:
                return depth, 1
        return MAX_DEPTH, 0

class Game:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Raycast FPS")
        self.clock = pygame.time.Clock()

        # Mouse settings
        pygame.mouse.set_visible(False)

        self.current_level = 0
        self.map = Map(self.current_level)
        self.player = Player(TILE_SIZE + 32, TILE_SIZE + 32, 0)
        self.enemies = self.spawn_enemies()
        self.raycaster = Raycaster(self.map.world_map)
        self.game_state = "playing"  # playing, won, lost
        self.flash = 0

    def spawn_enemies(self):
        enemies = []
        num_enemies = 3 + self.current_level * 2
        for _ in range(num_enemies):
            while True:
                x = random.randint(1, len(self.map.world_map[0]) - 2) * TILE_SIZE + TILE_SIZE // 2
                y = random.randint(1, len(self.map.world_map) - 2) * TILE_SIZE + TILE_SIZE // 2
                # Ensure enemies don't spawn too close to player
                if math.hypot(x - self.player.x, y - self.player.y) > 200:
                    break
            type = random.randint(0, 1)
            enemies.append(Enemy(x, y, type))
        return enemies

    def draw_wall(self, x, height, wall_type):
        # Draw vertical wall slice with color and texture
        color = BROWN if wall_type == 1 else GRAY

        # Draw main wall rectangle
        start_y = HEIGHT // 2 - height // 2
        pygame.draw.rect(self.screen, color, (x, start_y, SCALE, height))

        # Add texture effect with lines
        for i in range(0, height, 10):
            line_color = DARK_GRAY if (i // 10) % 2 == 0 else LIGHT_GRAY
            pygame.draw.line(self.screen, line_color,
                            (x, start_y + i),
                            (x + SCALE - 1, start_y + i), 1)

    def draw_floor_and_ceiling(self):
        # Ceiling with gradient
        for y in range(0, HEIGHT // 2):
            alpha = 255 - (y * 2) // (HEIGHT // 2)
            color = (DARK_GRAY[0], DARK_GRAY[1], DARK_GRAY[2], alpha)
            pygame.draw.line(self.screen, DARK_GRAY, (0, y), (WIDTH, y))

        # Floor with checkerboard pattern
        floor_height = HEIGHT // 2
        for y in range(0, floor_height, 20):
            for x in range(0, WIDTH, 20):
                if (x // 20 + y // 20) % 2 == 0:
                    pygame.draw.rect(self.screen, GRAY,
                                    (x, floor_height + y, 20, 20))
                else:
                    pygame.draw.rect(self.screen, LIGHT_GRAY,
                                    (x, floor_height + y, 20, 20))

    def draw_minimap(self, player_x, player_y, player_angle):
        # Draw 2D minimap in corner
        minimap_size = 200
        mini_scale = minimap_size // len(self.map.world_map)

        # Map background
        pygame.draw.rect(self.screen, BLACK, (10, 10, minimap_size + 4, minimap_size + 4))
        pygame.draw.rect(self.screen, LIGHT_GRAY, (12, 12, minimap_size, minimap_size))

        # Draw walls on minimap
        for y in range(len(self.map.world_map)):
            for x in range(len(self.map.world_map[0])):
                if self.map.world_map[y][x] == 1:
                    pygame.draw.rect(self.screen, BROWN,
                                    (12 + x * mini_scale, 12 + y * mini_scale,
                                     mini_scale - 1, mini_scale - 1))

        # Draw player position and direction
        player_mini_x = 12 + int(player_x / TILE_SIZE * mini_scale)
        player_mini_y = 12 + int(player_y / TILE_SIZE * mini_scale)
        pygame.draw.circle(self.screen, GREEN, (player_mini_x, player_mini_y), 4)

        # Draw player line of sight
        sight_x = player_mini_x + math.cos(player_angle) * 15
        sight_y = player_mini_y + math.sin(player_angle) * 15
        pygame.draw.line(self.screen, YELLOW,
                        (player_mini_x, player_mini_y), (sight_x, sight_y), 2)

        # Draw enemies on minimap
        for enemy in self.enemies:
            if enemy.health > 0:
                enemy_mini_x = 12 + int(enemy.x / TILE_SIZE * mini_scale)
                enemy_mini_y = 12 + int(enemy.y / TILE_SIZE * mini_scale)
                pygame.draw.circle(self.screen, enemy.color,
                                  (enemy_mini_x, enemy_mini_y), 3)

        # Draw exit on minimap
        exit_x, exit_y = self.map.exit_pos
        exit_mini_x = 12 + int(exit_x / TILE_SIZE * mini_scale)
        exit_mini_y = 12 + int(exit_y / TILE_SIZE * mini_scale)
        pygame.draw.circle(self.screen, CYAN, (exit_mini_x, exit_mini_y), 4)

    def draw_ui(self):
        font = pygame.font.SysFont('arial', 20)

        # Health bar
        health_bar_width = 200
        health_percent = max(0, self.player.health / 100)
        pygame.draw.rect(self.screen, BLACK, (10, HEIGHT - 80, health_bar_width + 2, 22))
        pygame.draw.rect(self.screen, RED, (11, HEIGHT - 79, health_bar_width, 20))
        pygame.draw.rect(self.screen, GREEN, (11, HEIGHT - 79, health_bar_width * health_percent, 20))

        health_text = font.render(f"HEALTH: {self.player.health}", True, WHITE)
        self.screen.blit(health_text, (15, HEIGHT - 78))

        # Score
        score_text = font.render(f"SCORE: {self.player.score}", True, WHITE)
        self.screen.blit(score_text, (WIDTH - 150, 10))

        # Current weapon
        weapon_text = font.render(f"WEAPON: {self.player.weapons[self.player.current_weapon]}", True, WHITE)
        self.screen.blit(weapon_text, (WIDTH - 250, HEIGHT - 80))

        # Current level
        level_text = font.render(f"LEVEL: {self.current_level + 1}", True, WHITE)
        self.screen.blit(level_text, (WIDTH // 2 - 40, 10))

    def draw_crosshair(self):
        # Draw center dot
        pygame.draw.circle(self.screen, WHITE, (WIDTH // 2, HEIGHT // 2), 3)

        # Draw crosshair lines
        crosshair_size = 15
        crosshair_thickness = 2

        # Horizontal line
        pygame.draw.line(self.screen, WHITE,
                        (WIDTH // 2 - crosshair_size, HEIGHT // 2),
                        (WIDTH // 2 + crosshair_size, HEIGHT // 2),
                        crosshair_thickness)

        # Vertical line
        pygame.draw.line(self.screen, WHITE,
                        (WIDTH // 2, HEIGHT // 2 - crosshair_size),
                        (WIDTH // 2, HEIGHT // 2 + crosshair_size),
                        crosshair_thickness)

    def check_visibility(self, x1, y1, x2, y2):
        # Check if line of sight is clear using raycasting
        dx = x2 - x1
        dy = y2 - y1
        steps = max(abs(dx), abs(dy))

        if steps == 0:
            return False

        x_step = dx / steps
        y_step = dy / steps

        current_x, current_y = x1, y1

        for _ in range(int(steps)):
            current_x += x_step
            current_y += y_step

            tile_x = int(current_x // TILE_SIZE)
            tile_y = int(current_y // TILE_SIZE)

            if tile_x < 0 or tile_x >= len(self.map.world_map[0]) or \
               tile_y < 0 or tile_y >= len(self.map.world_map):
                return False
            if self.map.world_map[tile_y][tile_x] == 1:
                return False

        return True

    def handle_input(self):
        keys = pygame.key.get_pressed()
        mouse_dx, mouse_dy = 0, 0

        # Handle mouse movement events
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_r:
                    self.__init__()
                if event.key == pygame.K_1:
                    self.player.current_weapon = 0
                if event.key == pygame.K_2:
                    self.player.current_weapon = 1
            if event.type == pygame.MOUSEMOTION:
                # Get mouse movement delta
                mouse_dx, mouse_dy = event.rel
                self.player.angle += mouse_dx * self.player.rot_speed
                # Normalize angle
                while self.player.angle > math.pi * 2:
                    self.player.angle -= math.pi * 2
                while self.player.angle < 0:
                    self.player.angle += math.pi * 2

        # Update player movement
        if self.game_state == "playing":
            self.player.move(keys, self.map.world_map)

            # Shooting with space, left ctrl or mouse click
            mouse_buttons = pygame.mouse.get_pressed()
            if keys[pygame.K_SPACE] or mouse_buttons[0]:
                if self.player.shoot():
                    self.flash = 5
                    self.handle_shooting()

    def handle_shooting(self):
        # Handle weapon firing logic
        for enemy in self.enemies:
            if enemy.health <= 0:
                continue

            dx = enemy.x - self.player.x
            dy = enemy.y - self.player.y
            distance = math.hypot(dx, dy)
            angle = math.atan2(dy, dx)

            # Calculate angle difference
            angle_diff = abs(angle - self.player.angle)
            if angle_diff > math.pi:
                angle_diff = 2 * math.pi - angle_diff

            # Check visibility
            visible = self.check_visibility(self.player.x, self.player.y, enemy.x, enemy.y)

            if visible:
                if self.player.current_weapon == 0:  # Pistol
                    if angle_diff < 0.15:
                        enemy.health -= GUN_DAMAGE
                        if enemy.health <= 0:
                            self.player.score += 100
                elif self.player.current_weapon == 1:  # Shotgun
                    if angle_diff < 0.4:
                        enemy.health -= SHOTGUN_DAMAGE
                        if enemy.health <= 0:
                            self.player.score += 100

    def update(self):
        if self.game_state == "playing":
            self.player.update()

            # Update all enemies
            for enemy in self.enemies:
                enemy.update(self.player, self.map.world_map)

                # Enemy shooting logic
                dx = self.player.x - enemy.x
                dy = self.player.y - enemy.y
                distance = math.hypot(dx, dy)
                visible = self.check_visibility(enemy.x, enemy.y, self.player.x, self.player.y)

                if visible and distance < enemy.vision_range:
                    if enemy.shoot():
                        self.player.health -= 10

            # Check game over conditions
            if self.player.health <= 0:
                self.game_state = "lost"

            # Check exit condition
            exit_x, exit_y = self.map.exit_pos
            if math.hypot(self.player.x - exit_x, self.player.y - exit_y) < 50:
                self.current_level += 1
                if self.current_level >= 3:
                    self.game_state = "won"
                else:
                    self.next_level()

            # Update muzzle flash
            if self.flash > 0:
                self.flash -= 1

    def next_level(self):
        # Load next level
        self.map = Map(self.current_level)
        self.player = Player(TILE_SIZE + 32, TILE_SIZE + 32, 0)
        self.enemies = self.spawn_enemies()
        self.raycaster = Raycaster(self.map.world_map)

    def render(self):
        # Clear screen
        self.screen.fill(BLACK)

        # Render background and walls
        self.draw_floor_and_ceiling()
        self.render_walls()

        # Render minimap and UI
        self.draw_minimap(self.player.x, self.player.y, self.player.angle)
        self.draw_ui()

        # Draw crosshair
        self.draw_crosshair()

        # Muzzle flash effect
        if self.flash > 0:
            pygame.draw.rect(self.screen, YELLOW,
                            (WIDTH // 2 - 8, HEIGHT // 2 - 8, 16, 16))

        # Game over or victory screens
        self.draw_game_states()

        # Update display
        pygame.display.flip()

    def render_walls(self):
        # Render 3D walls using raycasting
        for ray in range(NUM_RAYS):
            angle = self.player.angle - HALF_FOV + ray * DELTA_ANGLE
            depth, wall_type = self.raycaster.cast_ray(self.player.x, self.player.y, angle)

            # Fix fisheye effect
            corrected_depth = depth * math.cos(angle - self.player.angle)

            # Calculate wall height
            wall_height = int((TILE_SIZE / (corrected_depth + 0.0001)) * 277)

            self.draw_wall(ray * SCALE, wall_height, wall_type)

    def draw_game_states(self):
        if self.game_state == "won":
            font_large = pygame.font.SysFont('arial', 60)
            font_small = pygame.font.SysFont('arial', 30)

            text = font_large.render("VICTORY!", True, YELLOW)
            self.screen.blit(text, (WIDTH // 2 - 150, HEIGHT // 2 - 50))

            score_text = font_small.render(f"FINAL SCORE: {self.player.score}", True, WHITE)
            self.screen.blit(score_text, (WIDTH // 2 - 120, HEIGHT // 2 + 30))

            restart_text = font_small.render("Press R to play again!", True, WHITE)
            self.screen.blit(restart_text, (WIDTH // 2 - 140, HEIGHT // 2 + 70))

        elif self.game_state == "lost":
            font_large = pygame.font.SysFont('arial', 60)
            font_small = pygame.font.SysFont('arial', 30)

            text = font_large.render("GAME OVER", True, RED)
            self.screen.blit(text, (WIDTH // 2 - 150, HEIGHT // 2 - 50))

            score_text = font_small.render(f"FINAL SCORE: {self.player.score}", True, WHITE)
            self.screen.blit(score_text, (WIDTH // 2 - 120, HEIGHT // 2 + 30))

            restart_text = font_small.render("Press R to restart!", True, WHITE)
            self.screen.blit(restart_text, (WIDTH // 2 - 130, HEIGHT // 2 + 70))

    def run(self):
        # Main game loop
        while True:
            self.handle_input()
            self.update()
            self.render()
            self.clock.tick(FPS)

if __name__ == "__main__":
    game = Game()
    game.run()
