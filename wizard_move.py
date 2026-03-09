from __future__ import annotations

import math
from pathlib import Path
import random

import arcade

SCREEN_WIDTH = 900
SCREEN_HEIGHT = 650
SCREEN_TITLE = "Wizard Dodge (Arcade)"

PLAYER_SPEED = 300
ENEMY_MIN_SPEED = 160
ENEMY_MAX_SPEED = 280
ENEMY_SPAWN_INTERVAL = 0.65
ENEMY_COUNT = 8
WIZARD_SCALE = 0.10
TRAVELER_SCALE = 0.10
PALADIN_SCALE = 0.08
HALF_ORC_SCALE = 0.06
HEALER_SCALE = 0.07
BARD_SCALE = 0.07
PLAYER_HITBOX_PADDING = 8
ENEMY_HITBOX_PADDING = 6
MAX_HEALTH = 100
COLLISION_DAMAGE = 20
HIT_COOLDOWN_SECONDS = 0.7
SHELTER_WIDTH = 280
SHELTER_HEIGHT = 130
SHELTER_BOTTOM = 20
SHELTER_DURATION_SECONDS = 3.5
SOCCER_FIELD_DISTANCE_M = 105.0
PIXELS_PER_METER = 8.0
SHELTER_UNLOCK_DISTANCE_M = SOCCER_FIELD_DISTANCE_M / 2
SOCCER_FIELD_WIDTH_M = 68.0
MINIMAP_WIDTH = 220
MINIMAP_HEIGHT = 120
MINIMAP_MARGIN = 18
SECTION_TITLES = ["Travel", "Trained By Mentor", "Final Battle"]
SECTION_TRANSITION_SECONDS = 2.0
TRAINING_DUMMY_COUNT = 4
PROJECTILE_SPEED = 580
DUMMY_MAX_HP = 100
PARTY_MEMBER_MAX_HP = 120
BOSS_MAX_HP = 620
BOSS_ATTACK_MIN = 22
BOSS_ATTACK_MAX = 38
BOSS_REGEN_THRESHOLD_RATIO = 0.5
BOSS_REGEN_CAP_RATIO = 0.75
HERO_ABILITIES = {
    "Wizard": "Arcane Burst",
    "Archer": "Double Shot",
    "Paladin": "Holy Smite",
    "Half-Orc": "Berserker Slam",
    "Healer": "Renewing Light",
    "Half-Elf Bard": "Battle Anthem",
}
HERO_ABILITIES_2 = {
    "Wizard": "Meteor Shower",
    "Archer": "Piercing Rain",
    "Paladin": "Guardian Oath",
    "Half-Orc": "War Cry",
    "Healer": "Sanctuary Pulse",
    "Half-Elf Bard": "Echo Crescendo",
}
PALADIN_MELEE_RANGE_METERS = 2.0
PALADIN_MELEE_RANGE_PIXELS = PALADIN_MELEE_RANGE_METERS * PIXELS_PER_METER
PALADIN_SWING_EFFECT_SECONDS = 0.15
HALF_ORC_SHIELD_EFFECT_SECONDS = 0.25
POISON_INITIAL_DAMAGE_RATIO = 0.8
POISON_FINISH_DELAY_SECONDS = 1.2
POISON_AOE_RADIUS_METERS = 2.0
POISON_AOE_RADIUS_PIXELS = POISON_AOE_RADIUS_METERS * PIXELS_PER_METER
BARD_MELODY_RANGE_METERS = 10.6
BARD_MELODY_RANGE_PIXELS = BARD_MELODY_RANGE_METERS * PIXELS_PER_METER
BARD_MELODY_EFFECT_SECONDS = 0.2
CHARACTERS = [
    ("Wizard", "male_wizard.png", WIZARD_SCALE),
    ("Archer", "fantasy traveler arc.png", TRAVELER_SCALE),
    ("Paladin", "fantasy paladin trav.png", PALADIN_SCALE),
    ("Half-Orc", "half-orc traveler wi.png", HALF_ORC_SCALE),
    ("Healer", "attractive fantasy h.png", HEALER_SCALE),
    ("Half-Elf Bard", "half-elf bard travel.png", BARD_SCALE),
]


