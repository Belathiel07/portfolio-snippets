# ---
import math
import pygame
# ---
from src.systems import audio_manager
from src.core import game_resources, game_data, settings_manager
# Import the base effect class
from src.systems.weapon_manager.base_weapon_effect import WeaponEffectBase
from src.systems.weapon_manager.player_weapon_effects.melee_attack_effect import MeleeAttackEffect
from src.systems.weapon_manager.player_weapon_effects.melee_attack_effect import set_enemy_orchestrator_for_melee_effects
from src.systems.weapon_manager.player_weapon_effects.projectile_effect import ProjectileEffect
from src.systems.weapon_manager.player_weapon_effects.projectile_effect import set_enemy_orchestrator_for_player_projectiles
from src.systems.weapon_manager.player_weapon_effects.orbital_effect import OrbitalEffect
from src.systems.weapon_manager.player_weapon_effects.orbital_effect import set_enemy_orchestrator_for_orbital_effects
from src.systems.weapon_manager.player_weapon_effects.area_of_effect_effect import AreaOfEffectEffect
from src.systems.weapon_manager.player_weapon_effects.area_of_effect_effect import set_enemy_orchestrator_for_area_of_effect_effects
from src.systems.weapon_manager.player_weapon_effects.orbital_effect import set_player_instance_for_orbital_effects

# Import enemy-specific weapon effects
from src.systems.weapon_manager.enemy_weapon_effects.enemy_projectile_effect import EnemyProjectileEffect

# --- DEBUG Flag ---
DEBUG = False  # Changed to True for debugging

# --- Global List of Player's Active Weapon Instances (Your ActiveWeapons objects) ---
ACTIVE_PLAYER_WEAPONS: list['ActiveWeapons'] = []

# --- Global List of Active Weapon Effect Instances (Visuals and Hitboxes) ---
_active_weapon_effects: list['WeaponEffectBase'] = []
_enemy_orchestrator_instance = None
_player_instance = None

# Store the last known *pattern angle* for each orbital weapon type
_last_orbital_pattern_angle_by_weapon_name: dict[str, float] = {}

