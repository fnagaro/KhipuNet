"""
Agent-inspired travel-and-contain game.

This project is intentionally original while borrowing structural ideas
from classic train-hopping infection titles. All art is vector-like and
constructed from basic shapes at runtime—no external assets required.

Controls
- Move: WASD or arrow keys
- Pick up loose crystals: E
- Drop a cleansing crystal patch (costs 3 crystals): SPACE
- Board/leave a train: hold Shift while colliding with a train
- Quit: ESC or window close

Goal
Contain the fuzz outbreak by using crystals to cleanse infected fuzz
creatures. Board trains to travel between hubs and keep towns alive.
"""
from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass, field
from typing import List, Optional, Tuple

import pygame

WIDTH, HEIGHT = 1280, 720
CENTER = pygame.Vector2(WIDTH / 2, HEIGHT / 2)

CITY_LAYOUT = [
    ("Juniper Bay", (260, 200), (87, 178, 255)),
    ("Mesa Junction", (520, 360), (255, 205, 96)),
    ("Cobalt Flats", (840, 180), (112, 204, 220)),
    ("Verdant Line", (980, 480), (128, 199, 120)),
    ("Crystal Yard", (360, 520), (222, 128, 199)),
]

RAILS = [
    ("Juniper Bay", "Mesa Junction"),
    ("Mesa Junction", "Cobalt Flats"),
    ("Mesa Junction", "Verdant Line"),
    ("Mesa Junction", "Crystal Yard"),
    ("Crystal Yard", "Verdant Line"),
]

FONT_NAME = "freesansbold"
PLAYER_COLOR = (44, 60, 180)
PLAYER_RADIUS = 16
FUZZ_COLOR = (205, 62, 62)
CITIZEN_COLOR = (255, 250, 230)
CRYSTAL_COLOR = (154, 215, 255)
PATCH_COLOR = (86, 196, 215)
HUD_BG = (10, 16, 28)

random.seed(7)


def load_font(size: int) -> pygame.font.Font:
    return pygame.font.SysFont(FONT_NAME, size)


@dataclass
class City:
    name: str
    position: pygame.Vector2
    color: Tuple[int, int, int]
    population: int = 12
    infection: float = 0.15
    crates: float = 0.0

    def update(self, dt: float) -> None:
        # crates slowly respawn up to a soft cap
        self.crates = min(12.0, self.crates + dt * 0.8)
        self.infection = min(1.0, max(0.0, self.infection))


@dataclass
class Train:
    path: List[City]
    speed: float = 140.0
    dwell: float = 1.5
    segment: int = 0
    wait_timer: float = 0.5
    position: pygame.Vector2 = field(default_factory=lambda: pygame.Vector2(0, 0))

    def __post_init__(self) -> None:
        self.position = self.path[0].position.copy()

    def update(self, dt: float) -> None:
        if self.wait_timer > 0:
            self.wait_timer -= dt
            return

        current = self.path[self.segment]
        target = self.path[(self.segment + 1) % len(self.path)]
        direction = (target.position - self.position)
        distance = direction.length()
        if distance:
            direction.normalize_ip()
            step = self.speed * dt
            if step >= distance:
                self.position = target.position.copy()
                self.segment = (self.segment + 1) % len(self.path)
                self.wait_timer = self.dwell
            else:
                self.position += direction * step

    def city_progress(self) -> Tuple[City, City, float]:
        current = self.path[self.segment]
        target = self.path[(self.segment + 1) % len(self.path)]
        total = (target.position - current.position).length()
        travelled = (self.position - current.position).length()
        progress = 0.0 if total == 0 else travelled / total
        return current, target, progress


@dataclass
class CrystalPatch:
    position: pygame.Vector2
    radius: float = 42
    energy: float = 8.0

    def update(self, dt: float) -> None:
        self.energy = max(0.0, self.energy - dt * 0.7)

    @property
    def active(self) -> bool:
        return self.energy > 0