class WizardGame(arcade.Window):
    def __init__(self) -> None:
        super().__init__(SCREEN_WIDTH, SCREEN_HEIGHT, SCREEN_TITLE)

        self.player_list = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()
        self.dummy_list = arcade.SpriteList()
        self.projectile_list = arcade.SpriteList()
        self.player_sprite: arcade.Sprite | None = None

        self.keys_pressed: set[int] = set()
        self.score = 0
        self.bonus_score = 0
        self.elapsed_time = 0.0
        self.game_over = False
        self.game_completed = False
        self.spawn_timer = 0.0
        self.health = MAX_HEALTH
        self.hit_cooldown = 0.0
        self.distance_traveled_m = 0.0
        self.shelter_activated = False
        self.shelter_time_left = 0.0
        self.character_index = 0
        self.selecting_character = True
        self.section_index = 0
        self.section_transition_time_left = 0.0
        self.completion_message = ""
        self.melee_effect_time_left = 0.0
        self.melee_effect_center = (0.0, 0.0)
        self.melee_effect_radius = PALADIN_MELEE_RANGE_PIXELS
        self.shield_effect_time_left = 0.0
        self.shield_effect_center = (0.0, 0.0)
        self.shield_effect_radius = 26.0
        self.poison_effect_time_left = 0.0
        self.poison_effect_center = (0.0, 0.0)
        self.poison_effect_radius = POISON_AOE_RADIUS_PIXELS
        self.melody_effect_time_left = 0.0
        self.melody_effect_center = (0.0, 0.0)
        self.melody_effect_radius = BARD_MELODY_RANGE_PIXELS
        self.party_members: list[dict[str, int | str]] = []
        self.boss_hp = BOSS_MAX_HP
        self.battle_turn_index = 0
        self.battle_round = 1
        self.battle_wait_timer = 0.0
        self.battle_waiting_for_boss = False
        self.battle_message = ""
        self.boss_regen_used = False

        arcade.set_background_color(arcade.color.DARK_MIDNIGHT_BLUE)

    def _load_player_sprite(self) -> arcade.Sprite:
        _, filename, scale = CHARACTERS[self.character_index]
        image_path = Path(__file__).with_name(filename)
        if image_path.exists():
            return arcade.Sprite(str(image_path), scale=scale)

        # Fallback so the game always runs even if the image is moved.
        sprite = arcade.SpriteSolidColor(width=46, height=64, color=arcade.color.SKY_BLUE)
        return sprite

    def _is_padded_collision(self, player: arcade.Sprite, enemy: arcade.Sprite) -> bool:
        player_half_w = max(4.0, (player.width / 2) - PLAYER_HITBOX_PADDING)
        player_half_h = max(4.0, (player.height / 2) - PLAYER_HITBOX_PADDING)
        enemy_half_w = max(4.0, (enemy.width / 2) - ENEMY_HITBOX_PADDING)
        enemy_half_h = max(4.0, (enemy.height / 2) - ENEMY_HITBOX_PADDING)

        x_overlap = abs(player.center_x - enemy.center_x) <= (player_half_w + enemy_half_w)
        y_overlap = abs(player.center_y - enemy.center_y) <= (player_half_h + enemy_half_h)
        return x_overlap and y_overlap

    def _spawn_enemy(self) -> None:
        enemy = arcade.SpriteSolidColor(38, 38, arcade.color.RADICAL_RED)
        self._reset_enemy(enemy)
        self.enemy_list.append(enemy)

    def _get_shelter_bounds(self) -> tuple[float, float, float, float]:
        left = (SCREEN_WIDTH - SHELTER_WIDTH) / 2
        right = left + SHELTER_WIDTH
        bottom = SHELTER_BOTTOM
        top = bottom + SHELTER_HEIGHT
        return left, right, bottom, top

    def _enemy_touches_shelter(self, enemy: arcade.Sprite) -> bool:
        shelter_left, shelter_right, shelter_bottom, shelter_top = self._get_shelter_bounds()
        return not (
            enemy.right < shelter_left
            or enemy.left > shelter_right
            or enemy.top < shelter_bottom
            or enemy.bottom > shelter_top
        )

    def _random_enemy_x(self, avoid_shelter: bool = False) -> float:
        if not avoid_shelter:
            return random.randint(30, SCREEN_WIDTH - 30)

        shelter_left, shelter_right, _, _ = self._get_shelter_bounds()
        for _ in range(20):
            x = random.randint(30, SCREEN_WIDTH - 30)
            if x < shelter_left - 20 or x > shelter_right + 20:
                return x
        return random.randint(30, SCREEN_WIDTH - 30)

    def _reset_enemy(self, enemy: arcade.Sprite, avoid_shelter: bool = False) -> None:
        enemy.center_x = self._random_enemy_x(avoid_shelter)
        enemy.center_y = SCREEN_HEIGHT + random.randint(20, 180)
        enemy.change_y = -random.uniform(ENEMY_MIN_SPEED, ENEMY_MAX_SPEED)

    def _is_shelter_unlocked(self) -> bool:
        return self.distance_traveled_m >= SHELTER_UNLOCK_DISTANCE_M

    def _is_shelter_active(self) -> bool:
        return self.shelter_time_left > 0.0

    def _current_section_title(self) -> str:
        return SECTION_TITLES[self.section_index]

    def _coord_to_float(self, value: float | tuple[float, float], axis: int = 0) -> float:
        if isinstance(value, tuple):
            return float(value[axis if axis < len(value) else 0])
        return float(value)

    def _setup_training_dummies(self) -> None:
        self.dummy_list = arcade.SpriteList()
        positions = [
            (140, 540),
            (SCREEN_WIDTH - 140, 540),
            (190, 350),
            (SCREEN_WIDTH - 190, 350),
        ]
        for x, y in positions[:TRAINING_DUMMY_COUNT]:
            dummy = arcade.SpriteSolidColor(30, 70, arcade.color.WOOD_BROWN)
            dummy.center_x = x
            dummy.center_y = y
            dummy.hp = DUMMY_MAX_HP
            dummy.poison_time_left = 0.0
            dummy.poison_pending_damage = 0
            self.dummy_list.append(dummy)

    def _damage_dummy(self, dummy: arcade.Sprite, amount: int) -> None:
        hp = getattr(dummy, "hp", DUMMY_MAX_HP)
        hp -= amount
        if hp <= 0:
            dummy.remove_from_sprite_lists()
            self.bonus_score += 40
        else:
            dummy.hp = hp

    def _apply_poison_aoe(self, center_x: float, center_y: float) -> None:
        self.poison_effect_time_left = POISON_FINISH_DELAY_SECONDS
        self.poison_effect_center = (center_x, center_y)
        self.poison_effect_radius = POISON_AOE_RADIUS_PIXELS

        immediate_damage = max(1, int(round(DUMMY_MAX_HP * POISON_INITIAL_DAMAGE_RATIO)))
        delayed_damage = max(1, DUMMY_MAX_HP - immediate_damage)

        for dummy in self.dummy_list:
            distance = math.hypot(dummy.center_x - center_x, dummy.center_y - center_y)
            if distance <= POISON_AOE_RADIUS_PIXELS:
                current_hp = getattr(dummy, "hp", DUMMY_MAX_HP)
                # Keep target alive for delayed poison tick when possible.
                first_hit = min(immediate_damage, max(0, current_hp - 1)) if current_hp > 1 else current_hp
                self._damage_dummy(dummy, first_hit)

                if dummy in self.dummy_list:
                    dummy.poison_time_left = POISON_FINISH_DELAY_SECONDS
                    dummy.poison_pending_damage = delayed_damage

    def _setup_final_battle(self) -> None:
        role_attacks = [34, 30, 38, 32, 24, 28]
        self.party_members = []
        for (name, _, _), attack in zip(CHARACTERS, role_attacks):
            self.party_members.append(
                {
                    "name": name,
                    "hp": PARTY_MEMBER_MAX_HP,
                    "max_hp": PARTY_MEMBER_MAX_HP,
                    "attack": attack,
                    "ability": HERO_ABILITIES.get(name, "Special"),
                    "ability_2": HERO_ABILITIES_2.get(name, "Special II"),
                    "attack_bonus": 0,
                }
            )

        self.boss_hp = BOSS_MAX_HP
        self.battle_turn_index = 0
        self.battle_round = 1
        self.battle_wait_timer = 0.0
        self.battle_waiting_for_boss = False
        self.boss_regen_used = False
        self._set_battle_prompt()

    def _set_battle_prompt(self) -> None:
        if not self.party_members:
            self.battle_message = ""
            return
        active_name = str(self.party_members[self.battle_turn_index]["name"])
        self.battle_message = (
            f"Round {self.battle_round}: {active_name}'s turn. "
            "Choose: [1] Attack  [2] Heal  [3] Check Stats  [4] Special  [5] Special II"
        )

    def _try_boss_regen(self) -> str:
        if self.boss_regen_used or self.boss_hp <= 0:
            return ""

        if self.boss_hp >= int(BOSS_MAX_HP * BOSS_REGEN_THRESHOLD_RATIO):
            return ""

        regen_cap = int(BOSS_MAX_HP * BOSS_REGEN_CAP_RATIO)
        if self.boss_hp >= regen_cap:
            return ""

        regen_amount = random.randint(20, max(20, regen_cap - self.boss_hp))
        regen_amount = min(regen_amount, regen_cap - self.boss_hp)
        self.boss_hp += regen_amount
        self.boss_regen_used = True
        return f" Dark Titan regenerates {regen_amount} HP and surges to {self.boss_hp}/{BOSS_MAX_HP}!"

    def _all_party_defeated(self) -> bool:
        return not any(int(member["hp"]) > 0 for member in self.party_members)

    def _next_alive_party_index(self, start_index: int) -> int:
        if not self.party_members:
            return -1

        count = len(self.party_members)
        for offset in range(count):
            idx = (start_index + offset) % count
            if int(self.party_members[idx]["hp"]) > 0:
                return idx
        return -1

    def _end_player_turn(self) -> None:
        if self.boss_hp <= 0:
            self.game_completed = True
            self.completion_message = "All heroes united and defeated the boss! Press R to restart"
            self.bonus_score += 200
            return

        next_idx = self._next_alive_party_index(self.battle_turn_index + 1)
        if next_idx == -1:
            self.game_over = True
            return

        if next_idx <= self.battle_turn_index:
            self.battle_waiting_for_boss = True
            self.battle_wait_timer = 0.7
            self.battle_message = "Boss turn: the Dark Titan raises its weapon..."
        else:
            self.battle_turn_index = next_idx
            self._set_battle_prompt()

    def _player_check_stats(self) -> None:
        if self.section_index != 2 or self.battle_waiting_for_boss or self.game_over or self.game_completed:
            return

        if not self.party_members:
            return

        actor = self.party_members[self.battle_turn_index]
        if int(actor["hp"]) <= 0:
            self._end_player_turn()
            return

        # Show a short stat snapshot without spending the hero's turn.
        lowest_member = min(self.party_members, key=lambda m: int(m["hp"]))
        self.battle_message = (
            f"Stats: Boss {self.boss_hp}/{BOSS_MAX_HP} HP | "
            f"Lowest Ally {lowest_member['name']} {lowest_member['hp']}/{lowest_member['max_hp']} HP | "
            f"{actor['name']} atk {actor['attack']} ({actor['ability']} / {actor['ability_2']}). "
            "Choose: [1] Attack  [2] Heal  [3] Check Stats  [4] Special  [5] Special II"
        )

    def _player_attack_boss(self) -> None:
        if self.section_index != 2 or self.battle_waiting_for_boss or self.game_over or self.game_completed:
            return

        if not self.party_members:
            return

        attacker = self.party_members[self.battle_turn_index]
        if int(attacker["hp"]) <= 0:
            self._end_player_turn()
            return

        base_attack = int(attacker["attack"])
        bonus_attack = int(attacker.get("attack_bonus", 0))
        if bonus_attack > 0:
            attacker["attack_bonus"] = 0

        damage = max(8, random.randint(base_attack - 6, base_attack + 8) + bonus_attack)
        name = str(attacker["name"])

        self.boss_hp = max(0, self.boss_hp - damage)
        regen_text = self._try_boss_regen()
        self.bonus_score += 8
        self.battle_message = f"{name} attacks for {damage} damage.{regen_text}"
        self._end_player_turn()

    def _player_use_special_ability(self) -> None:
        if self.section_index != 2 or self.battle_waiting_for_boss or self.game_over or self.game_completed:
            return

        if not self.party_members:
            return

        attacker = self.party_members[self.battle_turn_index]
        if int(attacker["hp"]) <= 0:
            self._end_player_turn()
            return

        name = str(attacker["name"])
        base_attack = int(attacker["attack"])
        bonus_attack = int(attacker.get("attack_bonus", 0))
        if bonus_attack > 0:
            attacker["attack_bonus"] = 0

        damage = 0
        detail = str(attacker.get("ability", "Special"))

        if name == "Wizard":
            damage = max(12, random.randint(base_attack + 10, base_attack + 24) + bonus_attack)
            detail = "Arcane Burst"
        elif name == "Archer":
            hit_one = max(6, random.randint(base_attack - 10, base_attack - 2) + bonus_attack)
            hit_two = max(6, random.randint(base_attack - 10, base_attack - 2))
            damage = hit_one + hit_two
            detail = f"Double Shot ({hit_one}+{hit_two})"
        elif name == "Paladin":
            damage = max(10, random.randint(base_attack + 2, base_attack + 12) + bonus_attack)
            heal_self = random.randint(8, 14)
            attacker["hp"] = min(int(attacker["max_hp"]), int(attacker["hp"]) + heal_self)
            detail = f"Holy Smite (+{heal_self} self HP)"
        elif name == "Half-Orc":
            damage = max(14, random.randint(base_attack + 6, base_attack + 22) + bonus_attack)
            detail = "Berserker Slam"
        elif name == "Healer":
            damage = max(8, random.randint(base_attack - 4, base_attack + 6) + bonus_attack)
            total_heal = 0
            for member in self.party_members:
                if int(member["hp"]) > 0:
                    heal = random.randint(4, 8)
                    member["hp"] = min(int(member["max_hp"]), int(member["hp"]) + heal)
                    total_heal += heal
            detail = f"Renewing Light (+{total_heal} team HP)"
        else:
            damage = max(8, random.randint(base_attack - 2, base_attack + 8) + bonus_attack)
            next_idx = self._next_alive_party_index(self.battle_turn_index + 1)
            if next_idx != -1 and next_idx != self.battle_turn_index:
                next_member = self.party_members[next_idx]
                next_member["attack_bonus"] = int(next_member.get("attack_bonus", 0)) + 8
                detail = f"Battle Anthem (+8 atk to {next_member['name']})"
            else:
                detail = "Battle Anthem"

        self.boss_hp = max(0, self.boss_hp - damage)
        regen_text = self._try_boss_regen()
        self.bonus_score += 12
        self.battle_message = f"{name} uses {detail} for {damage} damage!{regen_text}"
        self._end_player_turn()

    def _player_use_special_ability_two(self) -> None:
        if self.section_index != 2 or self.battle_waiting_for_boss or self.game_over or self.game_completed:
            return

        if not self.party_members:
            return

        attacker = self.party_members[self.battle_turn_index]
        if int(attacker["hp"]) <= 0:
            self._end_player_turn()
            return

        name = str(attacker["name"])
        base_attack = int(attacker["attack"])
        bonus_attack = int(attacker.get("attack_bonus", 0))
        if bonus_attack > 0:
            attacker["attack_bonus"] = 0

        damage = 0
        detail = str(attacker.get("ability_2", "Special II"))

        if name == "Wizard":
            hits = [max(5, random.randint(base_attack - 8, base_attack - 1)) for _ in range(3)]
            damage = sum(hits) + bonus_attack
            detail = f"Meteor Shower ({'+'.join(str(h) for h in hits)})"
        elif name == "Archer":
            damage = max(10, random.randint(base_attack + 4, base_attack + 14) + bonus_attack)
            pierce = max(6, random.randint(6, 12))
            damage += pierce
            detail = f"Piercing Rain (+{pierce} pierce)"
        elif name == "Paladin":
            damage = max(8, random.randint(base_attack, base_attack + 8) + bonus_attack)
            for member in self.party_members:
                if int(member["hp"]) > 0:
                    member["hp"] = min(int(member["max_hp"]), int(member["hp"]) + 10)
            detail = "Guardian Oath (+10 HP all allies)"
        elif name == "Half-Orc":
            damage = max(12, random.randint(base_attack + 8, base_attack + 18) + bonus_attack)
            self.health = min(MAX_HEALTH, self.health + 8)
            detail = "War Cry (+team morale)"
        elif name == "Healer":
            damage = max(6, random.randint(base_attack - 6, base_attack + 4) + bonus_attack)
            lowest = min(self.party_members, key=lambda m: int(m["hp"]))
            lowest["hp"] = min(int(lowest["max_hp"]), int(lowest["hp"]) + 28)
            detail = f"Sanctuary Pulse (+28 HP to {lowest['name']})"
        else:
            damage = max(10, random.randint(base_attack + 2, base_attack + 10) + bonus_attack)
            for member in self.party_members:
                if int(member["hp"]) > 0 and member is not attacker:
                    member["attack_bonus"] = int(member.get("attack_bonus", 0)) + 5
            detail = "Echo Crescendo (+5 atk to allies)"

        self.boss_hp = max(0, self.boss_hp - damage)
        regen_text = self._try_boss_regen()
        self.bonus_score += 14
        self.battle_message = f"{name} uses {detail} for {damage} damage!{regen_text}"
        self._end_player_turn()

    def _player_heal_party(self) -> None:
        if self.section_index != 2 or self.battle_waiting_for_boss or self.game_over or self.game_completed:
            return

        if not self.party_members:
            return

        healer = self.party_members[self.battle_turn_index]
        if int(healer["hp"]) <= 0:
            self._end_player_turn()
            return

        alive_members = [member for member in self.party_members if int(member["hp"]) > 0]
        if not alive_members:
            self.game_over = True
            return

        target = min(alive_members, key=lambda member: int(member["hp"]) / max(1, int(member["max_hp"])))
        heal_amount = random.randint(14, 24)
        target["hp"] = min(int(target["max_hp"]), int(target["hp"]) + heal_amount)
        self.bonus_score += 6
        self.battle_message = (
            f"{healer['name']} restores {heal_amount} HP to {target['name']}!"
        )
        self._end_player_turn()

    def _boss_take_turn(self) -> None:
        if self.section_index != 2 or self.game_over or self.game_completed:
            return

        living_indexes = [idx for idx, member in enumerate(self.party_members) if int(member["hp"]) > 0]
        if not living_indexes:
            self.game_over = True
            return

        target_index = random.choice(living_indexes)
        target = self.party_members[target_index]
        damage = random.randint(BOSS_ATTACK_MIN, BOSS_ATTACK_MAX)
        target["hp"] = max(0, int(target["hp"]) - damage)

        if self._all_party_defeated():
            self.game_over = True
            self.completion_message = "The party fell to the Dark Titan. Press R to restart"
            return

        self.battle_round += 1
        next_idx = self._next_alive_party_index(0)
        self.battle_turn_index = max(0, next_idx)
        self.battle_waiting_for_boss = False

        self.battle_message = (
            f"Dark Titan hits {target['name']} for {damage}. "
            f"Round {self.battle_round} begins."
        )
        self._set_battle_prompt()

    def _fire_weapon(self) -> None:
        if self.player_sprite is None or self.section_index != 1:
            return

        # Paladin uses a close-range 360-degree sword swing with a 2m radius.
        if self.character_index == 2:
            melee_radius = max(
                PALADIN_MELEE_RANGE_PIXELS,
                self.player_sprite.width * 1.2,
                self.player_sprite.height * 1.2,
            )
            self.melee_effect_time_left = PALADIN_SWING_EFFECT_SECONDS
            self.melee_effect_center = (self.player_sprite.center_x, self.player_sprite.center_y)
            self.melee_effect_radius = melee_radius

            hit_dummies = []
            for dummy in self.dummy_list:
                distance = math.hypot(
                    dummy.center_x - self.player_sprite.center_x,
                    dummy.center_y - self.player_sprite.center_y,
                )
                if distance <= melee_radius:
                    hit_dummies.append(dummy)

            for dummy in hit_dummies:
                self._damage_dummy(dummy, DUMMY_MAX_HP)
            return

        # Half-Orc uses a defensive shield bash that removes half HP each hit.
        if self.character_index == 3:
            shield_radius = max(24.0, self.player_sprite.width * 1.05, self.player_sprite.height * 1.05)
            self.shield_effect_time_left = HALF_ORC_SHIELD_EFFECT_SECONDS
            self.shield_effect_center = (self.player_sprite.center_x, self.player_sprite.center_y)
            self.shield_effect_radius = shield_radius

            hit_dummies = []
            for dummy in self.dummy_list:
                distance = math.hypot(
                    dummy.center_x - self.player_sprite.center_x,
                    dummy.center_y - self.player_sprite.center_y,
                )
                if distance <= shield_radius:
                    hit_dummies.append(dummy)

            for dummy in hit_dummies:
                # Half damage: requires two shield hits to break a dummy.
                self._damage_dummy(dummy, DUMMY_MAX_HP // 2)
            return

        # Healer throws poison agent that does 80% now + 20% after 1.2 seconds.
        if self.character_index == 4:
            projectile = arcade.SpriteSolidColor(14, 14, arcade.color.BRIGHT_GREEN)
            projectile.center_x = self.player_sprite.center_x
            projectile.center_y = self.player_sprite.top + 12
            projectile.change_y = PROJECTILE_SPEED * 0.95
            projectile.kind = "poison"
            self.projectile_list.append(projectile)
            return

        # Half-Elf Bard plays an instrument pulse: subtle but full damage at very close range.
        if self.character_index == 5:
            melody_radius = max(BARD_MELODY_RANGE_PIXELS, self.player_sprite.width * 0.7)
            self.melody_effect_time_left = BARD_MELODY_EFFECT_SECONDS
            self.melody_effect_center = (self.player_sprite.center_x, self.player_sprite.center_y)
            self.melody_effect_radius = melody_radius

            hit_dummies = []
            for dummy in self.dummy_list:
                distance = math.hypot(
                    dummy.center_x - self.player_sprite.center_x,
                    dummy.center_y - self.player_sprite.center_y,
                )
                if distance <= melody_radius:
                    hit_dummies.append(dummy)

            for dummy in hit_dummies:
                self._damage_dummy(dummy, DUMMY_MAX_HP)
            return

        projectile_color = arcade.color.CYAN if self.character_index == 0 else arcade.color.GOLD
        projectile = arcade.SpriteSolidColor(12, 20, projectile_color)
        projectile.center_x = self.player_sprite.center_x
        projectile.center_y = self.player_sprite.top + 12
        projectile.change_y = PROJECTILE_SPEED
        projectile.kind = "normal"
        self.projectile_list.append(projectile)

    def _begin_section(self, section_index: int) -> None:
        self.section_index = section_index
        self.distance_traveled_m = 0.0
        self.shelter_activated = False
        self.shelter_time_left = 0.0
        self.spawn_timer = 0.0
        self.keys_pressed.clear()
        self.projectile_list = arcade.SpriteList()
        self.dummy_list = arcade.SpriteList()
        self.melee_effect_time_left = 0.0
        self.melee_effect_radius = PALADIN_MELEE_RANGE_PIXELS
        self.shield_effect_time_left = 0.0
        self.poison_effect_time_left = 0.0
        self.melody_effect_time_left = 0.0

        if self.player_sprite is None:
            self.player_sprite = self._load_player_sprite()
            self.player_list = arcade.SpriteList()
            self.player_list.append(self.player_sprite)

        self.player_sprite.position = (SCREEN_WIDTH // 2, 80)

        if section_index == 0:
            self.enemy_list = arcade.SpriteList()
            for _ in range(ENEMY_COUNT):
                self._spawn_enemy()
        elif section_index == 1:
            self.enemy_list = arcade.SpriteList()
            self._setup_training_dummies()
        else:
            self.enemy_list = arcade.SpriteList()
            self.dummy_list = arcade.SpriteList()
            self.projectile_list = arcade.SpriteList()
            self._setup_final_battle()

    def setup(self) -> None:
        self.player_list = arcade.SpriteList()
        self.enemy_list = arcade.SpriteList()
        self.keys_pressed.clear()

        self.score = 0
        self.bonus_score = 0
        self.elapsed_time = 0.0
        self.spawn_timer = 0.0
        self.game_over = False
        self.game_completed = False
        self.health = MAX_HEALTH
        self.hit_cooldown = 0.0
        self.section_index = 0
        self.section_transition_time_left = 0.0
        self.completion_message = ""
        self._begin_section(0)

    def on_draw(self) -> None:
        self.clear()

        if self.selecting_character:
            arcade.draw_text(
                "Choose Your Character",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 + 80,
                arcade.color.WHITE,
                38,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press 1 for Wizard",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 + 20,
                arcade.color.LIGHT_SKY_BLUE,
                24,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press 2 for Archer",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 20,
                arcade.color.LIGHT_SKY_BLUE,
                24,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press 3 for Paladin",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 60,
                arcade.color.LIGHT_SKY_BLUE,
                24,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press 4 for Half-Orc",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 100,
                arcade.color.LIGHT_SKY_BLUE,
                24,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press 5 for Healer",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 140,
                arcade.color.LIGHT_SKY_BLUE,
                24,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press 6 for Half-Elf Bard",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 180,
                arcade.color.LIGHT_SKY_BLUE,
                24,
                anchor_x="center",
            )
            return

        shelter_left, shelter_right, shelter_bottom, shelter_top = self._get_shelter_bounds()
        shelter_active = self._is_shelter_active()
        if shelter_active:
            arcade.draw_lbwh_rectangle_filled(
                shelter_left,
                shelter_bottom,
                SHELTER_WIDTH,
                SHELTER_HEIGHT,
                (80, 180, 220),
            )
            arcade.draw_lbwh_rectangle_outline(
                shelter_left,
                shelter_bottom,
                SHELTER_WIDTH,
                SHELTER_HEIGHT,
                arcade.color.ALICE_BLUE,
                2,
            )

        self.player_list.draw()
        self.enemy_list.draw()
        self.dummy_list.draw()
        self.projectile_list.draw()
        if self.section_index == 1 and self.melee_effect_time_left > 0.0:
            arcade.draw_circle_outline(
                self.melee_effect_center[0],
                self.melee_effect_center[1],
                self.melee_effect_radius,
                arcade.color.GOLD,
                3,
            )
        if self.section_index == 1 and self.shield_effect_time_left > 0.0:
            arcade.draw_circle_outline(
                self.shield_effect_center[0],
                self.shield_effect_center[1],
                self.shield_effect_radius,
                arcade.color.SILVER,
                4,
            )
        if self.section_index == 1 and self.poison_effect_time_left > 0.0:
            arcade.draw_circle_outline(
                self.poison_effect_center[0],
                self.poison_effect_center[1],
                self.poison_effect_radius,
                arcade.color.BRIGHT_GREEN,
                3,
            )
        if self.section_index == 1 and self.melody_effect_time_left > 0.0:
            arcade.draw_circle_outline(
                self.melody_effect_center[0],
                self.melody_effect_center[1],
                self.melody_effect_radius,
                arcade.color.LIGHT_GRAY,
                2,
            )

        if self.section_index == 1:
            for dummy in self.dummy_list:
                hp = getattr(dummy, "hp", DUMMY_MAX_HP)
                hp_ratio = max(0.0, hp / DUMMY_MAX_HP)
                bar_w = 34
                bar_h = 5
                bar_x = dummy.center_x - (bar_w / 2)
                bar_y = dummy.top + 6
                arcade.draw_lbwh_rectangle_filled(bar_x, bar_y, bar_w, bar_h, arcade.color.DARK_SLATE_GRAY)
                arcade.draw_lbwh_rectangle_filled(bar_x, bar_y, bar_w * hp_ratio, bar_h, arcade.color.APPLE_GREEN)
                arcade.draw_lbwh_rectangle_outline(bar_x, bar_y, bar_w, bar_h, arcade.color.WHITE, 1)

        # Health bar background and fill.
        bar_x = 18
        bar_y = SCREEN_HEIGHT - 60
        bar_width = 220
        bar_height = 18
        arcade.draw_lbwh_rectangle_filled(bar_x, bar_y, bar_width, bar_height, arcade.color.DARK_SLATE_GRAY)
        health_ratio = max(0.0, self.health / MAX_HEALTH)
        fill_color = arcade.color.APPLE_GREEN if health_ratio > 0.4 else arcade.color.ORANGE_RED
        arcade.draw_lbwh_rectangle_filled(bar_x, bar_y, bar_width * health_ratio, bar_height, fill_color)
        arcade.draw_lbwh_rectangle_outline(bar_x, bar_y, bar_width, bar_height, arcade.color.WHITE, 2)

        arcade.draw_text(
            f"Score: {self.score}",
            18,
            SCREEN_HEIGHT - 90,
            arcade.color.WHITE,
            18,
        )
        arcade.draw_text(
            f"HP: {self.health}/{MAX_HEALTH}",
            18,
            SCREEN_HEIGHT - 36,
            arcade.color.WHITE,
            16,
        )
        arcade.draw_text(
            f"Character: {CHARACTERS[self.character_index][0]}",
            18,
            SCREEN_HEIGHT - 136,
            arcade.color.WHITE,
            14,
        )
        arcade.draw_text(
            f"Distance: {self.distance_traveled_m:.1f}m / {SOCCER_FIELD_DISTANCE_M:.0f}m"
            if self.section_index < 2
            else f"Boss HP: {self.boss_hp}/{BOSS_MAX_HP}",
            18,
            SCREEN_HEIGHT - 114,
            arcade.color.WHITE,
            16,
        )
        arcade.draw_text(
            f"Section: {self._current_section_title()}",
            18,
            SCREEN_HEIGHT - 160,
            arcade.color.LIGHT_SKY_BLUE,
            14,
        )

        if self.section_index == 1:
            arcade.draw_text(
                f"Dummies Left: {len(self.dummy_list)}",
                260,
                SCREEN_HEIGHT - 114,
                arcade.color.WHITE,
                16,
            )
            if self.character_index == 0:
                weapon_name = "Spell"
            elif self.character_index == 2:
                weapon_name = "Sword Swing (360, 2m)"
            elif self.character_index == 3:
                weapon_name = "Shield Bash (half HP)"
            elif self.character_index == 4:
                weapon_name = "Poison Agent (80% + 20% in 1.2s, 360 AoE)"
            elif self.character_index == 5:
                weapon_name = "Instrument Pulse (close range, full HP)"
            else:
                weapon_name = "Arrow"
            arcade.draw_text(
                f"Press Z to fire {weapon_name}",
                260,
                SCREEN_HEIGHT - 136,
                arcade.color.LIGHT_SKY_BLUE,
                14,
            )
        elif self.section_index == 2:
            active_member = self.party_members[self.battle_turn_index] if self.party_members else None
            active_name = str(active_member["name"]) if active_member is not None else "-"
            arcade.draw_text(
                f"Round: {self.battle_round}  Active Hero: {active_name}",
                260,
                SCREEN_HEIGHT - 114,
                arcade.color.WHITE,
                16,
            )
            arcade.draw_text(
                "Pokemon-Style Commands: 1 Attack  2 Heal  3 Check Stats  4 Special  5 Special II",
                260,
                SCREEN_HEIGHT - 136,
                arcade.color.LIGHT_SKY_BLUE,
                14,
            )
            arcade.draw_text(
                self.battle_message,
                260,
                SCREEN_HEIGHT - 158,
                arcade.color.GOLD,
                13,
            )

        if self.section_index < 2:
            distance_ratio = min(1.0, self.distance_traveled_m / SOCCER_FIELD_DISTANCE_M)
            distance_bar_x = 260
            distance_bar_y = SCREEN_HEIGHT - 60
            distance_bar_width = 300
            distance_bar_height = 18
            arcade.draw_lbwh_rectangle_filled(
                distance_bar_x,
                distance_bar_y,
                distance_bar_width,
                distance_bar_height,
                arcade.color.DARK_SLATE_GRAY,
            )
            arcade.draw_lbwh_rectangle_filled(
                distance_bar_x,
                distance_bar_y,
                distance_bar_width * distance_ratio,
                distance_bar_height,
                arcade.color.LIGHT_SKY_BLUE,
            )
            arcade.draw_lbwh_rectangle_outline(
                distance_bar_x,
                distance_bar_y,
                distance_bar_width,
                distance_bar_height,
                arcade.color.WHITE,
                2,
            )
            if shelter_active:
                shelter_label = f"Shelter Zone ({self.shelter_time_left:.1f}s)"
                shelter_color = arcade.color.ALICE_BLUE
            elif self.shelter_activated:
                shelter_label = "Shelter Expired"
                shelter_color = arcade.color.GRAY
            else:
                shelter_label = f"Shelter Unlocks At {SHELTER_UNLOCK_DISTANCE_M:.1f}m"
                shelter_color = arcade.color.LIGHT_GRAY
            arcade.draw_text(
                shelter_label,
                (shelter_left + shelter_right) / 2,
                shelter_top + 8,
                shelter_color,
                14,
                anchor_x="center",
            )

        if self.player_sprite is not None and self.section_index < 2:
            map_x = SCREEN_WIDTH - MINIMAP_WIDTH - MINIMAP_MARGIN
            map_y = SCREEN_HEIGHT - MINIMAP_HEIGHT - MINIMAP_MARGIN

            arcade.draw_lbwh_rectangle_filled(
                map_x,
                map_y,
                MINIMAP_WIDTH,
                MINIMAP_HEIGHT,
                (10, 30, 55, 180),
            )
            arcade.draw_lbwh_rectangle_outline(
                map_x,
                map_y,
                MINIMAP_WIDTH,
                MINIMAP_HEIGHT,
                arcade.color.WHITE,
                2,
            )

            progress_ratio = min(1.0, self.distance_traveled_m / SOCCER_FIELD_DISTANCE_M)
            player_x_ratio = min(1.0, max(0.0, self.player_sprite.center_x / SCREEN_WIDTH))

            player_map_x = map_x + (player_x_ratio * MINIMAP_WIDTH)
            player_map_y = map_y + (progress_ratio * MINIMAP_HEIGHT)

            end_x_ratio = 0.5
            end_map_x = map_x + (end_x_ratio * MINIMAP_WIDTH)
            end_map_y = map_y + MINIMAP_HEIGHT

            arcade.draw_circle_filled(end_map_x, end_map_y, 5, arcade.color.GOLD)
            arcade.draw_circle_filled(player_map_x, player_map_y, 5, arcade.color.APPLE_GREEN)
            arcade.draw_line(player_map_x, player_map_y, end_map_x, end_map_y, arcade.color.LIGHT_GRAY, 1)

            player_x_m = player_x_ratio * SOCCER_FIELD_WIDTH_M
            player_y_m = self.distance_traveled_m
            remaining_m = max(0.0, SOCCER_FIELD_DISTANCE_M - self.distance_traveled_m)

            arcade.draw_text(
                "Mini Map",
                map_x + 8,
                map_y + MINIMAP_HEIGHT - 18,
                arcade.color.WHITE,
                12,
            )
            arcade.draw_text(
                f"Pos: ({player_x_m:.1f}m, {player_y_m:.1f}m)",
                map_x + 8,
                map_y - 18,
                arcade.color.WHITE,
                12,
            )
            arcade.draw_text(
                f"Remaining: {remaining_m:.1f}m",
                map_x + 8,
                map_y - 34,
                arcade.color.WHITE,
                12,
            )
            arcade.draw_text(
                f"End: ({SOCCER_FIELD_WIDTH_M / 2:.1f}m, {SOCCER_FIELD_DISTANCE_M:.0f}m)",
                map_x + 8,
                map_y - 50,
                arcade.color.LIGHT_GRAY,
                11,
            )

        if self.section_index == 2:
            arena_x = 100
            arena_y = 110
            arena_w = SCREEN_WIDTH - 200
            arena_h = 430
            arcade.draw_lbwh_rectangle_filled(arena_x, arena_y, arena_w, arena_h, (22, 18, 30))
            arcade.draw_lbwh_rectangle_outline(arena_x, arena_y, arena_w, arena_h, arcade.color.DARK_GOLDENROD, 2)

            boss_bar_w = 320
            boss_ratio = max(0.0, self.boss_hp / BOSS_MAX_HP)
            arcade.draw_lbwh_rectangle_filled(SCREEN_WIDTH / 2 - boss_bar_w / 2, arena_y + arena_h - 38, boss_bar_w, 16, arcade.color.DARK_SLATE_GRAY)
            arcade.draw_lbwh_rectangle_filled(SCREEN_WIDTH / 2 - boss_bar_w / 2, arena_y + arena_h - 38, boss_bar_w * boss_ratio, 16, arcade.color.BRICK_RED)
            arcade.draw_text("Dark Titan", SCREEN_WIDTH / 2 - 44, arena_y + arena_h - 18, arcade.color.WHITE, 14)
            arcade.draw_circle_filled(SCREEN_WIDTH / 2, arena_y + 275, 54, arcade.color.DARK_SCARLET)

            card_y = arena_y + 30
            for idx, member in enumerate(self.party_members):
                card_x = arena_x + 20 + (idx * 110)
                hp = int(member["hp"])
                max_hp = int(member["max_hp"])
                is_turn = idx == self.battle_turn_index and not self.battle_waiting_for_boss and hp > 0
                card_color = arcade.color.DARK_GREEN if hp > 0 else arcade.color.DARK_SLATE_GRAY
                if is_turn:
                    card_color = arcade.color.DARK_CERULEAN
                arcade.draw_lbwh_rectangle_filled(card_x, card_y, 96, 72, card_color)
                arcade.draw_lbwh_rectangle_outline(card_x, card_y, 96, 72, arcade.color.WHITE, 1)
                arcade.draw_text(str(member["name"]), card_x + 5, card_y + 48, arcade.color.WHITE, 10)
                arcade.draw_text(f"HP {hp}/{max_hp}", card_x + 5, card_y + 28, arcade.color.WHITE, 10)
                arcade.draw_text(str(member["ability"]), card_x + 5, card_y + 12, arcade.color.LIGHT_GRAY, 8)
                arcade.draw_text(str(member["ability_2"]), card_x + 5, card_y + 2, arcade.color.GRAY, 8)

            menu_x = arena_x + 22
            menu_y = arena_y + 118
            menu_w = arena_w - 44
            menu_h = 96
            arcade.draw_lbwh_rectangle_filled(menu_x, menu_y, menu_w, menu_h, (14, 30, 42))
            arcade.draw_lbwh_rectangle_outline(menu_x, menu_y, menu_w, menu_h, arcade.color.WHITE, 1)
            arcade.draw_text("Choose an action:", menu_x + 12, menu_y + 64, arcade.color.WHITE, 14)
            arcade.draw_text("[1] Attack", menu_x + 12, menu_y + 36, arcade.color.APPLE_GREEN, 13)
            arcade.draw_text("[2] Heal Ally", menu_x + 190, menu_y + 36, arcade.color.SKY_BLUE, 13)
            arcade.draw_text("[3] Check Stats", menu_x + 380, menu_y + 36, arcade.color.GOLD, 13)
            arcade.draw_text("[4] Special", menu_x + 560, menu_y + 36, arcade.color.ORANGE, 13)
            arcade.draw_text("[5] Special II", menu_x + 12, menu_y + 12, arcade.color.LIGHT_CORAL, 13)

        if self.game_over:
            arcade.draw_text(
                "Game Over",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 + 30,
                arcade.color.WHITE,
                40,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press R to restart",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 20,
                arcade.color.LIGHT_GRAY,
                20,
                anchor_x="center",
            )

        if self.game_completed:
            arcade.draw_text(
                "Completed Section",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 + 30,
                arcade.color.APPLE_GREEN,
                40,
                anchor_x="center",
            )
            arcade.draw_text(
                self._current_section_title(),
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2,
                arcade.color.LIGHT_SKY_BLUE,
                28,
                anchor_x="center",
            )
            arcade.draw_text(
                self.completion_message,
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 36,
                arcade.color.LIGHT_GRAY,
                20,
                anchor_x="center",
            )
            arcade.draw_text(
                "Press R to play again or E to exit",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 - 70,
                arcade.color.WHITE,
                18,
                anchor_x="center",
            )

        if self.section_transition_time_left > 0.0:
            arcade.draw_text(
                f"Section: {self._current_section_title()}",
                SCREEN_WIDTH / 2,
                SCREEN_HEIGHT / 2 + 140,
                arcade.color.GOLD,
                30,
                anchor_x="center",
            )

    def on_update(self, delta_time: float) -> None:
        if self.selecting_character or self.game_over or self.game_completed or self.player_sprite is None:
            return

        if self.section_index == 2:
            if self.battle_waiting_for_boss:
                self.battle_wait_timer = max(0.0, self.battle_wait_timer - delta_time)
                if self.battle_wait_timer <= 0.0:
                    self._boss_take_turn()
            self.elapsed_time += delta_time
            self.score = int(self.elapsed_time * 10) + self.bonus_score
            return

        if self.section_transition_time_left > 0.0:
            self.section_transition_time_left = max(0.0, self.section_transition_time_left - delta_time)

        dx = 0.0
        dy = 0.0
        if arcade.key.W in self.keys_pressed or arcade.key.UP in self.keys_pressed:
            dy += PLAYER_SPEED * delta_time
        if arcade.key.S in self.keys_pressed or arcade.key.DOWN in self.keys_pressed:
            dy -= PLAYER_SPEED * delta_time
        if arcade.key.A in self.keys_pressed or arcade.key.LEFT in self.keys_pressed:
            dx -= PLAYER_SPEED * delta_time
        if arcade.key.D in self.keys_pressed or arcade.key.RIGHT in self.keys_pressed:
            dx += PLAYER_SPEED * delta_time

        player_x = self._coord_to_float(self.player_sprite.center_x, 0) + dx
        player_y = self._coord_to_float(self.player_sprite.center_y, 1) + dy
        player_x = min(max(player_x, 22), SCREEN_WIDTH - 22)
        player_y = min(max(player_y, 22), SCREEN_HEIGHT - 22)
        self.player_sprite.position = (player_x, player_y)

        if self.section_index == 0:
            # Count forward movement as traveled distance (upwards movement).
            if dy > 0:
                self.distance_traveled_m += dy / PIXELS_PER_METER
                if self.distance_traveled_m >= SOCCER_FIELD_DISTANCE_M:
                    self.distance_traveled_m = SOCCER_FIELD_DISTANCE_M
                    if self.section_index < len(SECTION_TITLES) - 1:
                        self._begin_section(self.section_index + 1)
                        self.section_transition_time_left = SECTION_TRANSITION_SECONDS
                    else:
                        self.game_completed = True
                        self.completion_message = "Great training run! Press R to restart"
                    return

            if not self.shelter_activated and self._is_shelter_unlocked():
                self.shelter_activated = True
                self.shelter_time_left = SHELTER_DURATION_SECONDS

            if self.shelter_time_left > 0.0:
                self.shelter_time_left = max(0.0, self.shelter_time_left - delta_time)

            self.spawn_timer += delta_time
            if self.hit_cooldown > 0.0:
                self.hit_cooldown = max(0.0, self.hit_cooldown - delta_time)

            if self.spawn_timer >= ENEMY_SPAWN_INTERVAL:
                self.spawn_timer = 0.0
                self._spawn_enemy()

            for enemy in self.enemy_list:
                enemy.center_y += enemy.change_y * delta_time
                if enemy.top < 0:
                    self._reset_enemy(enemy)

                if self._is_shelter_active() and self._enemy_touches_shelter(enemy):
                    self._reset_enemy(enemy, avoid_shelter=True)

            if self.hit_cooldown <= 0.0:
                collided_enemy = next(
                    (enemy for enemy in self.enemy_list if self._is_padded_collision(self.player_sprite, enemy)),
                    None,
                )
                if collided_enemy is not None:
                    self.health = max(0, self.health - COLLISION_DAMAGE)
                    self.hit_cooldown = HIT_COOLDOWN_SECONDS
                    self._reset_enemy(collided_enemy)
                    if self.health <= 0:
                        self.game_over = True
        elif self.section_index == 1:
            if self.melee_effect_time_left > 0.0:
                self.melee_effect_time_left = max(0.0, self.melee_effect_time_left - delta_time)
            if self.shield_effect_time_left > 0.0:
                self.shield_effect_time_left = max(0.0, self.shield_effect_time_left - delta_time)
            if self.poison_effect_time_left > 0.0:
                self.poison_effect_time_left = max(0.0, self.poison_effect_time_left - delta_time)
            if self.melody_effect_time_left > 0.0:
                self.melody_effect_time_left = max(0.0, self.melody_effect_time_left - delta_time)

            for dummy in list(self.dummy_list):
                poison_left = getattr(dummy, "poison_time_left", 0.0)
                if poison_left > 0.0:
                    poison_left = max(0.0, poison_left - delta_time)
                    dummy.poison_time_left = poison_left
                    if poison_left <= 0.0:
                        pending = getattr(dummy, "poison_pending_damage", 0)
                        if pending > 0:
                            self._damage_dummy(dummy, pending)
                            dummy.poison_pending_damage = 0

            for projectile in list(self.projectile_list):
                projectile.center_y += projectile.change_y * delta_time
                if projectile.bottom > SCREEN_HEIGHT:
                    projectile.remove_from_sprite_lists()

            for projectile in list(self.projectile_list):
                hit_dummy = arcade.check_for_collision_with_list(projectile, self.dummy_list)
                if hit_dummy:
                    projectile.remove_from_sprite_lists()
                    if getattr(projectile, "kind", "normal") == "poison":
                        self._apply_poison_aoe(hit_dummy[0].center_x, hit_dummy[0].center_y)
                    else:
                        self._damage_dummy(hit_dummy[0], DUMMY_MAX_HP)

            if len(self.dummy_list) == 0:
                if self.section_index < len(SECTION_TITLES) - 1:
                    self._begin_section(self.section_index + 1)
                    self.section_transition_time_left = SECTION_TRANSITION_SECONDS
                else:
                    self.game_completed = True
                    self.completion_message = "All dummies defeated! Press R to restart"
                return

        self.elapsed_time += delta_time
        self.score = int(self.elapsed_time * 10) + self.bonus_score

    def on_key_press(self, key: int, modifiers: int) -> None:
        self.keys_pressed.add(key)

        if self.selecting_character:
            if key in (arcade.key.KEY_1, arcade.key.NUM_1):
                self.character_index = 0
                self.selecting_character = False
                self.setup()
            elif key in (arcade.key.KEY_2, arcade.key.NUM_2):
                self.character_index = 1
                self.selecting_character = False
                self.setup()
            elif key in (arcade.key.KEY_3, arcade.key.NUM_3):
                self.character_index = 2
                self.selecting_character = False
                self.setup()
            elif key in (arcade.key.KEY_4, arcade.key.NUM_4):
                self.character_index = 3
                self.selecting_character = False
                self.setup()
            elif key in (arcade.key.KEY_5, arcade.key.NUM_5):
                self.character_index = 4
                self.selecting_character = False
                self.setup()
            elif key in (arcade.key.KEY_6, arcade.key.NUM_6):
                self.character_index = 5
                self.selecting_character = False
                self.setup()
            return

        if self.section_index == 1 and key == arcade.key.Z:
            self._fire_weapon()
        elif self.section_index == 2:
            if key in (arcade.key.KEY_1, arcade.key.NUM_1, arcade.key.A):
                self._player_attack_boss()
            elif key in (arcade.key.KEY_2, arcade.key.NUM_2, arcade.key.H):
                self._player_heal_party()
            elif key in (arcade.key.KEY_3, arcade.key.NUM_3, arcade.key.S):
                self._player_check_stats()
            elif key in (arcade.key.KEY_4, arcade.key.NUM_4, arcade.key.F):
                self._player_use_special_ability()
            elif key in (arcade.key.KEY_5, arcade.key.NUM_5, arcade.key.G):
                self._player_use_special_ability_two()

        if (self.game_over or self.game_completed) and key == arcade.key.R:
            self.setup()

        if self.game_completed and key in (arcade.key.E, arcade.key.ESCAPE):
            self.close()

    def on_key_release(self, key: int, modifiers: int) -> None:
        self.keys_pressed.discard(key)


def main() -> None:
    WizardGame()
    arcade.run()


if __name__ == "__main__":
    main()