class ActiveWeapons:
    """
    Represents a weapon in the game, managing its properties, current level,
    and calculating its effective stats based on that level. (Player-specific)
    """
    def __init__(self, name: str, config_data: dict):
        """
        Initializes a new Weapon instance.

        Args:
            name (str): The unique name/ID of the weapon (e.g., "mace").
            config_data (dict): The dictionary containing all configuration
                                data for this weapon type.
                                This dict is expected to already contain "loaded_image"
                                and "loaded_mask" keys.
        """
        self.name = name
        self.type = config_data.get("type", "unknown")
        self.total_damage_dealt = 0
        self.base_damage = float(config_data.get("base_damage", 0.0))
        self.base_cooldown = float(config_data.get("base_cooldown", 0.0))
        self.base_knockback = float(config_data.get("base_knockback", 0.0))
        self.base_target_area = config_data.get("target_area", "front")
        self.levels_data = config_data.get("levels", [])
        self.base_rotation_offset = float(config_data.get("base_rotation_offset", 0.0))
        self.base_swing_arc = float(config_data.get("base_swing_arc", 90.0))
        self.base_pierce_count = int(config_data.get("base_pierce_count", 0))
        self.base_projectile_speed = float(config_data.get("base_projectile_speed", 0.0))
        self.base_range = float(config_data.get("base_range", 0.0))
        self.base_duration = float(config_data.get("base_duration", 0.0))
        self.base_orbit_speed = float(config_data.get("base_orbit_speed", 0.0))
        self.base_orbit_radius = float(config_data.get("base_orbit_radius", 0.0))
        self.base_orbitals = int(config_data.get("base_orbitals", 1))

        # Parse bounce from config_data
        bounce_str = config_data.get("bounce", "False")
        self.base_bounce = True if str(bounce_str).lower() == "true" else False

        # Correctly parse "True" or "False" string to boolean
        mouse_aim_str = config_data.get("mouse_aim", "False")
        self.base_mouse_aim = True if str(mouse_aim_str).lower() == "true" else False

        target_random_enemy_str = config_data.get("target_random_enemy", "False")
        self.base_target_random_enemy = True if str(target_random_enemy_str).lower() == "true" else False
        self.base_num_spawns = int(config_data.get("num_spawns", 1))

        # stat for animation (base property only)
        animated_str = config_data.get("animated", "False")
        self.base_animated = True if str(animated_str).lower() == "true" else False

        # ADDED: Parse random_initial_rotation from config_data
        random_initial_rotation_str = config_data.get("random_initial_rotation", "False")
        self.base_random_initial_rotation = True if str(random_initial_rotation_str).lower() == "true" else False

        # Animation frames and speed, loaded here if animated
        self.loaded_animation_frames: list[pygame.Surface] = []
        self.animation_speed: float = 0.0
        if self.base_animated:
            animation_key_or_paths = config_data.get("animation_key")
            if isinstance(animation_key_or_paths, list):
                # Load frames directly from paths
                for path in animation_key_or_paths:
                    try:
                        frame_surface = game_resources.manager.get_image(path)  # Assuming get_image can load any path
                        if frame_surface:
                            self.loaded_animation_frames.append(frame_surface)
                        else:
                            if DEBUG:
                                print(f"[ActiveWeapons.__init__] WARNING: Could not load animation frame from path: {path}")
                    except Exception as e:
                        if DEBUG:
                            print(f"[ActiveWeapons.__init__] ERROR loading animation frame {path}: {e}")
                self.animation_speed = config_data.get("animation_speed", 10.0)  # Default FPS if not specified
                if DEBUG:
                    print(f"[ActiveWeapons.__init__] Loaded {len(self.loaded_animation_frames)} animation frames for '{self.name}'. Speed: {self.animation_speed}")
            elif isinstance(animation_key_or_paths, str):
                # Fallback to old behavior if a single key is provided (e.g., for existing animations)
                animation_data = game_resources.manager.get_animation_frames(animation_key_or_paths)
                if animation_data:
                    self.loaded_animation_frames = animation_data.get("frames", [])
                    self.animation_speed = animation_data.get("speed", 10.0)
                    if DEBUG:
                        print(f"[ActiveWeapons.__init__] Loaded animation frames via key '{animation_key_or_paths}' for '{self.name}'. Frames: {len(self.loaded_animation_frames)}, Speed: {self.animation_speed}")
                else:
                    if DEBUG:
                        print(f"[ActiveWeapons.__init__] WARNING: Animation key '{animation_key_or_paths}' not found in resources for '{self.name}'.")
            else:
                if DEBUG:
                    print(f"[ActiveWeapons.__init__] WARNING: 'animation_key' for '{self.name}' is not a list of paths or a string key. No animation loaded.")

            if not self.loaded_animation_frames:
                self.base_animated = False  # Disable animation if no frames were loaded
                if DEBUG:
                    print(f"[ActiveWeapons.__init__] WARNING: No animation frames loaded for '{self.name}'. Setting animated to False.")

        self.level = 1

        self.current_damage = self.base_damage
        self.current_cooldown = self.base_cooldown
        self.current_knockback = self.base_knockback
        self.current_swing_arc = self.base_swing_arc
        self.current_pierce_count = self.base_pierce_count
        self.current_area_increase = 0.0
        self.current_projectile_speed = self.base_projectile_speed
        self.current_range = self.base_range
        self.current_duration = self.base_duration
        self.current_orbit_speed = self.base_orbit_speed
        self.current_orbit_radius = self.base_orbit_radius
        self.current_orbitals = self.base_orbitals
        self.current_mouse_aim = self.base_mouse_aim
        self.current_target_random_enemy = self.base_target_random_enemy
        self.current_num_spawns = self.base_num_spawns
        self.current_animated = self.base_animated
        self.current_bounce = self.base_bounce
        self.current_target_area = self.base_target_area

        self._current_stats = {}
        self._apply_calculated_stats(self._calculate_stats_for_level(self.level))
        self.current_cooldown_timer = 0.0
        self.cooldown_duration = self._current_stats["cooldown"]

        # Directly assign the pre-loaded sprite and mask from the config_data
        # If animated, the initial sprite will be the first frame of the animation
        if self.base_animated and self.loaded_animation_frames:
            self.sprite = self.loaded_animation_frames[0]
            self.mask = pygame.mask.from_surface(self.sprite)  # Mask from the first frame
        else:
            self.sprite = config_data.get("loaded_image")
            self.mask = config_data.get("loaded_mask")

        if self.sprite is None or self.mask is None:
            print(f"[ActiveWeapons.__init__] ERROR: Weapon '{self.name}' initialized without pre-loaded sprite or mask!")
            self.sprite = pygame.Surface((32, 32), pygame.SRCALPHA)
            self.sprite.fill((255, 0, 255, 255))  # Magenta error placeholder
            self.mask = pygame.mask.from_surface(self.sprite)

        if DEBUG:
            print(f"[ActiveWeapons.__init__] Weapon '{self.name}' initialized at level {self.level} with stats: {self._current_stats}")

    def _calculate_stats_for_level(self, level: int) -> dict:
        """
        Calculates the weapon's effective stats for a given level by applying
        multipliers and reductions from the levels_data.
        """
        effective_damage = self.base_damage
        effective_cooldown = self.base_cooldown
        effective_area_increase = 0.0
        effective_knockback = self.base_knockback
        effective_swing_arc = self.base_swing_arc
        effective_pierce_count = self.base_pierce_count
        effective_projectile_speed = self.base_projectile_speed
        effective_range = self.base_range
        effective_duration = self.base_duration
        effective_orbit_speed = self.base_orbit_speed
        effective_orbit_radius = self.base_orbit_radius
        effective_orbitals = self.base_orbitals
        effective_num_spawns = self.base_num_spawns
        effective_target_random_enemy = self.base_target_random_enemy
        effective_bounce = self.base_bounce
        effective_target_area = self.base_target_area

        level_config = None
        for cfg in self.levels_data:
            if cfg["level"] == level:
                level_config = cfg
                break
        if level_config is None and self.levels_data:
            level_config = self.levels_data[-1]

        if level_config:
            effective_damage *= level_config.get("damage_multiplier", 1.0)
            effective_cooldown -= level_config.get("cooldown_reduction", 0.0)
            effective_area_increase += level_config.get("area_increase", 0.0)
            effective_knockback += level_config.get("knockback_increase", 0.0)
            effective_swing_arc += level_config.get("swing_arc_increase", 0.0)
            effective_pierce_count += level_config.get("pierce_increase", 0)
            effective_projectile_speed += level_config.get("projectile_speed_increase", 0.0)
            effective_range += level_config.get("range_increase", 0.0)
            effective_duration += level_config.get("duration_increase", 0.0)

            # Apply level-up effects for Orbital weapons
            effective_orbit_speed += level_config.get("orbit_speed_increase", 0.0)
            effective_orbit_radius += level_config.get("orbit_radius_increase", 0.0)

            # Cumulative increase for 'orbitals' (number of orbiting items per instance)
            cumulative_orbital_increase = 0
            for i in range(1, level + 1):
                for cfg in self.levels_data:
                    if cfg["level"] == i:
                        cumulative_orbital_increase += cfg.get("orbitals_increase", 0)
                        break
            effective_orbitals = self.base_orbitals + cumulative_orbital_increase

            effective_num_spawns += level_config.get("num_spawns_increase", 0)

            if "target_area_change" in level_config:
                effective_target_area = level_config["target_area_change"]

        effective_cooldown = max(0.05, effective_cooldown)
        effective_duration = max(0.1, effective_duration)
        effective_orbitals = max(1, effective_orbitals)
        effective_num_spawns = max(1, effective_num_spawns)

        return {
            "damage": effective_damage,
            "cooldown": effective_cooldown,
            "area_increase": effective_area_increase,
            "knockback": effective_knockback,
            "swing_arc": effective_swing_arc,
            "pierce_count": effective_pierce_count,
            "projectile_speed": effective_projectile_speed,
            "range": effective_range,
            "duration": effective_duration,
            "orbit_speed": effective_orbit_speed,
            "orbit_radius": effective_orbit_radius,
            "orbitals": effective_orbitals,
            "mouse_aim": self.base_mouse_aim,  # mouse_aim is a base property, not affected by level-up
            "target_random_enemy": effective_target_random_enemy,
            "num_spawns": effective_num_spawns,
            "animated": self.base_animated,  # animated is a base property, not affected by level-up
            "bounce": self.base_bounce,
            "target_area": effective_target_area,
        }

    def _apply_calculated_stats(self, stats: dict):
        """Applies a dictionary of calculated stats to the instance's current attributes."""
        self.current_damage = stats.get("damage", self.current_damage)
        self.current_cooldown = stats.get("cooldown", self.current_cooldown)
        self.current_area_increase = stats.get("area_increase", self.current_area_increase)
        self.current_knockback = stats.get("knockback", self.current_knockback)
        self.current_swing_arc = stats.get("swing_arc", self.current_swing_arc)
        self.current_pierce_count = stats.get("pierce_count", self.current_pierce_count)
        self.current_projectile_speed = stats.get("projectile_speed", self.current_projectile_speed)
        self.current_range = stats.get("range", self.current_range)
        self.current_duration = stats.get("duration", self.current_duration)
        self.current_orbit_speed = stats.get("orbit_speed", self.current_orbit_speed)
        self.current_orbit_radius = stats.get("orbit_radius", self.current_orbit_radius)
        self.current_orbitals = stats.get("orbitals", self.current_orbitals)
        self.current_target_random_enemy = stats.get("target_random_enemy", self.current_target_random_enemy)
        self.current_num_spawns = stats.get("num_spawns", self.current_num_spawns)
        self.current_bounce = stats.get("bounce", self.current_bounce)
        self.current_target_area = stats.get("target_area", self.current_target_area)

        # Update the internal _current_stats dictionary for get_current_stats()
        self._current_stats = stats

    def get_stat(self, stat_name: str):
        """Returns the effective value of a stat based on current level."""
        # This method is used by WeaponEffectBase and its children
        if stat_name == "mouse_aim":
            return self.current_mouse_aim
        if stat_name == "target_random_enemy":
            return self.current_target_random_enemy
        if stat_name == "num_spawns":
            return self.current_num_spawns
        if stat_name == "animated":
            return self.current_animated
        if stat_name == "bounce":
            return self.current_bounce
        if stat_name == "target_area":
            return self.current_target_area
        return self._current_stats.get(stat_name, 0)

    def get_current_stats(self) -> dict:
        """Returns the weapon's current effective stats."""
        return self._current_stats

    def level_up(self):
        """
        Increases the weapon's level and recalculates its stats.
        Resets cooldown duration based on new stats.
        """
        # Ensure 'levels_data' is not empty and current level is less than the max available level
        if self.levels_data and self.level < self.levels_data[-1]["level"]:
            self.level += 1
            # Calculate stats for the new level
            new_calculated_stats = self._calculate_stats_for_level(self.level)

            # Apply these calculated stats to the weapon's direct attributes
            self._apply_calculated_stats(new_calculated_stats)

            # Reset cooldown timer (optional, but common after level-up)
            self.current_cooldown_timer = 0.0

            if DEBUG:
                print(f"[ActiveWeapons.level_up] Weapon '{self.name}' leveled up to {self.level}. New stats: {self._current_stats}")
        elif DEBUG:
            print(f"[ActiveWeapons.level_up] Weapon '{self.name}' is already at max level ({self.level}).")

    def get_sprite(self) -> pygame.Surface:
        """Returns the pre-loaded Pygame Surface for the weapon's image."""
        # If animated, return the current animation frame
        if self.base_animated and self.loaded_animation_frames:
            # This method just returns the initial sprite for the weapon.
            return self.loaded_animation_frames[0]  # Return the first frame as the base sprite
        return self.sprite

    def get_mask(self) -> pygame.mask.Mask:
        """Returns the pre-created Pygame Mask for the weapon's collision."""
        # If animated, the mask should be generated from the first animation frame
        if self.base_animated and self.loaded_animation_frames:
            return pygame.mask.from_surface(self.loaded_animation_frames[0])  # Mask from the first frame
        return self.mask

    def update(self, dt: float):
        """
        Updates the weapon's internal cooldown timer.
        """
        if self.current_cooldown_timer > 0:
            self.current_cooldown_timer -= dt
            if self.current_cooldown_timer < 0:
                self.current_cooldown_timer = 0
            if DEBUG:
                print(f"[ActiveWeapons.update] Weapon '{self.name}' cooldown timer: {self.current_cooldown_timer:.2f}s.")

    def is_ready_to_attack(self) -> bool:
        """Checks if the weapon's cooldown timer has reached zero."""
        is_ready = self.current_cooldown_timer <= 0
        if DEBUG:
            print(f"[ActiveWeapons.is_ready_to_attack] Weapon '{self.name}' ready: {is_ready} (Timer: {self.current_cooldown_timer:.2f}s).")
        return is_ready

    def reset_cooldown(self):
        """Resets the weapon's cooldown timer to its full duration. Call this after the weapon has attacked."""
        self.current_cooldown_timer = self.current_cooldown
        if DEBUG:
            print(f"[ActiveWeapons.reset_cooldown] Weapon '{self.name}' cooldown reset to {self.current_cooldown:.2f}s.")

