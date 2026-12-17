"""Zaklad hry Drum Tycoon: hrani na bici a vydelavani penez."""

import sys
import math
import json
import os
import random

import pygame


WIDTH = 1220
HEIGHT = 780
FPS = 60
UPGRADE_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3)
SPEED_UPGRADE_KEYS = (pygame.K_F1, pygame.K_F2, pygame.K_F3)

BACKGROUND = (21, 27, 31)
PANEL = (34, 43, 47)
PANEL_LIGHT = (47, 58, 61)
TEXT = (239, 237, 222)
MUTED = (155, 168, 164)
ACCENT = (238, 119, 74)
GREEN = (151, 204, 139)
RED = (222, 105, 94)
MAX_AUDIENCE = 12
HITS_PER_FAN = 5

LOCATIONS = (
    {"name": "Půda u babičky", "cost": 0, "multiplier": 1.0, "story": "Začínáš na staré půdě. Zatím jen ty, starý buben a velký sen."},
    {"name": "Městský park", "cost": 250, "multiplier": 1.25, "story": "První diváci se zastavují. Tvoje kapela konečně má veřejnost."},
    {"name": "Herna / klub", "cost": 750, "multiplier": 1.50, "story": "Večerní klub nabízí jeviště i první opravdovou atmosféru."},
    {"name": "Staveniště", "cost": 2000, "multiplier": 2.00, "story": "Industrialní světlo, práce do noci a rostoucí dav."},
    {"name": "Obří festival", "cost": 5000, "multiplier": 3.00, "story": "Tví fanoušci čekají pod hlavním pódiem. Legendou se můžeš stát právě teď."},
)


