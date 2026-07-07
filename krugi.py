import math
import random
import sys

import pygame

WIDTH, HEIGHT = 900, 700
FPS = 60

WHITE = (245, 245, 245)
BLACK = (15, 15, 20)
GRAY = (130, 130, 140)
DARK_GRAY = (45, 45, 55)
BLUE = (60, 130, 230)
RED = (220, 70, 70)
GREEN = (70, 190, 110)
TRACK_BG = (70, 70, 85)

CENTER = (WIDTH // 2 - 110, HEIGHT // 2)
R_INNER = 150      
R_OUTER = 235      
CAR_SIZE = 24

COLLISION_ANGLE_THRESHOLD = 0.07  


class Button:
    
    def __init__(self, rect, text, font, bg=BLUE, fg=WHITE):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.font = font
        self.bg = bg
        self.fg = fg

    def draw(self, surface):
        pygame.draw.rect(surface, self.bg, self.rect, border_radius=10)
        pygame.draw.rect(surface, WHITE, self.rect, width=2, border_radius=10)
        label = self.font.render(self.text, True, self.fg)
        surface.blit(label, label.get_rect(center=self.rect.center))

    def is_clicked(self, event):
        return (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
            and self.rect.collidepoint(event.pos)
        )


class Track:
    def __init__(self, center, r_inner, r_outer):
        self.center = center
        self.r_inner = r_inner
        self.r_outer = r_outer
        self.lane_radius = {0: r_inner, 1: r_outer}
        self.middr = (self.r_inner + self.r_outer)/2

    def position_on_lane(self, lane, angle):
        r = self.lane_radius[lane]
        x = self.center[0] + r * math.cos(angle)
        y = self.center[1] + r * math.sin(angle)
        return x, y

    def draw(self, surface):
        road_radius = (self.r_inner + self.r_outer) //1.5
        road_width = (self.r_outer - self.r_inner) + 60
        pygame.draw.circle(surface, TRACK_BG, self.center, road_radius, width=road_width)
        pygame.draw.circle(surface, WHITE, self.center, self.r_inner, width=1)
        pygame.draw.circle(surface, WHITE, self.center, self.middr, width=2)
        pygame.draw.circle(surface, WHITE, self.center, self.r_outer, width=1)

class Car:
    def __init__(self, track, lane, angle, angular_speed, color, size=CAR_SIZE):
        self.track = track
        self.lane = lane
        self.angle = angle
        self.angular_speed = angular_speed  
        self.color = color
        self.size = size

    def update(self):
        self.angle = (self.angle + self.angular_speed) % (2 * math.pi)

    def get_rect(self):
        x, y = self.track.position_on_lane(self.lane, self.angle)
        return pygame.Rect(x - self.size / 2, y - self.size / 2, self.size, self.size)

    def draw(self, surface):
        pygame.draw.rect(surface, self.color, self.get_rect(), border_radius=5)


class PlayerCar(Car):

    def __init__(self, track):
        super().__init__(
            track,
            lane=0,
            angle=math.sin(math.pi),
            angular_speed=0.018,
            color=BLUE,
        )
        self.laps = 0
        self._prev_angle = self.angle

    def update(self):
        self._prev_angle = self.angle
        super().update()
        if self._prev_angle > self.angle:
            self.laps += 1

    def switch_lane(self):
        self.lane = 1 - self.lane


class ObstacleCar(Car):

    MIN_SPAWN_GAP = 0.6

    def __init__(self, track, player):
        lane, angle = self._random_safe_spot(player)
        super().__init__(track, lane, angle, angular_speed=-0.012, color=RED)

    def respawn(self, player):
        self.lane, self.angle = self._random_safe_spot(player)

    @staticmethod
    def _random_safe_spot(player):
        lane = random.choice([0, 1])
        while True:
            angle = random.uniform(0, 2 * math.pi)
            if lane != player.lane:
                return lane, angle
            diff = abs(angle - player.angle)
            diff = min(diff, 2 * math.pi - diff)
            if diff > ObstacleCar.MIN_SPAWN_GAP:
                return lane, angle

class GameApp:
    MENU = "menu"
    GAME = "game"
    GAME_OVER = "game_over"

    def __init__(self):
        pygame.init()
        pygame.font.init()

        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Крути круги")
        self.clock = pygame.time.Clock()

        self.font_big = pygame.font.SysFont("arial", 48, bold=True)
        self.font_medium = pygame.font.SysFont("arial", 28)
        self.font_small = pygame.font.SysFont("arial", 16)

        self.state = GameApp.MENU
        self.running = True

        self.start_button = Button(
            (WIDTH // 2 - 100, HEIGHT // 2, 200, 60), "Старт", self.font_medium
        )
        self.switch_button = Button(
            (WIDTH - 260, 30, 230, 55),
            "Перестроиться на другую полосу",
            self.font_small,
            bg=GREEN,
        )
        self.restart_button = Button(
            (WIDTH // 2 - 100, HEIGHT // 2 + 80, 200, 60), "В меню", self.font_medium
        )

        self.track = Track(CENTER, R_INNER, R_OUTER)
        self.player = None
        self.obstacle = None

    def new_game(self):
        self.player = PlayerCar(self.track)
        self.obstacle = ObstacleCar(self.track, self.player)
        self.state = GameApp.GAME

    def check_collision(self):
        if self.player.lane != self.obstacle.lane:
            return False
        diff = abs(self.player.angle - self.obstacle.angle)
        diff = min(diff, 2 * math.pi - diff)
        return diff < COLLISION_ANGLE_THRESHOLD

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False

            if self.state == GameApp.MENU:
                if self.start_button.is_clicked(event):
                    self.new_game()

            elif self.state == GameApp.GAME:
                if self.switch_button.is_clicked(event):
                    self.player.switch_lane()
                if event.type == pygame.KEYDOWN and event.key == pygame.K_SPACE:
                    self.player.switch_lane()

            elif self.state == GameApp.GAME_OVER:
                if self.restart_button.is_clicked(event):
                    self.state = GameApp.MENU

    def update(self):
        if self.state != GameApp.GAME:
            return

        self.player.update()
        self.obstacle.update()

        if self.check_collision():
            self.state = GameApp.GAME_OVER
            return

        if random.random() < 0.0025:
            self.obstacle.respawn(self.player)

    def draw_menu(self):
        self.screen.fill(BLACK)
        title = self.font_big.render("Гонка по кольцу", True, WHITE)
        subtitle = self.font_small.render(
            "избегайте лобовых столкновений", True, GRAY
        )
        self.screen.blit(title, title.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 110)))
        self.screen.blit(subtitle, subtitle.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 55)))
        self.start_button.draw(self.screen)

    def draw_game(self):
        self.screen.fill(BLACK)
        self.track.draw(self.screen)
        self.player.draw(self.screen)
        self.obstacle.draw(self.screen)

        panel_rect = pygame.Rect(WIDTH - 280, 0, 280, HEIGHT)
        pygame.draw.rect(self.screen, DARK_GRAY, panel_rect)

        self.switch_button.draw(self.screen)

        laps_label = self.font_medium.render(f"Круги: {self.player.laps}", True, WHITE)
        self.screen.blit(laps_label, (WIDTH - 260, 110))

        lane_text = "Внутренняя" if self.player.lane == 0 else "Внешняя"
        lane_label = self.font_small.render(f"Полоса: {lane_text}", True, WHITE)
        self.screen.blit(lane_label, (WIDTH - 260, 160))

        hint = self.font_small.render("Пробел — сменить полосу", True, GRAY)
        self.screen.blit(hint, (WIDTH - 260, 200))

    def draw_game_over(self):
        self.draw_game()
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, 0))

        text = self.font_big.render("столкновение", True, RED)
        self.screen.blit(text, text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 100)))

        laps_text = self.font_medium.render(
            f"Пройдено кругов: {self.player.laps}", True, WHITE
        )
        self.screen.blit(laps_text, laps_text.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 40)))

        self.restart_button.draw(self.screen)

    def draw(self):
        if self.state == GameApp.MENU:
            self.draw_menu()
        elif self.state == GameApp.GAME:
            self.draw_game()
        elif self.state == GameApp.GAME_OVER:
            self.draw_game_over()
        pygame.display.flip()

    def run(self):
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    app = GameApp()
    app.run()