@dataclass
class Player:
    position: pygame.Vector2
    velocity: pygame.Vector2 = field(default_factory=lambda: pygame.Vector2(0, 0))
    crystals: int = 10
    boarded: Optional[Train] = None
    health: float = 1.0

    def update(self, dt: float, pressed: pygame.key.ScancodeWrapper) -> None:
        if self.boarded:
            self.position.update(self.boarded.position)
            return

        move = pygame.Vector2(0, 0)
        if pressed[pygame.K_a] or pressed[pygame.K_LEFT]:
            move.x -= 1
        if pressed[pygame.K_d] or pressed[pygame.K_RIGHT]:
            move.x += 1
        if pressed[pygame.K_w] or pressed[pygame.K_UP]:
            move.y -= 1
        if pressed[pygame.K_s] or pressed[pygame.K_DOWN]:
            move.y += 1

        if move.length_squared() > 0:
            move = move.normalize() * 220
        self.velocity = move
        self.position += self.velocity * dt
        self.position.x = max(40, min(WIDTH - 40, self.position.x))
        self.position.y = max(80, min(HEIGHT - 40, self.position.y))

    def board(self, train: Train) -> None:
        self.boarded = train

    def unboard(self) -> None:
        self.boarded = None


@dataclass
class Citizen:
    position: pygame.Vector2
    offset: float = field(default_factory=lambda: random.random() * math.tau)

    def update(self, dt: float) -> None:
        wander = pygame.Vector2(math.cos(self.offset), math.sin(self.offset))
        self.position += wander * dt * 32
        if random.random() < 0.02:
            self.offset += random.uniform(-0.5, 0.5)
        self.position.x = max(40, min(WIDTH - 40, self.position.x))
        self.position.y = max(90, min(HEIGHT - 40, self.position.y))


@dataclass
class Fuzzy:
    position: pygame.Vector2
    wobble: float = field(default_factory=lambda: random.random() * math.tau)
    aggressiveness: float = field(default_factory=lambda: random.uniform(0.6, 1.0))

    def update(self, dt: float, player: Player, citizens: List[Citizen]) -> None:
        target: Optional[pygame.Vector2] = None
        # chase nearest citizen
        nearest_cit: Optional[Citizen] = None
        min_dist = 180
        for cit in citizens:
            d = (cit.position - self.position).length()
            if d < min_dist:
                min_dist = d
                nearest_cit = cit
        if nearest_cit:
            target = nearest_cit.position
        elif (player.position - self.position).length() < 220:
            target = player.position

        if target is None:
            self.wobble += dt
            roam = pygame.Vector2(math.cos(self.wobble), math.sin(self.wobble))
            self.position += roam * dt * 80
        else:
            direction = target - self.position
            if direction.length_squared():
                direction = direction.normalize()
            jitter = pygame.Vector2(random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3))
            self.position += (direction + jitter) * dt * (140 + 80 * self.aggressiveness)

        self.position.x = max(30, min(WIDTH - 30, self.position.x))
        self.position.y = max(90, min(HEIGHT - 30, self.position.y))