class Drum:
    """Hratelny nastroj, ktery pri uderu vydelava penize."""

    def __init__(
        self,
        name,
        key,
        key_label,
        income,
        upgrade_cost,
        color,
        hit_area,
        cooldown=0.99,
        purchase_cost=0,
        owned=True,
    ):
        self.name = name
        self.key = key
        self.key_label = key_label
        self.income = income
        self.base_income = income
        self.upgrade_cost = upgrade_cost
        self.level = 0
        self.color = color
        self.hit_area = pygame.Rect(hit_area)
        self.flash_timer = 0.0
        self.base_cooldown = cooldown
        self.cooldown = cooldown
        self.cooldown_left = 0.0
        self.speed_level = 0
        self.speed_upgrade_cost = round(upgrade_cost * 1.8)
        self.max_speed_level = 5
        self.purchase_cost = purchase_cost
        self.owned = owned

    def hit(self):
        if self.cooldown_left > 0:
            return None
        self.flash_timer = 0.16
        self.cooldown_left = self.cooldown
        # Zvuk lze pozdeji prehrat pres pygame.mixer.Sound.
        return self.income

    def upgrade(self):
        self.level += 1
        self.income += self.base_income
        self.upgrade_cost = round(self.upgrade_cost * 1.65)

    def upgrade_speed(self):
        if self.speed_level >= self.max_speed_level:
            return
        self.speed_level += 1
        cooldown_multipliers = (1.0, 0.75, 0.50, 0.25, 0.10, 0.0)
        self.cooldown = round(
            self.base_cooldown * cooldown_multipliers[self.speed_level],
            2,
        )
        self.cooldown_left = min(self.cooldown_left, self.cooldown)
        self.speed_upgrade_cost = round(self.speed_upgrade_cost * 1.75)

    def update(self, dt):
        self.flash_timer = max(0.0, self.flash_timer - dt)
        self.cooldown_left = max(0.0, self.cooldown_left - dt)

    def draw(self, surface, font, small_font):
        active = self.flash_timer > 0
        ready = self.cooldown_left <= 0
        color = (255, 215, 125) if active else (
            self.color if ready else (86, 96, 96)
        )
        shadow = (12, 17, 20)
        visual_tier = min(5, self.level + self.speed_level)
        level_ring_width = 3 + min(self.level, 4)

        if self.name == "Kopák":
            pygame.draw.ellipse(surface, shadow, self.hit_area.move(0, 12))
            pygame.draw.ellipse(surface, color, self.hit_area)
            pygame.draw.ellipse(surface, (224, 222, 204), self.hit_area, 5)
            center = self.hit_area.center
            pygame.draw.circle(surface, (34, 43, 47), center, 43)
            pygame.draw.circle(surface, (224, 222, 204), center, 43, 3)
            pygame.draw.circle(surface, (34, 43, 47), center, 7)
        elif self.name == "Snare":
            rect = self.hit_area
            cx, cy = rect.center
            pygame.draw.ellipse(surface, (10, 14, 16), rect.move(0, 13).inflate(18, 8))

            shell = rect.inflate(12, 20)
            pygame.draw.ellipse(surface, (24, 29, 31), shell.move(0, 28))
            pygame.draw.ellipse(surface, color, shell)
            rim_color = (
                (238, 232, 210),
                (210, 225, 215),
                (177, 210, 221),
                (159, 193, 235),
                (183, 169, 255),
                (238, 180, 255),
            )[visual_tier]
            pygame.draw.ellipse(surface, rim_color, shell, level_ring_width)

            pygame.draw.ellipse(surface, shadow, rect.move(0, 8).inflate(4, 4))
            pygame.draw.ellipse(surface, rim_color, rect.inflate(4, 2))
            pygame.draw.ellipse(surface, color, rect)
            pygame.draw.ellipse(surface, (255, 248, 220), rect.inflate(-12, -10), 3)

            rivet_count = 8 + visual_tier * 2
            for index in range(rivet_count):
                angle = index * 360 / rivet_count
                lx = int(cx + 78 * pygame.math.Vector2(1, 0).rotate(angle).x)
                ly = int(cy + 35 * pygame.math.Vector2(1, 0).rotate(angle).y)
                rivet_radius = 4 + min(visual_tier, 3)
                pygame.draw.circle(surface, rim_color, (lx, ly), rivet_radius)
                pygame.draw.circle(surface, (55, 62, 62), (lx, ly), rivet_radius, 2)

            pygame.draw.line(surface, (190, 196, 188), (cx - 55, cy + 48),
                             (cx - 75, cy + 96), 7)
            pygame.draw.line(surface, (190, 196, 188), (cx + 55, cy + 48),
                             (cx + 75, cy + 96), 7)
            pygame.draw.line(surface, (190, 196, 188), (cx - 75, cy + 96),
                             (cx + 75, cy + 96), 7)

            highlight = rect.inflate(-20, -24)
            pygame.draw.arc(surface, (255, 238, 190), highlight,
                            math.radians(200), math.radians(340), 4)
            pygame.draw.circle(surface, (255, 246, 210), (cx - 48, cy - 9), 4)
        elif self.name == "Tom":
            rect = self.hit_area
            cx, cy = rect.center
            pygame.draw.ellipse(surface, (10, 14, 16), rect.move(0, 12).inflate(12, 8))
            pygame.draw.rect(surface, (52, 58, 60), (cx - 58, cy + 12, 116, 70), border_radius=12)
            pygame.draw.ellipse(surface, shadow, rect.move(0, 7).inflate(8, 4))
            pygame.draw.ellipse(surface, rim_color if 'rim_color' in locals() else color, rect.inflate(6, 2), level_ring_width)
            pygame.draw.ellipse(surface, color, rect)
            pygame.draw.ellipse(surface, (255, 224, 190), rect.inflate(-18, -14), 3)
            pygame.draw.line(surface, (185, 194, 188), (cx - 42, cy + 65), (cx - 58, cy + 112), 7)
            pygame.draw.line(surface, (185, 194, 188), (cx + 42, cy + 65), (cx + 58, cy + 112), 7)
        elif self.name in ("Hi-Hat", "Crash"):
            center_x, center_y = self.hit_area.center
            small = self.name == "Hi-Hat"
            width = 150 if small else 210
            top_rect = pygame.Rect(center_x - width // 2, center_y - 18, width, 36)
            bottom_rect = pygame.Rect(center_x - width // 2, center_y + 8, width, 28)
            cymbal_color = (220, 190, 106) if visual_tier < 3 else (255, 220, 145)
            pygame.draw.line(surface, (150, 160, 154), (center_x, center_y - 18), (center_x, center_y + 128), 7)
            pygame.draw.ellipse(surface, (8, 12, 14), bottom_rect.move(0, 8))
            pygame.draw.ellipse(surface, cymbal_color, bottom_rect, level_ring_width)
            pygame.draw.ellipse(surface, cymbal_color, top_rect, level_ring_width)
            pygame.draw.circle(surface, (255, 238, 170), (center_x, center_y), 7)
        else:
            center_x, center_y = self.hit_area.center
            cymbal_colors = (
                (201, 168, 82),
                (220, 183, 92),
                (231, 197, 102),
                (246, 208, 112),
                (255, 220, 125),
                (255, 238, 170),
            )
            cymbal_gold = cymbal_colors[visual_tier]
            pygame.draw.ellipse(
                surface,
                (8, 12, 14),
                self.hit_area.move(0, 14).inflate(18, 12),
            )

            stand_width = 7 + min(self.level, 4)
            pygame.draw.line(surface, (56, 62, 63), (center_x, center_y + 18),
                             (center_x, center_y + 128), stand_width)
            pygame.draw.line(surface, cymbal_gold, (center_x - 42, center_y + 128),
                             (center_x + 42, center_y + 128), stand_width)
            pygame.draw.line(surface, cymbal_gold, (center_x - 42, center_y + 128),
                             (center_x - 18, center_y + 82), stand_width - 1)
            pygame.draw.line(surface, cymbal_gold, (center_x + 42, center_y + 128),
                             (center_x + 18, center_y + 82), stand_width - 1)

            pygame.draw.line(surface, (220, 220, 197), (center_x, center_y + 12),
                             (center_x, center_y - 18), 5)
            pygame.draw.ellipse(surface, shadow, self.hit_area.move(0, 9).inflate(12, 8))
            pygame.draw.ellipse(surface, color, self.hit_area.inflate(8, 4))
            pygame.draw.ellipse(
                surface,
                cymbal_gold,
                self.hit_area.inflate(8, 4),
                level_ring_width,
            )
            pygame.draw.ellipse(surface, (255, 239, 166),
                                self.hit_area.inflate(-18, -16), 3)
            pygame.draw.circle(surface, (255, 244, 186), (center_x, center_y), 9)
            pygame.draw.circle(surface, (92, 76, 48), (center_x, center_y), 9, 3)

            for step in range(self.speed_level):
                notch_x = center_x - 55 + step * 22
                pygame.draw.circle(
                    surface,
                    cymbal_gold,
                    (notch_x, center_y + 10),
                    5,
                )

            pygame.draw.arc(surface, (255, 250, 205),
                            self.hit_area.inflate(-12, -14),
                            math.radians(175),
                            math.radians(315),
                            3)

        if active:
            ring_color = (255, 215, 125)
            ring_radius = 58
            pygame.draw.circle(surface, ring_color,
                               (self.hit_area.centerx, self.hit_area.centery),
                               ring_radius, 3)

        if self.name in ("Snare", "Činel"):
            badge_y = self.hit_area.bottom + 7
            start_x = self.hit_area.centerx - 40
            for index in range(5):
                pip_color = (
                    (238, 180, 255) if self.name == "Snare"
                    else (255, 220, 125)
                ) if index < visual_tier else (73, 82, 82)
                pygame.draw.circle(
                    surface,
                    pip_color,
                    (start_x + index * 20, badge_y),
                    4,
                )

        label = font.render(self.name, True, TEXT)
        if ready:
            key_text = self.key_label
        else:
            key_text = f"{self.key_label}  |  {self.cooldown_left:.1f} s"
        key_label = small_font.render(key_text, True, MUTED)
        surface.blit(label, label.get_rect(center=(self.hit_area.centerx, self.hit_area.bottom + 27)))
        surface.blit(key_label, key_label.get_rect(center=(self.hit_area.centerx, self.hit_area.bottom + 51)))


class Shop:
    """Obchod s vylepsenimi a koncertnim bonusem."""

    def __init__(self, drums):
        self.drums = drums
        self.upgrade_buttons = {}
        self.speed_upgrade_buttons = {}
        self.location_title_font = pygame.font.SysFont("Segoe UI", 22, bold=True)
        self.location_stat_font = pygame.font.SysFont("Segoe UI", 15)
        self.achievement_font = pygame.font.SysFont("Segoe UI", 15, bold=True)
        self.subtitle_font = pygame.font.SysFont("Segoe UI", 16)
        self.name_font = pygame.font.SysFont("Segoe UI", 17, bold=True)
        self.badge_font = pygame.font.SysFont("Segoe UI", 15)
        self.stat_font = pygame.font.SysFont("Segoe UI", 15)
        self.button_font = pygame.font.SysFont("Segoe UI", 14, bold=True)
        self.purchase_font = pygame.font.SysFont("Segoe UI", 16, bold=True)
        self.manager_font = pygame.font.SysFont("Segoe UI", 16, bold=True)
        self.concert_font = pygame.font.SysFont("Segoe UI", 17, bold=True)
        self.concert_button = pygame.Rect(854, 674, 316, 42)
        self.location_button = pygame.Rect(58, 126, 750, 50)
        self.location_upgrade_button = pygame.Rect(604, 133, 194, 36)
        self.concert_cost = 40
        self.concert_duration = 10.0
        self.concert_time_left = 0.0
        self.instrument_buttons = {}

    def buy_instrument(self, drum, game):
        if drum.owned:
            return
        if game.money < drum.purchase_cost:
            game.notice = f"Na nákup {drum.name} potřebuješ {drum.purchase_cost} $."
            game.notice_timer = 2.0
            return
        game.money -= drum.purchase_cost
        drum.owned = True
        game.check_achievements()
        game.save_game()
        game.notice = f"{drum.name} byl přidán do sestavy!"
        game.notice_timer = 2.5

    def buy_upgrade(self, drum, game):
        if game.money < drum.upgrade_cost:
            game.notice = "Na vylepšení zatím nemáš dost peněz."
            game.notice_timer = 2.0
            return
        game.money -= drum.upgrade_cost
        drum.upgrade()
        game.total_upgrades += 1
        game.quest_progress["upgrades"] = game.total_upgrades
        game.check_achievements()
        game.save_game()
        game.notice = f"{drum.name} vylepšen!"
        game.notice_timer = 2.0

    def buy_speed_upgrade(self, drum, game):
        if drum.speed_level >= drum.max_speed_level:
            game.notice = f"{drum.name}: maximální rychlost dosažena."
            game.notice_timer = 2.0
            return
        if game.money < drum.speed_upgrade_cost:
            game.notice = "Na zrychlení zatím nemáš dost peněz."
            game.notice_timer = 2.0
            return
        game.money -= drum.speed_upgrade_cost
        drum.upgrade_speed()
        game.save_game()
        game.notice = f"{drum.name}: cooldown snížen!"
        game.notice_timer = 2.0

    def start_concert(self, game):
        if self.concert_time_left > 0:
            return
        if game.money < self.concert_cost:
            game.notice = "Na koncert zatím nemáš dost peněz."
            game.notice_timer = 2.0
            return
        game.money -= self.concert_cost
        self.concert_time_left = self.concert_duration
        game.save_game()
        game.notice = "Koncert začal: výdělky jsou 2x!"
        game.notice_timer = 2.0

    def buy_location(self, game):
        if game.location_level >= len(LOCATIONS) - 1:
            game.notice = "Všechna místa jsou už odemčená."
            game.notice_timer = 2.0
            return
        next_location = LOCATIONS[game.location_level + 1]
        if game.money < next_location["cost"]:
            game.notice = f"Na přesun potřebuješ {next_location['cost']} $."
            game.notice_timer = 2.0
            return
        game.money -= next_location["cost"]
        game.location_level += 1
        game.audience_count = min(MAX_AUDIENCE, game.audience_count + 1)
        game.check_achievements()
        game.save_game()
        game.notice = f"Nyní hraješ: {LOCATIONS[game.location_level]['name']}!"
        game.notice_timer = 2.5

    def update(self, dt):
        self.concert_time_left = max(0.0, self.concert_time_left - dt)

    def draw(self, surface, font, small_font, game):
        current_location = LOCATIONS[game.location_level]
        pygame.draw.rect(surface, (46, 52, 54), self.location_button, border_radius=8)
        pygame.draw.rect(surface, PANEL_LIGHT, self.location_button, 2, border_radius=8)
        location_label = self.location_title_font.render(
            f"MÍSTO: {current_location['name']}",
            True,
            TEXT,
        )
        surface.blit(location_label, (72, self.location_button.y + 3))
        multiplier_text = f"Výdělek: {current_location['multiplier']:g}x"
        surface.blit(
            self.location_stat_font.render(multiplier_text, True, GREEN),
            (72, self.location_button.y + 30),
        )

        if game.location_level < len(LOCATIONS) - 1:
            next_location = LOCATIONS[game.location_level + 1]
            affordable = game.money >= next_location["cost"]
            next_button = pygame.Rect(604, self.location_button.y + 7, 194, 36)
            pygame.draw.rect(
                surface,
                GREEN if affordable else PANEL_LIGHT,
                next_button,
                border_radius=6,
            )
            next_label = small_font.render(
                f"Přesun  {next_location['cost']} $",
                True,
                BACKGROUND if affordable else MUTED,
            )
            surface.blit(next_label, next_label.get_rect(center=next_button.center))
            self.location_upgrade_button = next_button
        else:
            next_button = pygame.Rect(604, self.location_button.y + 7, 194, 36)
            pygame.draw.rect(surface, (117, 153, 113), next_button, border_radius=6)
            next_label = small_font.render("Nejlepší místo", True, TEXT)
            surface.blit(next_label, next_label.get_rect(center=next_button.center))
            self.location_upgrade_button = next_button

        panel = pygame.Rect(842, 126, 342, 610)
        pygame.draw.rect(surface, PANEL, panel, border_radius=12)
        pygame.draw.rect(surface, PANEL_LIGHT, panel, 1, border_radius=12)
        surface.blit(font.render("DÍLNA", True, TEXT), (862, 143))
        achievement_label = self.achievement_font.render(
            f"ACHIEVEMENTY  {len(game.unlocked_achievements)}/6",
            True,
            GREEN if game.unlocked_achievements else MUTED,
        )
        surface.blit(achievement_label, achievement_label.get_rect(right=1164, y=153))
        surface.blit(
            self.subtitle_font.render(
                "Vylepši sestavu pro další koncert.",
                True,
                MUTED,
            ),
            (862, 177),
        )
        pygame.draw.line(surface, PANEL_LIGHT, (862, 197), (1164, 197), 1)

        self.upgrade_buttons.clear()
        self.speed_upgrade_buttons.clear()
        self.instrument_buttons.clear()
        owned_index = 0
        for index, drum in enumerate(self.drums):
            if not drum.owned:
                continue
            y = 204 + owned_index * 68
            owned_index += 1
            card = pygame.Rect(854, y, 316, 64)
            pygame.draw.rect(surface, (42, 52, 55), card, border_radius=8)
            pygame.draw.rect(surface, (64, 77, 78), card, 1, border_radius=8)

            name_label = self.name_font.render(drum.name, True, TEXT)
            surface.blit(name_label, (864, y + 3))
            level_text = f"Úroveň {drum.level}"
            level_label = self.badge_font.render(level_text, True, MUTED)
            level_badge = pygame.Rect(1070, y + 3, 90, 20)
            pygame.draw.rect(surface, BACKGROUND, level_badge, border_radius=10)
            surface.blit(level_label, level_label.get_rect(center=level_badge.center))

            income_text = f"+{drum.income} $ / úder"
            cooldown_text = "bez pauzy" if drum.cooldown == 0 else f"{drum.cooldown:.2f} s pauza"
            income_label = self.stat_font.render(income_text, True, GREEN)
            cooldown_label = self.stat_font.render(cooldown_text, True, MUTED)
            surface.blit(income_label, (864, y + 24))
            surface.blit(cooldown_label, cooldown_label.get_rect(right=1160, y=y + 24))

            button = pygame.Rect(862, y + 45, 146, 17)
            self.upgrade_buttons[drum] = button
            affordable = game.money >= drum.upgrade_cost
            button_color = GREEN if affordable else (55, 66, 68)
            pygame.draw.rect(surface, button_color, button, border_radius=5)
            label_color = BACKGROUND if affordable else MUTED
            label = self.button_font.render(
                f"{index + 1} Síla  •  {drum.upgrade_cost} $",
                True,
                label_color,
            )
            if label.get_width() > button.width - 8:
                label = pygame.transform.smoothscale(label, (button.width - 8, label.get_height()))
            surface.blit(label, label.get_rect(center=button.center))

            speed_button = pygame.Rect(1016, y + 45, 146, 17)
            self.speed_upgrade_buttons[drum] = speed_button
            maxed = drum.speed_level >= drum.max_speed_level
            affordable = game.money >= drum.speed_upgrade_cost
            if maxed:
                speed_color = (117, 153, 113)
                speed_text = f"F{index + 1} Rychlost MAX"
            else:
                speed_color = ACCENT if affordable else (55, 66, 68)
                speed_text = f"F{index + 1} Rychlost  •  {drum.speed_upgrade_cost} $"
            pygame.draw.rect(surface, speed_color, speed_button, border_radius=5)
            speed_label = self.button_font.render(
                speed_text,
                True,
                TEXT if (maxed or affordable) else MUTED,
            )
            if speed_label.get_width() > speed_button.width - 8:
                speed_label = pygame.transform.smoothscale(
                    speed_label,
                    (speed_button.width - 8, speed_label.get_height()),
                )
            surface.blit(speed_label, speed_label.get_rect(center=speed_button.center))

        purchase_y = 204 + owned_index * 68
        for drum in self.drums:
            if drum.owned:
                continue
            button = pygame.Rect(854, purchase_y, 316, 32)
            self.instrument_buttons[drum] = button
            affordable = game.money >= drum.purchase_cost
            pygame.draw.rect(
                surface,
                ACCENT if affordable else (55, 66, 68),
                button,
                border_radius=7,
            )
            label = self.purchase_font.render(
                f"Koupit {drum.name}  •  {drum.purchase_cost} $",
                True,
                TEXT if affordable else MUTED,
            )
            surface.blit(label, label.get_rect(center=button.center))
            purchase_y += 36

        active = self.concert_time_left > 0
        concert_color = ACCENT if not active else (117, 153, 113)
        manager_text = (
            f"Manažer • úroveň {game.manager_level} • "
            f"+{(game.manager_level + 1) * 2} $/s • {game.manager_cost} $"
        )
        manager_label = self.manager_font.render(
            manager_text,
            True,
            BACKGROUND if game.money >= game.manager_cost else MUTED,
        )
        if manager_label.get_width() > game.manager_button.width - 16:
            manager_label = pygame.transform.smoothscale(
                manager_label,
                (game.manager_button.width - 16, manager_label.get_height()),
            )
        pygame.draw.rect(
            surface,
            GREEN if game.money >= game.manager_cost else (55, 66, 68),
            game.manager_button,
            border_radius=8,
        )
        surface.blit(manager_label, manager_label.get_rect(center=game.manager_button.center))

        pygame.draw.rect(surface, concert_color, self.concert_button, border_radius=8)
        if active:
            label_text = f"Koncert: 2x  ({self.concert_time_left:.1f} s)"
        else:
            label_text = f"C  Odehrát koncert  •  {self.concert_cost} $"
        label = self.concert_font.render(label_text, True, TEXT)
        surface.blit(label, label.get_rect(center=self.concert_button.center))


class GameManager:
    """Spravuje herni smycku, vstupy, ekonomiku a vykreslovani."""

    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Drum Tycoon")
        self.screen = pygame.Surface((WIDTH, HEIGHT))
        self.display = pygame.display.set_mode((WIDTH, HEIGHT))
        self.fullscreen = False
        self.current_resolution = (WIDTH, HEIGHT)
        self.settings_open = False
        self.settings_buttons = {}
        self.settings_button = pygame.Rect(610, 37, 184, 46)
        self.keybind_waiting = None
        self.resolution_options = (
            ("1220 x 780", (1220, 780)),
            ("1366 x 768", (1366, 768)),
            ("1600 x 900", (1600, 900)),
            ("1920 x 1080", (1920, 1080)),
        )
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Segoe UI", 30)
        self.small_font = pygame.font.SysFont("Segoe UI", 23)
        self.title_font = pygame.font.SysFont("Segoe UI", 48, bold=True)
        self.audience_font = pygame.font.SysFont("Segoe UI", 14, bold=True)
        self.coin_font = pygame.font.SysFont("Segoe UI", 10, bold=True)
        self.chapter_font = pygame.font.SysFont("Segoe UI", 16, bold=True)
        self.story_font = pygame.font.SysFont("Segoe UI", 15)
        self.quest_font = pygame.font.SysFont("Segoe UI", 13)
        self.quest_bold_font = pygame.font.SysFont("Segoe UI", 13, bold=True)
        self.event_font = pygame.font.SysFont("Segoe UI", 13, bold=True)
        self.notice_font = pygame.font.SysFont("Segoe UI", 17, bold=True)
        self.money = 0
        self.running = True
        self.notice = "Zahraj na bici a vydelavej!"
        self.notice_timer = 3.0
        self.location_level = 0
        self.drums = [
            Drum("Snare", pygame.K_d, "D", 2, 30, (198, 104, 76), (140, 315, 180, 82), 0.55),
            Drum("Kopák", pygame.K_SPACE, "MEZERNÍK", 3, 40, (115, 145, 132), (355, 410, 235, 170), 0.80),
            Drum("Činel", pygame.K_k, "K", 2, 35, (201, 168, 82), (575, 275, 205, 62), 0.65),
            Drum("Hi-Hat", pygame.K_f, "F", 2, 45, (205, 177, 92), (75, 430, 150, 50), 0.45, 300, False),
            Drum("Tom", pygame.K_g, "G", 4, 75, (118, 88, 132), (250, 300, 150, 100), 0.60, 500, False),
            Drum("Crash", pygame.K_j, "J", 5, 100, (215, 190, 92), (620, 210, 210, 50), 0.70, 800, False),
        ]
        self.shop = Shop(self.drums)
        self.total_hits = 0
        self.total_earned = 0
        self.total_upgrades = 0
        self.audience_count = 0
        self.audience_growth_progress = 0
        self.last_hit_drum = None
        self.same_drum_streak = 0
        self.spam_hit_progress = 0
        self.manager_level = 0
        self.manager_cost = 500
        self.passive_accumulator = 0.0
        self.hit_particles = []
        self.audience = []
        self.coin_particles = []
        self.animation_time = 0.0
        self.money_target = (WIDTH - 90, 50)
        self.unlocked_achievements = set()
        self.quest_progress = {"hits": 0, "earned": 0, "upgrades": 0}
        self.quest_claimed = set()
        self.intro_seen = False
        self.next_event_in = random.uniform(35.0, 55.0)
        self.event_time_left = 0.0
        self.event_name = ""
        self.event_multiplier = 1.0
        self.event_button = pygame.Rect(58, 662, 230, 48)
        self.manager_button = pygame.Rect(854, 622, 316, 42)
        self.quest_buttons = {}
        if getattr(sys, "frozen", False):
            app_directory = os.path.dirname(sys.executable)
        else:
            app_directory = os.path.dirname(os.path.abspath(__file__))
        self.save_path = os.path.join(
            app_directory,
            "drum_tycoon_save.json",
        )
        self.load_game()
        if self.fullscreen:
            self.set_fullscreen()
        elif self.current_resolution != (WIDTH, HEIGHT):
            self.set_resolution(self.current_resolution)

    def save_game(self):
        data = {
            "money": max(0, int(self.money)),
            "drums": {
                drum.name: {
                    "level": drum.level,
                    "income": drum.income,
                    "upgrade_cost": drum.upgrade_cost,
                    "speed_level": drum.speed_level,
                    "speed_upgrade_cost": drum.speed_upgrade_cost,
                    "owned": drum.owned,
                    "key": drum.key,
                    "key_label": drum.key_label,
                }
                for drum in self.drums
            },
            "fullscreen": self.fullscreen,
            "resolution": list(self.current_resolution),
            "location_level": self.location_level,
            "total_hits": self.total_hits,
            "audience_count": self.audience_count,
            "audience_growth_progress": self.audience_growth_progress,
            "total_earned": self.total_earned,
            "total_upgrades": self.total_upgrades,
            "manager_level": self.manager_level,
            "manager_cost": self.manager_cost,
            "unlocked_achievements": sorted(self.unlocked_achievements),
            "quest_progress": self.quest_progress,
            "quest_claimed": sorted(self.quest_claimed),
            "intro_seen": self.intro_seen,
        }
        try:
            with open(self.save_path, "w", encoding="utf-8") as save_file:
                json.dump(data, save_file, ensure_ascii=False, indent=2)
        except OSError as error:
            self.notice = f"Uložení selhalo: {error}"
            self.notice_timer = 3.0

    def load_game(self):
        if not os.path.exists(self.save_path):
            return
        try:
            with open(self.save_path, "r", encoding="utf-8") as save_file:
                data = json.load(save_file)
        except (OSError, json.JSONDecodeError):
            return

        self.money = max(0, int(data.get("money", 0)))
        drum_data = data.get("drums", {})
        cooldown_multipliers = (1.0, 0.75, 0.50, 0.25, 0.10, 0.0)

        for drum in self.drums:
            saved = drum_data.get(drum.name)
            if not isinstance(saved, dict):
                continue

            drum.level = max(0, int(saved.get("level", 0)))
            drum.income = max(drum.base_income, int(saved.get("income", drum.income)))
            drum.upgrade_cost = max(
                1,
                int(saved.get("upgrade_cost", drum.upgrade_cost)),
            )

            drum.speed_level = min(
                drum.max_speed_level,
                max(0, int(saved.get("speed_level", 0))),
            )
            drum.cooldown = round(
                drum.base_cooldown * cooldown_multipliers[drum.speed_level],
                2,
            )
            drum.cooldown_left = 0.0
            drum.speed_upgrade_cost = max(
                1,
                int(saved.get(
                    "speed_upgrade_cost",
                    drum.speed_upgrade_cost,
                )),
            )
            drum.owned = bool(saved.get("owned", drum.owned))
            saved_key = saved.get("key")
            if isinstance(saved_key, int):
                drum.key = saved_key
            saved_key_label = saved.get("key_label")
            if isinstance(saved_key_label, str) and saved_key_label:
                drum.key_label = saved_key_label

        resolution = data.get("resolution")
        if (
            isinstance(resolution, list)
            and len(resolution) == 2
            and all(isinstance(value, int) and value > 0 for value in resolution)
        ):
            self.current_resolution = tuple(resolution)
        self.fullscreen = bool(data.get("fullscreen", False))
        self.location_level = min(
            len(LOCATIONS) - 1,
            max(0, int(data.get("location_level", 0))),
        )
        self.total_hits = max(0, int(data.get("total_hits", 0)))
        self.audience_count = min(
            MAX_AUDIENCE,
            max(
                0,
                int(data.get(
                    "audience_count",
                    self.total_hits // HITS_PER_FAN + self.location_level,
                )),
            ),
        )
        self.audience_growth_progress = min(
            HITS_PER_FAN - 1,
            max(0, int(data.get("audience_growth_progress", 0))),
        )
        self.total_earned = max(0, int(data.get("total_earned", 0)))
        self.total_upgrades = max(0, int(data.get("total_upgrades", 0)))
        self.manager_level = max(0, int(data.get("manager_level", 0)))
        self.manager_cost = max(500, int(data.get("manager_cost", 500)))
        self.unlocked_achievements = set(data.get("unlocked_achievements", []))
        saved_progress = data.get("quest_progress", {})
        if isinstance(saved_progress, dict):
            self.quest_progress = {
                "hits": max(0, int(saved_progress.get("hits", self.total_hits))),
                "earned": max(0, int(saved_progress.get("earned", self.total_earned))),
                "upgrades": max(0, int(saved_progress.get("upgrades", self.total_upgrades))),
            }
        self.quest_claimed = set(data.get("quest_claimed", []))
        self.intro_seen = bool(data.get("intro_seen", False))

    def set_resolution(self, resolution):
        self.fullscreen = False
        self.current_resolution = resolution
        self.display = pygame.display.set_mode(resolution)
        self.save_game()

    def set_fullscreen(self):
        info = pygame.display.Info()
        resolution = (info.current_w, info.current_h)
        self.fullscreen = True
        self.current_resolution = resolution
        self.display = pygame.display.set_mode(resolution, pygame.FULLSCREEN)
        self.save_game()

    def logical_mouse_position(self, position):
        display_width, display_height = self.display.get_size()
        scale = min(display_width / WIDTH, display_height / HEIGHT)
        rendered_width = WIDTH * scale
        rendered_height = HEIGHT * scale
        offset_x = (display_width - rendered_width) / 2
        offset_y = (display_height - rendered_height) / 2
        return (
            int((position[0] - offset_x) / scale),
            int((position[1] - offset_y) / scale),
        )

    def draw_settings(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((8, 12, 14, 205))
        self.screen.blit(overlay, (0, 0))

        panel = pygame.Rect(170, 110, 880, 590)
        pygame.draw.rect(self.screen, PANEL, panel, border_radius=10)
        pygame.draw.rect(self.screen, PANEL_LIGHT, panel, 3, border_radius=10)
        self.screen.blit(
            self.title_font.render("NASTAVENÍ OBRAZU", True, TEXT),
            (panel.x + 30, panel.y + 20),
        )

        self.settings_buttons.clear()
        y = panel.y + 78
        self.settings_buttons["fullscreen"] = pygame.Rect(panel.x + 30, y, 390, 44)

        mode_text = "FULLSCREEN: ZAPNUTO" if self.fullscreen else "FULLSCREEN: VYPNUTO"
        mode_color = GREEN if self.fullscreen else PANEL_LIGHT
        pygame.draw.rect(
            self.screen,
            mode_color,
            self.settings_buttons["fullscreen"],
            border_radius=6,
        )
        label = self.font.render(mode_text, True, TEXT if self.fullscreen else MUTED)
        self.screen.blit(label, label.get_rect(center=self.settings_buttons["fullscreen"].center))

        y += 58
        self.screen.blit(
            self.small_font.render("Rozlišení okna:", True, MUTED),
            (panel.x + 30, y),
        )
        y += 28
        for label_text, resolution in self.resolution_options:
            button = pygame.Rect(panel.x + 30, y, 390, 38)
            self.settings_buttons[resolution] = button
            selected = not self.fullscreen and self.current_resolution == resolution
            button_color = ACCENT if selected else PANEL_LIGHT
            pygame.draw.rect(self.screen, button_color, button, border_radius=6)
            text_color = TEXT if selected else MUTED
            label = self.font.render(label_text, True, text_color)
            self.screen.blit(label, label.get_rect(center=button.center))
            y += 50

        key_x = panel.x + 450
        key_y = panel.y + 78
        self.screen.blit(
            self.small_font.render("KLÁVESY NÁSTROJŮ:", True, MUTED),
            (key_x, key_y),
        )
        key_y += 34
        for drum in self.drums:
            if not drum.owned:
                continue
            button = pygame.Rect(key_x, key_y, 400, 38)
            self.settings_buttons[f"bind:{drum.name}"] = button
            waiting = self.keybind_waiting == drum.name
            pygame.draw.rect(
                self.screen,
                ACCENT if waiting else PANEL_LIGHT,
                button,
                border_radius=6,
            )
            label_text = (
                f"Stiskni klávesu..."
                if waiting
                else f"{drum.name}:  {drum.key_label}"
            )
            label = self.font.render(label_text, True, TEXT)
            self.screen.blit(label, label.get_rect(center=button.center))
            key_y += 46

        close_button = pygame.Rect(350, panel.bottom - 74, 520, 42)
        self.settings_buttons["close"] = close_button
        pygame.draw.rect(self.screen, GREEN, close_button, border_radius=6)
        close_label = self.font.render("Zavřít nastavení  (F10 / ESC)", True, BACKGROUND)
        self.screen.blit(close_label, close_label.get_rect(center=close_button.center))

    def check_achievements(self):
        candidates = {
            "První úder": self.total_hits >= 1,
            "Padesátkový rytmus": self.total_hits >= 50,
            "První tisícovka": self.total_earned >= 1000,
            "Majitel sestavy": sum(drum.owned for drum in self.drums) >= 4,
            "Kapela na cestě": self.location_level >= 2,
            "Stroj na údery": self.total_upgrades >= 10,
        }
        for name, unlocked in candidates.items():
            if unlocked and name not in self.unlocked_achievements:
                self.unlocked_achievements.add(name)
                self.notice = f"Achievement odemčen: {name}"
                self.notice_timer = 3.0

    def buy_manager(self):
        if self.money < self.manager_cost:
            self.notice = "Manažera zatím nemůžeš najmout."
            self.notice_timer = 2.0
            return
        self.money -= self.manager_cost
        self.manager_level += 1
        self.manager_cost = round(self.manager_cost * 1.8)
        self.notice = "Manažer přibyl: pasivní příjem se zvýšil!"
        self.notice_timer = 2.5
        self.save_game()

    def get_quests(self):
        return (
            ("50 úderů", "hits", 50, 250),
            ("1 000 $ vyděláno", "earned", 1000, 600),
            ("10 vylepšení", "upgrades", 10, 900),
        )

    def claim_quest(self, quest_id, reward):
        if quest_id in self.quest_claimed:
            return
        self.quest_claimed.add(quest_id)
        self.money += reward
        self.notice = f"Vedlejší úkol splněn: +{reward} $"
        self.notice_timer = 3.0
        self.save_game()

    def get_audience_count(self):
        return self.audience_count

    def get_landed_audience_count(self):
        return sum(
            1 for fan in self.audience
            if not fan["leaving"]
            and fan["delay"] == 0
            and abs(fan["x"] - fan["target_x"]) < 24
        )

    def register_audience_reaction(self, drum):
        if drum.name == self.last_hit_drum:
            self.same_drum_streak += 1
        else:
            self.last_hit_drum = drum.name
            self.same_drum_streak = 1
            self.spam_hit_progress = 0

        if self.same_drum_streak >= 4:
            self.audience_growth_progress = 0
            self.spam_hit_progress += 1
            if self.spam_hit_progress < 3:
                return False

            self.spam_hit_progress = 0
            if self.audience_count == 0:
                return False
            self.audience_count -= 1
            candidates = [
                fan for fan in self.audience
                if not fan["leaving"]
            ]
            if candidates:
                fan = min(
                    candidates,
                    key=lambda item: abs(item["x"] - item["target_x"]),
                )
                fan["leaving"] = True
                fan["target_x"] = -60 if fan["x"] < 431 else 860
                fan["delay"] = 0.0
            return True

        if self.audience_count < MAX_AUDIENCE:
            self.audience_growth_progress += 1
            if self.audience_growth_progress >= HITS_PER_FAN:
                self.audience_count += 1
                self.audience_growth_progress = 0
        else:
            self.audience_growth_progress = 0
        return False

    def spawn_tip_coins(self, count):
        landed_fans = [
            fan for fan in self.audience
            if not fan["leaving"]
            and fan["delay"] == 0
            and abs(fan["x"] - fan["target_x"]) < 24
        ]
        for index in range(min(count, 3)):
            if landed_fans:
                fan = landed_fans[(self.total_hits + index) % len(landed_fans)]
                start_x = fan["x"]
                start_y = fan["y"] - 16
            else:
                start_x = random.uniform(80, 760)
                start_y = random.uniform(250, 286)
            end_x, end_y = self.money_target
            self.coin_particles.append({
                "start": (start_x, start_y),
                "control": (
                    (start_x + end_x) / 2 + random.uniform(-55, 55),
                    min(start_y, end_y) - random.uniform(120, 185),
                ),
                "end": (
                    end_x + random.uniform(-14, 14),
                    end_y + random.uniform(-5, 5),
                ),
                "progress": 0.0,
            })

    def handle_hit(self, drum):
        location_multiplier = LOCATIONS[self.location_level]["multiplier"]
        concert_multiplier = 2 if self.shop.concert_time_left > 0 else 1
        event_multiplier = self.event_multiplier if self.event_time_left > 0 else 1.0
        multiplier = location_multiplier * concert_multiplier * event_multiplier
        income = drum.hit()
        if income is None:
            return
        audience_left = self.register_audience_reaction(drum)
        tip = self.get_landed_audience_count() // 4
        tip_earned = round(tip * multiplier)
        earned = round(income * multiplier) + tip_earned
        self.money += earned
        self.total_hits += 1
        self.total_earned += earned
        self.quest_progress["hits"] = self.total_hits
        self.quest_progress["earned"] = self.total_earned
        cx, cy = drum.hit_area.center
        for index in range(12):
            angle = math.tau * index / 12 + random.uniform(-0.2, 0.2)
            speed = random.uniform(35, 110)
            self.hit_particles.append({
                "x": cx,
                "y": cy,
                "vx": math.cos(angle) * speed,
                "vy": math.sin(angle) * speed - 20,
                "life": random.uniform(0.35, 0.75),
                "color": drum.color,
                "size": random.randint(3, 7),
            })
        self.check_achievements()
        self.save_game()
        if tip:
            self.spawn_tip_coins(tip)
            self.notice = f"{drum.name}: +{earned} $  (dýško {tip_earned} $)"
        else:
            self.notice = f"{drum.name}: +{earned} $"
        if audience_left:
            self.notice = "Publikum se nudí — střídej bicí!"
            self.notice_timer = 2.5
        else:
            self.notice_timer = 0.8

    def handle_event(self, event):
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN and not getattr(event, "repeat", False):
            if not self.intro_seen:
                self.intro_seen = True
                self.save_game()
                return
            if self.settings_open and self.keybind_waiting:
                drum = next(
                    (item for item in self.drums if item.name == self.keybind_waiting),
                    None,
                )
                if event.key == pygame.K_ESCAPE:
                    self.keybind_waiting = None
                    return
                if drum:
                    conflict = next(
                        (
                            item for item in self.drums
                            if item is not drum and item.owned and item.key == event.key
                        ),
                        None,
                    )
                    if conflict:
                        self.notice = f"Klávesa je už přiřazená nástroji {conflict.name}."
                        self.notice_timer = 2.5
                    else:
                        drum.key = event.key
                        drum.key_label = pygame.key.name(event.key).upper()
                        self.save_game()
                        self.notice = f"{drum.name}: klávesa {drum.key_label}"
                        self.notice_timer = 2.0
                self.keybind_waiting = None
                return
            if event.key == pygame.K_ESCAPE:
                if self.settings_open:
                    self.settings_open = False
                else:
                    self.running = False
            elif event.key == pygame.K_F10:
                self.settings_open = not self.settings_open
            if self.settings_open:
                continue_event = False
            else:
                continue_event = True
            if not continue_event:
                return
            if event.key == pygame.K_c:
                self.shop.start_concert(self)
            elif event.key in UPGRADE_KEYS:
                index = UPGRADE_KEYS.index(event.key)
                if index < len(self.drums):
                    self.shop.buy_upgrade(self.drums[index], self)
            elif event.key in SPEED_UPGRADE_KEYS:
                index = SPEED_UPGRADE_KEYS.index(event.key)
                if index < len(self.drums):
                    self.shop.buy_speed_upgrade(self.drums[index], self)
            else:
                for drum in self.drums:
                    if not drum.owned:
                        continue
                    if event.key == drum.key:
                        self.handle_hit(drum)
                        break
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            position = self.logical_mouse_position(event.pos)
            if not self.intro_seen:
                self.intro_seen = True
                self.save_game()
                return
            if self.settings_open:
                if self.settings_buttons.get("fullscreen").collidepoint(position):
                    if self.fullscreen:
                        self.set_resolution((WIDTH, HEIGHT))
                    else:
                        self.set_fullscreen()
                    return
                for resolution, button in self.settings_buttons.items():
                    if isinstance(resolution, tuple) and button.collidepoint(position):
                        self.set_resolution(resolution)
                        return
                for key, button in self.settings_buttons.items():
                    if isinstance(key, str) and key.startswith("bind:"):
                        drum_name = key.split(":", 1)[1]
                        if button.collidepoint(position):
                            self.keybind_waiting = drum_name
                            return
                if self.settings_buttons.get("close").collidepoint(position):
                    self.settings_open = False
                    return
            if self.settings_open:
                return
            if self.settings_button.collidepoint(position):
                self.settings_open = True
                return
            if self.manager_button.collidepoint(position):
                self.buy_manager()
                return
            for quest_id, button in self.quest_buttons.items():
                if button.collidepoint(position):
                    for title, progress_key, target, reward in self.get_quests():
                        quest_key = f"{progress_key}:{target}"
                        if quest_key != quest_id:
                            continue
                        if self.quest_progress[progress_key] >= target:
                            self.claim_quest(quest_key, reward)
                    return
            if self.shop.location_upgrade_button.collidepoint(position):
                self.shop.buy_location(self)
                return
            for drum, button in self.shop.instrument_buttons.items():
                if button.collidepoint(position):
                    self.shop.buy_instrument(drum, self)
                    return
            for drum, button in self.shop.upgrade_buttons.items():
                if button.collidepoint(position):
                    self.shop.buy_upgrade(drum, self)
                    return
            for drum, button in self.shop.speed_upgrade_buttons.items():
                if button.collidepoint(position):
                    self.shop.buy_speed_upgrade(drum, self)
                    return
            if self.shop.concert_button.collidepoint(position):
                self.shop.start_concert(self)
                return
            for drum in self.drums:
                if not drum.owned:
                    continue
                if drum.hit_area.collidepoint(position):
                    self.handle_hit(drum)
                    break

    def update(self, dt):
        self.animation_time += dt
        self.shop.update(dt)
        for drum in self.drums:
            if drum.owned:
                drum.update(dt)
        desired_audience = self.get_audience_count()
        shirt_colors = (
            (115, 145, 132),
            (198, 104, 76),
            (201, 168, 82),
            (117, 126, 174),
            (164, 119, 164),
        )
        skin_colors = (
            (205, 163, 128),
            (183, 137, 108),
            (224, 188, 150),
        )
        active_audience = sum(not fan["leaving"] for fan in self.audience)
        occupied_slots = {
            round(fan["target_x"])
            for fan in self.audience
            if not fan["leaving"]
        }
        while active_audience < desired_audience:
            slot_index = next(
                (
                    index for index in range(MAX_AUDIENCE)
                    if 82 + index * 54 not in occupied_slots
                ),
                None,
            )
            if slot_index is None:
                break
            target_x = 82 + slot_index * 54
            self.audience.append({
                "x": -24 if target_x < WIDTH // 2 else 830,
                "target_x": target_x,
                "y": 248 + (slot_index % 3) * 13,
                "delay": slot_index * 0.12,
                "phase": slot_index * 0.83,
                "shirt": shirt_colors[slot_index % len(shirt_colors)],
                "skin": skin_colors[slot_index % len(skin_colors)],
                "leaving": False,
            })
            occupied_slots.add(target_x)
            active_audience += 1
        for fan in self.audience:
            if fan["delay"] > 0:
                fan["delay"] = max(0.0, fan["delay"] - dt)
                continue
            distance = fan["target_x"] - fan["x"]
            speed = 230 if fan["leaving"] else 165
            step = min(abs(distance), speed * dt)
            fan["x"] += step if distance > 0 else -step
        self.audience = [
            fan for fan in self.audience
            if not fan["leaving"] or -45 <= fan["x"] <= 850
        ]

        if self.manager_level > 0:
            passive = self.manager_level * 2 * LOCATIONS[self.location_level]["multiplier"]
            self.passive_accumulator += passive * dt
            if self.passive_accumulator >= 1:
                amount = int(self.passive_accumulator)
                self.money += amount
                self.passive_accumulator -= amount

        if self.event_time_left > 0:
            self.event_time_left = max(0.0, self.event_time_left - dt)
            if self.event_time_left == 0:
                self.event_multiplier = 1.0
                self.next_event_in = random.uniform(45.0, 70.0)
        else:
            self.next_event_in -= dt
            if self.next_event_in <= 0:
                self.event_name = random.choice(("Šance publika", "Hvězdná energie", "Dvojitý rytmus"))
                self.event_multiplier = random.choice((1.5, 2.0))
                self.event_time_left = 12.0
                self.notice = f"Event: {self.event_name} - x{self.event_multiplier:g}"
                self.notice_timer = 4.0

        for particle in self.hit_particles:
            particle["life"] -= dt
            particle["x"] += particle["vx"] * dt
            particle["y"] += particle["vy"] * dt
            particle["vy"] += 260 * dt
        self.hit_particles = [particle for particle in self.hit_particles if particle["life"] > 0]
        for coin in self.coin_particles:
            coin["progress"] += dt / 0.9
        self.coin_particles = [
            coin for coin in self.coin_particles
            if coin["progress"] < 1.0
        ]
        self.notice_timer = max(0.0, self.notice_timer - dt)

    def draw_location_background(self):
        location_level = self.location_level
        ground_y = 548

        if location_level == 0:
            pygame.draw.rect(self.screen, (89, 72, 57), (56, 176, 750, 372))
            pygame.draw.rect(self.screen, (55, 49, 43), (56, 176, 750, 22))
            for x in range(80, 780, 72):
                pygame.draw.line(
                    self.screen,
                    (105, 91, 68),
                    (x, 198),
                    (x - 20, ground_y),
                    4,
                )
            pygame.draw.rect(self.screen, (72, 65, 53), (88, 230, 150, 140))
            for x in (110, 220):
                pygame.draw.rect(self.screen, (48, 44, 38), (x, 255, 22, 115))
        elif location_level == 1:
            pygame.draw.rect(self.screen, (97, 139, 104), (56, 176, 750, 372))
            pygame.draw.ellipse(self.screen, (70, 112, 75), (70, 210, 230, 250))
            pygame.draw.ellipse(self.screen, (78, 122, 82), (550, 220, 230, 240))
            pygame.draw.circle(self.screen, (255, 220, 120), (720, 210), 34)
        elif location_level == 2:
            pygame.draw.rect(self.screen, (84, 79, 68), (56, 176, 750, 372))
            pygame.draw.rect(self.screen, (134, 126, 108), (56, 176, 750, 45))
            pygame.draw.rect(self.screen, (66, 72, 75), (100, 245, 170, 120))
            pygame.draw.rect(self.screen, (55, 60, 62), (618, 245, 150, 120))
        elif location_level == 3:
            pygame.draw.rect(self.screen, (115, 105, 89), (56, 176, 750, 372))
            pygame.draw.rect(self.screen, (82, 75, 65), (56, 176, 750, 50))
            for x in (130, 250, 370, 490, 610, 730):
                pygame.draw.line(self.screen, (224, 156, 82), (x, 220), (x, 548), 12)
        else:
            pygame.draw.rect(self.screen, (69, 82, 96), (56, 176, 750, 372))
            pygame.draw.rect(self.screen, (35, 42, 49), (56, 176, 750, 48))
            pygame.draw.polygon(
                self.screen,
                (128, 138, 143),
                ((70, 548), (90, 250), (772, 250), (792, 548)),
            )
            for x in (140, 260, 380, 500, 620, 740):
                pygame.draw.rect(self.screen, (242, 202, 105), (x, 300, 42, 72))

    def draw_concert_crowd(self):
        concert_active = self.shop.concert_time_left > 0
        if concert_active:
            elapsed = self.shop.concert_duration - self.shop.concert_time_left
            pulse = int((math.sin(elapsed * 5.0) + 1) * 18)
            stage_y = 170
            pygame.draw.rect(
                self.screen,
                (70, 52, 66),
                (56, stage_y - 18, 750, 150),
                border_radius=6,
            )
            pygame.draw.rect(
                self.screen,
                ACCENT,
                (56, stage_y - 18, 750, 5),
            )
            banner = self.title_font.render("KONCERT", True, (255, 215, 125))
            self.screen.blit(banner, banner.get_rect(center=(431, stage_y + 15)))
            light_colors = (ACCENT, GREEN, (201, 168, 82))
            for index, x in enumerate((120, 431, 742)):
                color = tuple(
                    min(255, channel + pulse)
                    for channel in light_colors[index]
                )
                pygame.draw.circle(self.screen, color, (x, stage_y - 8), 9)
                pygame.draw.polygon(
                    self.screen,
                    tuple(max(30, channel - 55) for channel in color),
                    (
                        (x - 7, stage_y),
                        (x - 42, stage_y + 130),
                        (x + 42, stage_y + 130),
                        (x + 7, stage_y),
                    ),
                )

        previous_clip = self.screen.get_clip()
        self.screen.set_clip(previous_clip.clip(pygame.Rect(56, 176, 750, 372)))
        for fan in self.audience:
            x = round(fan["x"])
            bob = round(math.sin(self.animation_time * 4 + fan["phase"]) * 2)
            y = round(fan["y"] + bob)
            walking = abs(fan["target_x"] - fan["x"]) > 1.5
            wave = math.sin(self.animation_time * 3.5 + fan["phase"]) > -0.1
            leg_swing = round(math.sin(self.animation_time * 9 + fan["phase"]) * 4)
            pygame.draw.ellipse(
                self.screen,
                (22, 27, 29),
                (x - 12, y + 13, 24, 7),
            )
            pygame.draw.rect(
                self.screen,
                fan["shirt"],
                (x - 9, y - 10, 18, 21),
                border_radius=6,
            )
            pygame.draw.circle(self.screen, fan["skin"], (x, y - 17), 7)
            if wave:
                pygame.draw.line(
                    self.screen,
                    fan["skin"],
                    (x - 7, y - 6),
                    (x - 15, y - 23),
                    4,
                )
                pygame.draw.line(
                    self.screen,
                    fan["skin"],
                    (x + 7, y - 6),
                    (x + 15, y + 1),
                    4,
                )
            else:
                pygame.draw.line(
                    self.screen,
                    fan["skin"],
                    (x - 7, y - 6),
                    (x - 15, y + 1),
                    4,
                )
                pygame.draw.line(
                    self.screen,
                    fan["skin"],
                    (x + 7, y - 6),
                    (x + 15, y - 23),
                    4,
                )
            if walking:
                pygame.draw.line(
                    self.screen,
                    (35, 40, 42),
                    (x - 4, y + 10),
                    (x - 7 + leg_swing, y + 19),
                    4,
                )
                pygame.draw.line(
                    self.screen,
                    (35, 40, 42),
                    (x + 4, y + 10),
                    (x + 7 - leg_swing, y + 19),
                    4,
                )
            else:
                pygame.draw.line(
                    self.screen,
                    (35, 40, 42),
                    (x - 4, y + 10),
                    (x - 5, y + 19),
                    4,
                )
                pygame.draw.line(
                    self.screen,
                    (35, 40, 42),
                    (x + 4, y + 10),
                    (x + 5, y + 19),
                    4,
                )

        crowd_badge = pygame.Rect(66, 184, 164, 24)
        pygame.draw.rect(self.screen, (24, 31, 33), crowd_badge, border_radius=7)
        crowd_text = self.audience_font.render(
            f"PUBLIKUM  {self.audience_count:02d}/{MAX_AUDIENCE}",
            True,
            (255, 215, 125) if concert_active else TEXT,
        )
        self.screen.blit(crowd_text, crowd_text.get_rect(center=crowd_badge.center))
        self.screen.set_clip(previous_clip)

    def draw_tip_coins(self):
        for coin in self.coin_particles:
            progress = min(1.0, coin["progress"])
            inverse = 1 - progress
            start_x, start_y = coin["start"]
            control_x, control_y = coin["control"]
            end_x, end_y = coin["end"]
            x = (
                inverse * inverse * start_x
                + 2 * inverse * progress * control_x
                + progress * progress * end_x
            )
            y = (
                inverse * inverse * start_y
                + 2 * inverse * progress * control_y
                + progress * progress * end_y
            )
            spin = max(3, round(14 * abs(math.cos(progress * math.tau * 2))))
            coin_rect = pygame.Rect(round(x) - spin // 2, round(y) - 7, spin, 14)
            pygame.draw.ellipse(self.screen, (95, 67, 25), coin_rect.move(1, 2))
            pygame.draw.ellipse(self.screen, (244, 194, 77), coin_rect)
            pygame.draw.ellipse(self.screen, (255, 229, 145), coin_rect, 2)
            if spin >= 8:
                coin_text = self.coin_font.render("$", True, (130, 89, 29))
                self.screen.blit(
                    coin_text,
                    coin_text.get_rect(center=coin_rect.center),
                )

    def draw(self):
        self.screen.fill(BACKGROUND)
        pygame.draw.rect(self.screen, PANEL, (36, 126, 790, 610), border_radius=12)
        pygame.draw.rect(self.screen, PANEL_LIGHT, (36, 126, 790, 610), 1, border_radius=12)
        pygame.draw.rect(self.screen, PANEL_LIGHT, (56, 548, 750, 2))
        self.draw_location_background()
        self.draw_concert_crowd()
        self.screen.blit(self.title_font.render("DRUM TYCOON", True, TEXT), (42, 26))
        self.screen.blit(self.small_font.render("Zahraj. Vylepšuj. Vyraz na koncert.", True, MUTED), (46, 83))

        balance = self.title_font.render(f"{self.money} $", True, GREEN)
        balance_rect = balance.get_rect(topleft=(WIDTH - balance.get_width() - 42, 26))
        self.screen.blit(balance, balance_rect)
        self.money_target = (balance_rect.centerx, balance_rect.centery)
        self.screen.blit(self.small_font.render("TVÉ PENÍZE", True, MUTED),
                         (WIDTH - balance.get_width() - 42, 84))

        for drum in self.drums:
            if drum.owned:
                drum.draw(self.screen, self.font, self.small_font)
        for particle in self.hit_particles:
            alpha = min(255, int(particle["life"] * 360))
            particle_surface = pygame.Surface((particle["size"] * 2, particle["size"] * 2), pygame.SRCALPHA)
            pygame.draw.circle(
                particle_surface,
                (*particle["color"], alpha),
                (particle["size"], particle["size"]),
                particle["size"],
            )
            self.screen.blit(particle_surface, (particle["x"] - particle["size"], particle["y"] - particle["size"]))
        self.draw_tip_coins()
        self.shop.draw(self.screen, self.font, self.small_font, self)

        chapter = LOCATIONS[self.location_level]
        story_box = pygame.Rect(56, 648, 400, 76)
        pygame.draw.rect(self.screen, (29, 37, 39), story_box, border_radius=9)
        pygame.draw.rect(self.screen, (64, 77, 78), story_box, 1, border_radius=9)
        chapter_label = self.chapter_font.render(
            f"KAPITOLA {self.location_level + 1}: {chapter['name'].upper()}",
            True,
            GREEN,
        )
        self.screen.blit(chapter_label, (68, story_box.y + 8))
        lines = []
        line = ""
        for word in chapter["story"].split():
            candidate = f"{line} {word}".strip()
            if self.story_font.size(candidate)[0] > story_box.width - 24 and line:
                lines.append(line)
                line = word
            else:
                line = candidate
        if line:
            lines.append(line)
        for line_index, text in enumerate(lines[:2]):
            self.screen.blit(
                self.story_font.render(text, True, MUTED),
                (68, story_box.y + 34 + line_index * 18),
            )

        self.quest_buttons.clear()
        quest_panel = pygame.Rect(468, 648, 338, 76)
        pygame.draw.rect(self.screen, (29, 37, 39), quest_panel, border_radius=9)
        pygame.draw.rect(self.screen, (64, 77, 78), quest_panel, 1, border_radius=9)
        if self.event_time_left > 0:
            event_text = (
                f"EVENT  {self.event_name.upper()}  ·  "
                f"x{self.event_multiplier:g}  ·  {self.event_time_left:.0f} s"
            )
        else:
            event_text = f"DALŠÍ EVENT ZA {max(0, int(self.next_event_in))} s"
        event_label = self.event_font.render(
            event_text,
            True,
            ACCENT if self.event_time_left > 0 else MUTED,
        )
        if event_label.get_width() > quest_panel.width - 20:
            event_label = pygame.transform.smoothscale(
                event_label,
                (quest_panel.width - 20, event_label.get_height()),
            )
        self.screen.blit(event_label, (quest_panel.x + 10, quest_panel.y + 4))
        for quest_index, (title, progress_key, target, reward) in enumerate(self.get_quests()):
            progress = min(target, self.quest_progress[progress_key])
            quest_key = f"{progress_key}:{target}"
            claimed = quest_key in self.quest_claimed
            quest_rect = pygame.Rect(478, 670 + quest_index * 17, 318, 16)
            ready = progress >= target and not claimed
            pygame.draw.rect(
                self.screen,
                (55, 74, 65) if ready else (39, 49, 51),
                quest_rect,
                border_radius=5,
            )
            quest_text = f"{title}  ·  {progress}/{target}"
            if progress >= target and not claimed:
                quest_text += f"  ·  VYZVEDNOUT {reward} $"
            elif claimed:
                quest_text += "  ·  SPLNĚNO"
            quest_font = self.quest_bold_font if ready else self.quest_font
            label = quest_font.render(
                quest_text,
                True,
                TEXT if progress >= target else MUTED,
            )
            if label.get_width() > quest_rect.width - 12:
                label = pygame.transform.smoothscale(
                    label,
                    (quest_rect.width - 12, label.get_height()),
                )
            self.screen.blit(
                label,
                (quest_rect.x + 7, quest_rect.centery - label.get_height() // 2),
            )
            self.quest_buttons[quest_key] = quest_rect

        if self.notice_timer > 0:
            notice_surface = self.notice_font.render(
                self.notice,
                True,
                ACCENT,
            )
            if notice_surface.get_width() > 385:
                notice_surface = pygame.transform.smoothscale(
                    notice_surface,
                    (385, notice_surface.get_height()),
                )
            self.screen.blit(notice_surface, (408, 87))
        pygame.draw.rect(self.screen, PANEL_LIGHT, self.settings_button, border_radius=6)
        pygame.draw.circle(
            self.screen,
            MUTED,
            (self.settings_button.left + 30, self.settings_button.centery),
            10,
            3,
        )
        pygame.draw.circle(
            self.screen,
            PANEL_LIGHT,
            (self.settings_button.left + 30, self.settings_button.centery),
            4,
        )
        settings_label = self.small_font.render("Nastavení  F10", True, TEXT)
        self.screen.blit(
            settings_label,
            settings_label.get_rect(
                center=(self.settings_button.centerx + 12, self.settings_button.centery),
            ),
        )

        if self.settings_open:
            self.draw_settings()

        if not self.intro_seen:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((8, 12, 14, 225))
            self.screen.blit(overlay, (0, 0))
            card = pygame.Rect(250, 205, 720, 330)
            pygame.draw.rect(self.screen, PANEL, card, border_radius=14)
            pygame.draw.rect(self.screen, ACCENT, card, 3, border_radius=14)
            title = self.title_font.render("TVŮJ PRVNÍ KONCERT", True, TEXT)
            self.screen.blit(title, title.get_rect(center=(card.centerx, card.y + 58)))
            intro_lines = (
                "Začínáš na staré půdě za garáží.",
                "Bubnuješ, vyděláváš a zvyšuješ úroveň celé sestavy.",
                "Odemkývej parky, kluby, staveniště a nakonec festival.",
                "Najmi manažera, splň úkoly a chytej náhodné bonusové eventy.",
            )
            y = card.y + 110
            for line in intro_lines:
                rendered = self.font.render(line, True, MUTED)
                self.screen.blit(rendered, rendered.get_rect(center=(card.centerx, y)))
                y += 38
            start = pygame.Rect(card.x + 170, card.bottom - 62, 380, 42)
            pygame.draw.rect(self.screen, GREEN, start, border_radius=8)
            start_label = self.font.render("Začít hrát  (ENTER / klik)", True, BACKGROUND)
            self.screen.blit(start_label, start_label.get_rect(center=start.center))

        display_width, display_height = self.display.get_size()
        scale = min(display_width / WIDTH, display_height / HEIGHT)
        rendered_width = int(WIDTH * scale)
        rendered_height = int(HEIGHT * scale)
        scaled_screen = pygame.transform.smoothscale(
            self.screen,
            (rendered_width, rendered_height),
        )
        self.display.fill((0, 0, 0))
        self.display.blit(
            scaled_screen,
            ((display_width - rendered_width) // 2, (display_height - rendered_height) // 2),
        )
        pygame.display.flip()

    def run(self):
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            for event in pygame.event.get():
                self.handle_event(event)
            self.update(dt)
            self.draw()
        self.save_game()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    GameManager().run()