# --- Functions to Manage Player's Active Weapons ---

def set_enemy_orchestrator(orchestrator_instance):
    global _enemy_orchestrator_instance
    _enemy_orchestrator_instance = orchestrator_instance
    set_enemy_orchestrator_for_melee_effects(orchestrator_instance)
    set_enemy_orchestrator_for_player_projectiles(orchestrator_instance)
    set_enemy_orchestrator_for_orbital_effects(orchestrator_instance)
    set_enemy_orchestrator_for_area_of_effect_effects(orchestrator_instance)

    if DEBUG:
        print("[GameplayLoop] EnemyOrchestrator instance set for WeaponEffectManager and its effects.")

def set_player_instance(player_instance_obj):
    global _player_instance
    _player_instance = player_instance_obj
    set_player_instance_for_orbital_effects(player_instance_obj)
    if DEBUG:
        print("[GameplayLoop] Player instance set for WeaponEffectManager and its effects.")

def initialize_player_weapons(weapon_name: str):
    global ACTIVE_PLAYER_WEAPONS
    ACTIVE_PLAYER_WEAPONS.clear()

    weapon_config = game_resources.manager.get_weapon_data(weapon_name)
    if weapon_config:
        weapon_instance = ActiveWeapons(weapon_name, weapon_config)
        ACTIVE_PLAYER_WEAPONS.append(weapon_instance)
        print(f"Player starting weapon '{weapon_name}' initialized.")
    else:
        print(f"WARNING: Weapon '{weapon_name}' not found in ResourceManager. Cannot initialize starting weapon.")

