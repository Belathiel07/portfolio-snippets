import pygame
import math
import random

from src.systems import audio_manager
from src.core import game_data
from src.game_mode import gameplay_render
from src.systems.weapon_manager.base_weapon_effect import WeaponEffectBase

_enemy_orchestrator_instance = None

# --- DEBUG Flag ---
DEBUG = False

class AreaOfEffectEffect(WeaponEffectBase):
    """
    Represents a temporary area-of-effect (AoE) weapon effect.
    It appears at a certain position, lasts for a duration, and deals damage
    to enemies within its radius. It can be animated or static.
    This is always player-sourced and targets enemies.
    """
    def __init__(self, weapon_stats_source: any, world_pos: tuple[float, float], duration: float,
                 mouse_aim: bool = False, target_random_enemy: bool = False, num_spawns: int = 1,
                 animated: bool = False, camera_offset_x: float = 0.0,
                 camera_offset_y: float = 0.0, animation_frames: list[pygame.Surface] | None = None,
                 animation_speed: float = 0.0, current_camera_world_rect: pygame.Rect | None = None,
                 random_initial_rotation: bool = False):
        """
        Initializes an area-of-effect effect.

        Args:
            weapon_stats_source (ActiveWeapons): The player's weapon instance providing stats.
            world_pos (tuple[float, float]): The base world coordinates. This will be the center if not mouse_aim
                                            and not targeting a random enemy. Also used as the origin for
                                            distance calculation for weighted random targeting.
            duration (float): How long the AoE effect lasts in seconds.
            mouse_aim (bool): If True, the AoE will be centered at the mouse cursor's world position at creation.
            target_random_enemy (bool): If True, the AoE will target a random enemy (weighted by proximity).
                                        This flag takes precedence over 'world_pos' if mouse_aim is False.
            num_spawns (int): The number of individual AoE effects to spawn. Each will independently
                              determine its target position based on flags.
            animated (bool): If True, the AoE will use sprite-sheet animation.
            camera_offset_x (float): The current camera X offset from gameplay_render.
            camera_offset_y (float): The current camera Y offset from gameplay_render.
            animation_frames (list[pygame.Surface] | None): The pre-loaded list of animation frames (Pygame Surfaces).
                                                        Passed directly from weapon_manager.
            animation_speed (float): The speed of the animation in frames per second.
            current_camera_world_rect (pygame.Rect | None): The current camera's view rect in world coordinates.
                                                            Used for targeting visible enemies when target_random_enemy is True.
            random_initial_rotation (bool): If True, the effect will spawn with a random initial rotation.
        """
        self.duration = duration
        self.timer = duration
        self.damage = weapon_stats_source.get_stat("damage")
        self.knockback = weapon_stats_source.get_stat("knockback")
        self.num_spawns = max(1, num_spawns)  # Ensure at least 1 spawn

        self.individual_aoe_instances = []

        if self.num_spawns > 1:  # This is the factory/container instance
            for _ in range(self.num_spawns):
                # Determine the position for THIS individual child AoE instance
                child_instance_pos = self._determine_spawn_position(
                    world_pos,  # Use the initial world_pos of the factory
                    mouse_aim,
                    target_random_enemy,
                    camera_offset_x,
                    camera_offset_y,
                    current_camera_world_rect
                )
                child_aoe = AreaOfEffectEffect(
                    weapon_stats_source=weapon_stats_source,
                    world_pos=child_instance_pos,  # Pass the newly determined position
                    duration=duration,
                    mouse_aim=False,  # Children do not re-determine via mouse_aim/target_random_enemy
                    target_random_enemy=False,  # Their position is set by the factory
                    num_spawns=1,  # Crucial for preventing infinite recursion
                    animated=animated,
                    camera_offset_x=camera_offset_x,
                    camera_offset_y=camera_offset_y,
                    animation_frames=animation_frames,
                    animation_speed=animation_speed,
                    current_camera_world_rect=None,  # Children don't need camera rect for their own spawn
                    random_initial_rotation=random_initial_rotation # PASSED: random_initial_rotation to children
                )
                self.individual_aoe_instances.append(child_aoe)

            self.is_active = False  # The "factory" itself is often just a container
            super().__init__(weapon_stats_source, world_pos, source_type="player", mouse_aim=mouse_aim,
                             animated=animated, camera_offset_x=camera_offset_x, camera_offset_y=camera_offset_y,
                             animation_frames=animation_frames, animation_speed=animation_speed)
            return  # Exit after creating children

        # This block is for single AoE instances (either the original if num_spawns=1,
        # or the recursively created children).
        actual_world_pos = self._determine_spawn_position(
            world_pos, mouse_aim, target_random_enemy, camera_offset_x,
            camera_offset_y, current_camera_world_rect
        )

        super().__init__(weapon_stats_source, actual_world_pos, source_type="player", mouse_aim=mouse_aim,
                         animated=animated, camera_offset_x=camera_offset_x, camera_offset_y=camera_offset_y,
                         animation_frames=animation_frames, animation_speed=animation_speed)

        self.render_alpha = int(255 * (self.timer / self.duration))

        if random_initial_rotation:
            self.render_angle = random.uniform(0, 360)
            if DEBUG:
                print(f"AoEEffect: Initial random rotation set to {self.render_angle:.2f} degrees.")
        else:
            self.render_angle = 0.0 # Default to no rotation if not random

        if self.render_rect:
            self.render_rect.center = (int(self.world_pos[0]), int(self.world_pos[1]))

        self._hit_enemies_this_aoe = set()  # Track hits for this individual AoE instance

        if DEBUG:
            print(f"AreaOfEffectEffect for {self.stats_source.name} created. "
                  f"Duration: {self.duration:.2f}s, "
                  f"Damage: {self.damage:.2f}, "
                  f"Animated: {self.animated}")

    @staticmethod
    def _determine_spawn_position(base_world_pos: tuple[float, float], mouse_aim: bool,
                                  target_random_enemy: bool, camera_offset_x: float,
                                  camera_offset_y: float, current_camera_world_rect: pygame.Rect | None) -> list[float]:
        """
        Helper method to determine the actual spawn position based on targeting flags.
        Returns a [x, y] list.
        """
        actual_pos = list(base_world_pos)
        aoe_origin_x, aoe_origin_y = base_world_pos  # For proximity calculation

        if mouse_aim:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            actual_pos[0] = mouse_x + camera_offset_x
            actual_pos[1] = mouse_y + camera_offset_y
            if DEBUG:
                print(f"AoEEffect: Mouse aim enabled. AoE centered at mouse world pos: ({actual_pos[0]:.2f}, {actual_pos[1]:.2f})")
        elif target_random_enemy:
            if _enemy_orchestrator_instance:
                all_active_enemies = _enemy_orchestrator_instance.get_active_enemies()

                targetable_enemies = []
                if current_camera_world_rect:
                    targetable_enemies = [
                        enemy for enemy in all_active_enemies
                        if current_camera_world_rect.colliderect(enemy.rect)
                    ]
                    if DEBUG and not targetable_enemies and all_active_enemies:
                        print("AoEEffect: No enemies visible in camera rect. Falling back to all active enemies.")
                        targetable_enemies = all_active_enemies
                else:
                    targetable_enemies = all_active_enemies

                if targetable_enemies:
                    enemy_choices = []
                    distances = []

                    for enemy in targetable_enemies:
                        enemy_center_x = enemy.rect.centerx
                        enemy_center_y = enemy.rect.centery
                        dist = math.hypot(enemy_center_x - aoe_origin_x, enemy_center_y - aoe_origin_y)
                        distances.append(dist)
                        enemy_choices.append(enemy)

                    max_dist = max(distances) + 0.1  # Add epsilon
                    weights = []
                    for dist_val in distances:
                        weight = (max_dist - dist_val) / max_dist
                        weight = weight ** 2
                        weights.append(weight)

                    target_enemy = random.choices(enemy_choices, weights=weights, k=1)[0]
                    actual_pos[0] = target_enemy.rect.centerx
                    actual_pos[1] = target_enemy.rect.centery

                    if DEBUG:
                        print(f"AoEEffect: Targeting WEIGHTED RANDOM enemy (ID: {target_enemy.id}) "
                              f"at: ({actual_pos[0]:.2f}, {actual_pos[1]:.2f})")
                        if current_camera_world_rect and not current_camera_world_rect.colliderect(target_enemy.rect):
                            print(f"(Note: Targeted enemy was initially off-screen but was chosen as fallback).")
                else:
                    if DEBUG:
                        print(f"AoEEffect: Target random enemy enabled, but no active enemies to target. Using base world pos: "
                            f"({actual_pos[0]:.2f}, {actual_pos[1]:.2f})")
            else:
                if DEBUG:
                    print("AoEEffect: Target random enemy enabled, but enemy orchestrator not set. Using base world pos.")
                    print(f"AoEEffect: Using base world pos: ({actual_pos[0]:.2f}, {actual_pos[1]:.2f})")
        else:  # Default behavior if neither mouse_aim nor target_random_enemy is true
            if DEBUG:
                print(f"AoEEffect: Using provided world_pos: ({actual_pos[0]:.2f}, {actual_pos[1]:.2f})")

        return actual_pos

    def update(self, dt: float):
        """
        Updates the AoE effect's timer and animation.
        If this is a "factory" AoE, it updates its individual instances.
        """
        if self.num_spawns > 1:  # This is the factory/container instance
            for aoe in self.individual_aoe_instances:
                aoe.update(dt)
            # Remove inactive children
            self.individual_aoe_instances = [aoe for aoe in self.individual_aoe_instances if aoe.is_active]
            self.is_active = bool(self.individual_aoe_instances)  # Factory is active as long as any child is
            return

        # Original update logic for single AoE instance
        if not self.is_active:
            return

        self.timer -= dt
        if self.timer <= 0:
            self.is_active = False
            if DEBUG:
                print(f"AoEEffect for {self.stats_source.name} expired.")
            return
        else:
            self.render_alpha = int(255 * (self.timer / self.duration))

        super().update(dt)

    def check_collisions_and_apply_damage(self) -> list[str]:
        """
        Checks for collisions with enemies within the AoE and applies damage.
        If this is a "factory" AoE, it calls this method on its individual instances.
        Returns a list of enemy IDs that were hit in this check.
        """
        if self.num_spawns > 1:  # This is the factory/container instance
            all_hit_targets = []
            for aoe in self.individual_aoe_instances:
                all_hit_targets.extend(aoe.check_collisions_and_apply_damage())
            return all_hit_targets

        # Original collision logic for single AoE instance
        if not self.is_active:
            return []

        hit_targets_this_frame = []
        if _enemy_orchestrator_instance is None:
            if DEBUG:
                print("WARNING: AreaOfEffectEffect _enemy_orchestrator_instance not set.")
            return []

        enemies_to_check = _enemy_orchestrator_instance.get_active_enemies()

        aoe_sprite = self.render_sprite
        aoe_rect = self.render_rect
        aoe_mask = pygame.mask.from_surface(aoe_sprite)

        for enemy in enemies_to_check:
            if enemy.id in self._hit_enemies_this_aoe:
                continue

            if aoe_rect.colliderect(enemy.rect):
                offset_x = int(enemy.rect.x - aoe_rect.x)
                offset_y = int(enemy.rect.y - aoe_rect.y)

                if aoe_mask.overlap(enemy.mask, (offset_x, offset_y)):
                    damage = self.damage * game_data.player.get_damage_multiplier()
                    enemy.take_damage(damage)
                    self.stats_source.total_damage_dealt += damage
                    self._hit_enemies_this_aoe.add(enemy.id)
                    hit_targets_this_frame.append(str(enemy.id))

                    # Calculate enemy center for damage number placement
                    enemy_center_x = enemy.x + (enemy.width / 2)
                    enemy_center_y = enemy.y + (enemy.height / 2)

                    # Trigger damage sound and number display
                    gameplay_render.draw_weapon_damage_numbers(damage, enemy_center_x, enemy_center_y, is_critical=False)
                    audio_manager.play_sound("enemy_hit")

                    if DEBUG:
                        print(f"AoEEffect '{self.stats_source.name}' hit {enemy.type} (ID: {enemy.id}) for {damage} damage.")

        return hit_targets_this_frame

    def get_render_data(self) -> list[dict]:
        """
        Returns the necessary data for rendering this AoE effect.
        If this is a "factory" AoE, it returns render data for all active individual instances.
        """
        if self.num_spawns > 1:  # This is the factory/container instance
            all_render_data = []
            for aoe in self.individual_aoe_instances:
                if aoe.is_active:  # Only render active children
                    all_render_data.extend(aoe.get_render_data()) # Use extend as children also return lists
            return all_render_data

        # Original render data for single AoE instance
        if not self.is_active:
            return []  # Return empty list for consistency with multi-spawn

        return [{  # Return as a list of one dict for consistency with multi-spawn
            "sprite": self.render_sprite,
            "rect": self.render_rect,
            "angle": self.render_angle,
            "alpha": self.render_alpha
        }]

def set_enemy_orchestrator_for_area_of_effect_effects(instance):
    """
    Sets the single instance of EnemyOrchestrator for this module to use.
    This should be called once from main or game_orchestrator.
    """
    global _enemy_orchestrator_instance
    _enemy_orchestrator_instance = instance
    if DEBUG:
        print("AreaOfEffectEffect: Enemy orchestrator instance set.")