class Game:
    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Crystal Express")
        self.clock = pygame.time.Clock()
        self.small_font = load_font(16)
        self.font = load_font(20)
        self.big_font = load_font(36)

        self.cities = {name: City(name, pygame.Vector2(pos), color) for name, pos, color in CITY_LAYOUT}
        self.trains = self._build_trains()
        self.player = Player(pygame.Vector2(CENTER))
        self.citizens = self._spawn_citizens()
        self.fuzzies = self._spawn_fuzzies()
        self.crystals: List[pygame.Vector2] = []
        self.patches: List[CrystalPatch] = []
        self.message = "Contain the fuzz. Ride trains; drop crystals with SPACE." 

    def _build_trains(self) -> List[Train]:
        trains = []
        routes = [
            ["Juniper Bay", "Mesa Junction", "Cobalt Flats"],
            ["Crystal Yard", "Mesa Junction", "Verdant Line"],
        ]
        for route in routes:
            cities = [self.cities[name] for name in route]
            trains.append(Train(cities))
        return trains

    def _spawn_citizens(self) -> List[Citizen]:
        citizens: List[Citizen] = []
        for city in self.cities.values():
            for _ in range(4):
                jitter = pygame.Vector2(random.uniform(-40, 40), random.uniform(-30, 30))
                citizens.append(Citizen(city.position + jitter))
        return citizens

    def _spawn_fuzzies(self) -> List[Fuzzy]:
        fuzzies: List[Fuzzy] = []
        for city in self.cities.values():
            if city.infection > 0.2:
                fuzzies.append(Fuzzy(city.position + pygame.Vector2(random.uniform(-20, 20), random.uniform(-20, 20))))
        return fuzzies

    def run(self) -> None:
        while True:
            dt = self.clock.tick(60) / 1000
            if not self._handle_events():
                break
            self._update(dt)
            self._draw()

    def _handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                return False
        return True

    def _update(self, dt: float) -> None:
        pressed = pygame.key.get_pressed()
        self.player.update(dt, pressed)

        # board/unboard trains
        if pressed[pygame.K_LSHIFT] or pressed[pygame.K_RSHIFT]:
            if self.player.boarded:
                # allow hop off if near a city center
                current, target, progress = self.player.boarded.city_progress()
                if progress < 0.05 or progress > 0.95:
                    self.player.unboard()
            else:
                for train in self.trains:
                    if (train.position - self.player.position).length() < 28:
                        self.player.board(train)
                        break

        # pick up loose crystals
        if pressed[pygame.K_e]:
            for crystal in list(self.crystals):
                if (crystal - self.player.position).length() < 28:
                    self.player.crystals += 1
                    self.crystals.remove(crystal)
                    self.message = "Crystal collected. SPACE to deploy patches."

        # drop cleansing patch
        if pressed[pygame.K_SPACE] and self.player.crystals >= 3:
            self.player.crystals -= 3
            self.patches.append(CrystalPatch(self.player.position.copy()))
            self.message = "Patch deployed. Fuzzies avoid or dissolve inside."

        # update trains
        for train in self.trains:
            train.update(dt)

        # update cities
        for city in self.cities.values():
            city.update(dt)
            if city.crates >= 1.5:
                city.crates -= 1.5
                spawn = city.position + pygame.Vector2(random.uniform(-36, 36), random.uniform(-36, 36))
                self.crystals.append(spawn)

        # update entities
        for fuzzy in self.fuzzies:
            fuzzy.update(dt, self.player, self.citizens)

        for citizen in self.citizens:
            citizen.update(dt)

        # patch decay
        for patch in list(self.patches):
            patch.update(dt)
            if not patch.active:
                self.patches.remove(patch)

        self._handle_collisions(dt)
        self._maybe_spawn_threat(dt)

    def _handle_collisions(self, dt: float) -> None:
        # crystals cleanse fuzzies on contact
        for patch in list(self.patches):
            for fuzzy in list(self.fuzzies):
                if (fuzzy.position - patch.position).length() < patch.radius:
                    if random.random() < 0.6:
                        # dissolved, becomes citizen again
                        self.fuzzies.remove(fuzzy)
                        self.citizens.append(Citizen(fuzzy.position.copy()))
                        self.message = "A fuzzy was cleansed!"
                        patch.energy -= 0.6

        # fuzzies infect citizens
        for fuzzy in list(self.fuzzies):
            for citizen in list(self.citizens):
                if (citizen.position - fuzzy.position).length() < 16:
                    self.citizens.remove(citizen)
                    self.fuzzies.append(Fuzzy(citizen.position.copy()))
                    for city in self.cities.values():
                        if (city.position - citizen.position).length() < 120:
                            city.infection = min(1.0, city.infection + 0.1)

        # fuzzies harm player
        for fuzzy in self.fuzzies:
            if (fuzzy.position - self.player.position).length() < 20:
                self.player.health -= dt * 0.12
                self.message = "Avoid fuzzies or neutralize them with crystals!"
                if self.player.health <= 0:
                    self._reset_player()
                    break

    def _reset_player(self) -> None:
        self.player.position.update(CENTER)
        self.player.health = 1.0
        self.player.crystals = max(4, self.player.crystals)
        self.message = "You were fuzzed. Respawning at center with spare crystals."

    def _maybe_spawn_threat(self, dt: float) -> None:
        # occasionally spawn new fuzzies in infected towns
        if random.random() < 0.015:
            infected_cities = [c for c in self.cities.values() if c.infection > 0.2]
            if infected_cities:
                city = random.choice(infected_cities)
                city.infection = min(1.0, city.infection + 0.05)
                self.fuzzies.append(Fuzzy(city.position.copy()))
        # reduce infection if few fuzzies
        if not self.fuzzies:
            for city in self.cities.values():
                city.infection = max(0.0, city.infection - dt * 0.05)
            self.message = "Region calm. Keep patrols running."

    def _draw_tracks(self) -> None:
        for a_name, b_name in RAILS:
            a = self.cities[a_name].position
            b = self.cities[b_name].position
            pygame.draw.line(self.screen, (52, 64, 92), a, b, 6)
            pygame.draw.line(self.screen, (124, 140, 167), a, b, 2)

    def _draw(self) -> None:
        self.screen.fill((9, 12, 26))
        self._draw_tracks()

        # patches
        for patch in self.patches:
            radius = int(patch.radius * (0.7 + 0.3 * math.sin(patch.energy)))
            pygame.draw.circle(self.screen, PATCH_COLOR, patch.position, radius, width=2)

        # cities
        for city in self.cities.values():
            pygame.draw.circle(self.screen, city.color, city.position, 26)
            pygame.draw.circle(self.screen, (20, 20, 28), city.position, 28, width=2)
            title = self.small_font.render(city.name, True, (230, 240, 255))
            rect = title.get_rect(center=(city.position.x, city.position.y - 32))
            self.screen.blit(title, rect)
            infection_height = 14
            bar_rect = pygame.Rect(city.position.x - 30, city.position.y + 28, 60, infection_height)
            pygame.draw.rect(self.screen, (40, 46, 58), bar_rect)
            fill_width = int(60 * city.infection)
            pygame.draw.rect(self.screen, (222, 94, 94), (bar_rect.x, bar_rect.y, fill_width, infection_height))

        # trains
        for train in self.trains:
            pygame.draw.rect(
                self.screen,
                (255, 255, 255),
                pygame.Rect(train.position.x - 14, train.position.y - 8, 28, 16),
                border_radius=5,
            )
            pygame.draw.rect(
                self.screen,
                (90, 120, 180),
                pygame.Rect(train.position.x - 12, train.position.y - 6, 24, 12),
                border_radius=4,
            )

        # crystals
        for crystal in self.crystals:
            pygame.draw.circle(self.screen, CRYSTAL_COLOR, crystal, 8)
            pygame.draw.circle(self.screen, (255, 255, 255), crystal, 10, width=1)

        # citizens and fuzzies
        for citizen in self.citizens:
            pygame.draw.circle(self.screen, CITIZEN_COLOR, citizen.position, 8)
            pygame.draw.circle(self.screen, (70, 70, 82), citizen.position, 10, width=1)

        for fuzzy in self.fuzzies:
            pygame.draw.circle(self.screen, FUZZ_COLOR, fuzzy.position, 10)
            pygame.draw.circle(self.screen, (90, 20, 20), fuzzy.position, 12, width=1)

        # player
        pygame.draw.circle(self.screen, PLAYER_COLOR, self.player.position, PLAYER_RADIUS)
        pygame.draw.circle(self.screen, (255, 255, 255), self.player.position, PLAYER_RADIUS + 2, width=2)

        self._draw_hud()
        pygame.display.flip()

    def _draw_hud(self) -> None:
        panel = pygame.Rect(0, 0, WIDTH, 68)
        pygame.draw.rect(self.screen, HUD_BG, panel)
        pygame.draw.line(self.screen, (20, 30, 48), (0, 68), (WIDTH, 68), 2)

        crystal_text = self.font.render(f"Crystals: {self.player.crystals}", True, CRYSTAL_COLOR)
        self.screen.blit(crystal_text, (20, 20))

        health_w = int(200 * self.player.health)
        pygame.draw.rect(self.screen, (46, 60, 92), (220, 22, 200, 20))
        pygame.draw.rect(self.screen, (122, 230, 162), (220, 22, health_w, 20))
        health_label = self.small_font.render("Vibe", True, (240, 240, 240))
        self.screen.blit(health_label, (220, 6))

        fuzz_count = self.big_font.render(f"Fuzzies: {len(self.fuzzies)}", True, (255, 210, 210))
        self.screen.blit(fuzz_count, (480, 14))

        msg = self.small_font.render(self.message, True, (210, 220, 240))
        self.screen.blit(msg, (20, 46))


if __name__ == "__main__":
    try:
        Game().run()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit()