def add_player_weapon(weapon_name: str):
    global ACTIVE_PLAYER_WEAPONS
    weapon_config = game_resources.manager.get_weapon_data(weapon_name)
    if weapon_config:
        weapon_instance = ActiveWeapons(weapon_name, weapon_config)
        ACTIVE_PLAYER_WEAPONS.append(weapon_instance)
        if DEBUG:
            print(f"Player acquired new weapon '{weapon_name}'.")
    else:
        print(f"WARNING: Weapon '{weapon_name}' not found in ResourceManager. Cannot add weapon.")

def get_player_weapons() -> list[ActiveWeapons]:
    return ACTIVE_PLAYER_WEAPONS

def get_weapon_by_name(weapon_name: str) -> ActiveWeapons | None:
    for weapon in ACTIVE_PLAYER_WEAPONS:
        if weapon.name == weapon_name:
            return weapon
    return None

def reset_player_weapons():
    global ACTIVE_PLAYER_WEAPONS
    global _last_orbital_pattern_angle_by_weapon_name

    # Collect and sort weapon damage stats
    weapon_damage_stats = []
    for weapon in ACTIVE_PLAYER_WEAPONS:
        weapon_damage_stats.append((weapon.name, weapon.total_damage_dealt))

    # Sort by total_damage_dealt, highest to lowest
    sorted_weapon_damage_stats = sorted(weapon_damage_stats, key=lambda x: x[1], reverse=True)

    # Store in game_data
    game_data.game_data_stats["weapon_stats_on_run"] = sorted_weapon_damage_stats

    # Clear active player weapons
    ACTIVE_PLAYER_WEAPONS.clear()
    _last_orbital_pattern_angle_by_weapon_name.clear()
    if DEBUG:
        print("[WeaponEffectManager.reset_effects] All weapon effects and stored orbital pattern angles reset.")

# --- Weapon Effect Management ---

class WeaponEffectManager:
    """
    Manages the creation, updating, and providing renderable data for all active weapon effects.
    This class is the central point for weapon effect logic, decoupled from rendering.
    """
    def __init__(self):
        pass

    @staticmethod
    def trigger_attack(weapon_data: any, start_pos: tuple[float, float],
                       direction_vector: pygame.math.Vector2, source_type: str = "player"):
        """
        Creates and adds a new weapon effect based on the weapon's type and source.

        Args:
            weapon_data (any): The weapon instance (ActiveWeapons) for player,
                                or a dictionary of weapon stats (for enemies).
            start_pos (tuple[float, float]): The world position where the attack originates.
            direction_vector (pygame.math.Vector2): The direction vector of the attacker.
            source_type (str): "player" if triggered by player, "enemy" if by an enemy.
        """
        from src.game_mode import gameplay_render
        global _active_weapon_effects
        global _last_orbital_pattern_angle_by_weapon_name

        # Determine the type of attack effect based on source and weapon type
        attack_type = weapon_data.get("type") if isinstance(weapon_data, dict) else weapon_data.type

        # Get the necessary flags and data, defaulting for enemy if weapon_data is a dict
        mouse_aim_flag = False
        animated_flag = False
        target_random_enemy_flag = False
        random_initial_rotation_flag = False
        bounce_flag = False
        num_spawns = 1
        animation_frames = None
        animation_speed = 0.0

        if source_type == "player":
            # Check if we should play weapon sounds
            if settings_manager.get_settings("play_weapon_sound") is True:
                # Looking for the sound effect to play based off of the weapon name
                raw_name = weapon_data.name
                lowered_raw_name = raw_name.lower()
                name = lowered_raw_name.replace(" ", "_")
                audio_manager.play_sound(name)

            mouse_aim_flag = weapon_data.get_stat("mouse_aim")
            target_random_enemy_flag = weapon_data.get_stat("target_random_enemy")
            num_spawns = weapon_data.get_stat("num_spawns")
            animated_flag = weapon_data.base_animated if hasattr(weapon_data, 'base_animated') else False
            animation_frames = weapon_data.loaded_animation_frames if hasattr(weapon_data, 'loaded_animation_frames') else None
            animation_speed = weapon_data.animation_speed if hasattr(weapon_data, 'animation_speed') else 0.0
            bounce_flag = weapon_data.get_stat("bounce")  # --- NEW: Get bounce stat ---

            random_initial_rotation_flag = weapon_data.base_random_initial_rotation if hasattr(weapon_data, 'base_random_initial_rotation') else False
        else:
            # For enemy weapons, weapon_data is likely a dictionary from config
            # (If enemies needed these flags, they'd be read from the dict here)
            pass

        # Get camera offsets from gameplay_render
        camera_offset_x, camera_offset_y = gameplay_render.get_camera_offset()
        current_camera_world_rect = gameplay_render.get_camera_world_rect()

        if DEBUG:
            source_name = weapon_data.name if hasattr(weapon_data, 'name') else weapon_data.get('name', 'Unnamed')
            print(f"[WeaponEffectManager.trigger_attack] Triggering attack (Source: {source_type}) for weapon: {source_name} (Type: {attack_type}), "
                  f"Mouse Aim: {mouse_aim_flag}, Target Random Enemy: {target_random_enemy_flag}, Num Spawns: {num_spawns}, "
                  f"Animated: {animated_flag}, Random Init Rotation: {random_initial_rotation_flag}, "
                  f"Camera Offset: ({camera_offset_x:.2f}, {camera_offset_y:.2f}).")

        if source_type == "player":
            if attack_type == "melee":
                # Pass mouse_aim_flag and camera offsets to MeleeAttackEffect
                target_area = weapon_data.get_stat("target_area")
                target_direction_vectors = []

                # --- Relative 1 directional ---
                if target_area == "relative_front":
                    target_direction_vectors.append(direction_vector)
                elif target_area == "relative_back":
                    target_direction_vectors.append(-direction_vector)
                elif target_area == "relative_left":
                    target_direction_vectors.append(direction_vector.rotate(-90))
                elif target_area == "relative_right":
                    target_direction_vectors.append(direction_vector.rotate(90))

                # --- Relative multi-directional ---
                elif target_area == "relative_front_back":
                    target_direction_vectors.append(direction_vector)
                    target_direction_vectors.append(-direction_vector)
                elif target_area == "relative_left_right":
                    target_direction_vectors.append(direction_vector.rotate(-90))
                    target_direction_vectors.append(direction_vector.rotate(90))
                elif target_area == "relative_front_left_right":
                    target_direction_vectors.append(direction_vector)
                    target_direction_vectors.append(direction_vector.rotate(-90))
                    target_direction_vectors.append(direction_vector.rotate(90))

                # --- Absolute 1 directional ---
                elif target_area == "absolute_up":
                    target_direction_vectors.append(pygame.Vector2(0, -1))
                elif target_area == "absolute_down":
                    target_direction_vectors.append(pygame.Vector2(0, 1))
                elif target_area == "absolute_left":
                    target_direction_vectors.append(pygame.Vector2(-1, 0))
                elif target_area == "absolute_right":
                    target_direction_vectors.append(pygame.Vector2(1, 0))

                # --- Absolute multi-directional ---
                elif target_area == "absolute_up_down":
                    target_direction_vectors.append(pygame.Vector2(0, -1))
                    target_direction_vectors.append(pygame.Vector2(0, 1))
                elif target_area == "absolute_left_right":
                    target_direction_vectors.append(pygame.Vector2(-1, 0))
                    target_direction_vectors.append(pygame.Vector2(1, 0))
                elif target_area == "absolute_up_left_right":
                    target_direction_vectors.append(pygame.Vector2(0, -1))
                    target_direction_vectors.append(pygame.Vector2(-1, 0))
                    target_direction_vectors.append(pygame.Vector2(1, 0))
                elif target_area == "absolute_down_left_right":
                    target_direction_vectors.append(pygame.Vector2(0, 1))
                    target_direction_vectors.append(pygame.Vector2(-1, 0))
                    target_direction_vectors.append(pygame.Vector2(1, 0))
                elif target_area == "absolute_up_down_left_right":
                    target_direction_vectors.append(pygame.Vector2(0, -1))
                    target_direction_vectors.append(pygame.Vector2(0, 1))
                    target_direction_vectors.append(pygame.Vector2(-1, 0))
                    target_direction_vectors.append(pygame.Vector2(1, 0))
                else:
                    # Default to player's direction
                    target_direction_vectors.append(direction_vector)
                    if DEBUG:
                        print(f"Melee: Unknown target_area '{target_area}'. Defaulting to player's direction.")

                # Loop through the list of direction vectors and spawn a new effect for each
                for d_vector in target_direction_vectors:
                    effect = MeleeAttackEffect(weapon_data, start_pos, d_vector, mouse_aim=mouse_aim_flag,
                                               animated=animated_flag, camera_offset_x=camera_offset_x,
                                               camera_offset_y=camera_offset_y, animation_frames=animation_frames,
                                               animation_speed=animation_speed)
                    _active_weapon_effects.append(effect)
            elif attack_type == "projectile":
                # For player projectiles, target is always an enemy
                player_center_x, player_center_y = game_data.player.get_world_center()
                projectile_start_pos = (player_center_x, player_center_y)

                enemies = _enemy_orchestrator_instance.get_active_enemies()
                if enemies:
                    target_enemy = min(enemies, key=lambda e: pygame.math.Vector2
                                    (e.x + e.width / 2, e.y + e.height / 2).
                                    distance_to(projectile_start_pos))
                    final_target_pos = (target_enemy.x + target_enemy.width / 2,
                                        target_enemy.y + target_enemy.height / 2)
                else:
                    # If no enemies, fire in player's direction
                    final_target_pos = (player_center_x + direction_vector.x * 500,
                                        player_center_y + direction_vector.y * 500)

                # Pass mouse_aim_flag, camera offsets and the new bounce_flag to ProjectileEffect
                effect = ProjectileEffect(weapon_data, projectile_start_pos, final_target_pos, mouse_aim=mouse_aim_flag,
                                          animated=animated_flag, camera_offset_x=camera_offset_x,
                                          camera_offset_y=camera_offset_y, animation_frames=animation_frames,
                                          animation_speed=animation_speed, bounce=bounce_flag)
                _active_weapon_effects.append(effect)
            elif attack_type == "orbital":
                # Get the number of orbitals to spawn for this weapon's current level.
                num_orbitals_to_spawn_this_trigger = weapon_data.get_stat("orbitals")
                player_center_x, player_center_y = game_data.player.get_world_center()

                # Get the current pattern angle for this weapon type.
                current_pattern_start_angle = _last_orbital_pattern_angle_by_weapon_name.get(weapon_data.name, 0.0)
                if DEBUG:
                    print(f"[WeaponEffectManager.trigger_attack] Orbital weapon '{weapon_data.name}' - "
                          f"Retrieved pattern start angle: {current_pattern_start_angle:.2f}.")

                for i in range(num_orbitals_to_spawn_this_trigger):
                    angle_offset_for_this_orbital = (i * (360 / num_orbitals_to_spawn_this_trigger)) if num_orbitals_to_spawn_this_trigger > 0 else 0
                    initial_angle = (current_pattern_start_angle + angle_offset_for_this_orbital) % 360

                    effect = OrbitalEffect(
                        weapon_data,
                        (player_center_x, player_center_y),
                        weapon_data.get_stat("duration"),
                        initial_angle,
                        animated=animated_flag,
                        animation_frames = animation_frames,
                        animation_speed = animation_speed
                    )
                    _active_weapon_effects.append(effect)
                    if DEBUG:
                        print(f"[WeaponEffectManager.trigger_attack] Spawned orbital {i+1} with initial angle: {initial_angle:.2f}.")

                if DEBUG:
                    print(f"[WeaponEffectManager.trigger_attack] Orbital weapon '{weapon_data.name}' triggered.")

            elif attack_type == "aoe":
                aoe_world_pos = start_pos  # AoE starts at player's position, can be adjusted by mouse_aim inside AoE class
                effect = AreaOfEffectEffect(weapon_data, aoe_world_pos, weapon_data.get_stat("duration"),
                                            mouse_aim=mouse_aim_flag,
                                            target_random_enemy=target_random_enemy_flag,
                                            num_spawns=num_spawns,
                                            animated=animated_flag,
                                            camera_offset_x=camera_offset_x, camera_offset_y=camera_offset_y,
                                            animation_frames=animation_frames,
                                            animation_speed=animation_speed,
                                            current_camera_world_rect=current_camera_world_rect,
                                            random_initial_rotation=random_initial_rotation_flag)
                _active_weapon_effects.append(effect)
            else:
                print(
                    f"WARNING: Unknown player weapon type '{attack_type}'. No effect triggered for {weapon_data.name}.")
        elif source_type == "enemy":
            if attack_type == "projectile":
                # For enemy projectiles, target is always the player
                enemy_center_x, enemy_center_y = start_pos  # start_pos is the enemy's center
                player_center_x, player_center_y = game_data.player.get_world_center()

                # EnemyProjectileEffect takes the enemy's weapon data (dict) and targets the player
                effect = EnemyProjectileEffect(weapon_data, (enemy_center_x, enemy_center_y),
                                               (player_center_x, player_center_y))
                _active_weapon_effects.append(effect)
            else:
                print(f"WARNING: Unknown enemy weapon type '{attack_type}'. No effect triggered.")
        else:
            print(f"WARNING: Unknown attack source type '{source_type}'. No effect triggered.")

    @staticmethod
    def update_effects(dt: float):
        """
        Updates all active weapon effects, handles their lifespan, and checks collisions.
        Also updates the overall orbital pattern angle based on active orbitals.
        """
        global _active_weapon_effects
        global _last_orbital_pattern_angle_by_weapon_name

        # Temporary dictionary to store the current angle of one active orbital per weapon type
        current_active_orbital_angles: dict[str, float] = {}

        effects_to_keep = []
        for effect in _active_weapon_effects:
            effect.update(dt)
            if effect.is_active:
                effect.check_collisions_and_apply_damage()
                if isinstance(effect, OrbitalEffect):
                    # Store the angle of an active orbital for this weapon type
                    if effect.stats_source.name not in current_active_orbital_angles:
                        current_active_orbital_angles[effect.stats_source.name] = effect.get_current_orbit_angle()
                        if DEBUG:
                            print(f"[WeaponEffectManager.update_effects] Tracking active orbital for '{effect.stats_source.name}'. Current angle: {effect.get_current_orbit_angle():.2f}.")
                effects_to_keep.append(effect)

        # Update _last_orbital_pattern_angle_by_weapon_name based on found active orbitals
        for weapon_name, angle in current_active_orbital_angles.items():
            _last_orbital_pattern_angle_by_weapon_name[weapon_name] = angle
            if DEBUG:
                print(f"[WeaponEffectManager.update_effects] Stored last orbital pattern angle for '{weapon_name}': {angle:.2f}.")

        _active_weapon_effects = effects_to_keep

    @staticmethod
    def get_renderable_effects() -> list['WeaponEffectBase']:
        """
        Returns a flat list of all active weapon effects that need to be rendered.
        This handles 'factory' AoE effects by including their individual children's
        render data themselves.
        """
        renderable_effects = []
        for effect in _active_weapon_effects:
            if effect.is_active:
                # If an AoE effect is a 'factory', it will have its own list of children
                # We need to explicitly check if it's the AoE factory and append its children's render data
                if isinstance(effect, AreaOfEffectEffect) and effect.num_spawns > 1:
                    # Append the children of the AoE factory
                    for child_effect in effect.individual_aoe_instances:
                        if child_effect.is_active:
                            renderable_effects.append(child_effect)
                else:
                    # For all other effects, or single AoE effects, just append them directly
                    renderable_effects.append(effect)
        return renderable_effects

    @staticmethod
    def reset_effects():
        """Clears all active weapon effects (e.g., at game over or stage restart)."""
        global _active_weapon_effects
        global _last_orbital_pattern_angle_by_weapon_name
        _active_weapon_effects.clear()
        _last_orbital_pattern_angle_by_weapon_name.clear()  # Also clear stored angles
        if DEBUG:
            print("[WeaponEffectManager.reset_effects] All weapon effects and stored orbital pattern angles reset.")

# Instantiate the manager to be used by other modules
weapon_effect_manager = WeaponEffectManager()