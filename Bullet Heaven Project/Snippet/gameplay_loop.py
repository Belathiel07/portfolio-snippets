# ---
import math
import pygame
import random
# ---
from src.core import game_data
from src.game_mode import gameplay_render
from src.core import game_resources
from src.core import screen_state
from src.systems.weapon_manager import weapon_manager

# --- DEBUG Flag ---
DEBUG = False # Set to True for debugging

# --- Global Game State Variables ---
GAME_TIME = 0.0
_game_start_ticks = 0
_current_screen_width = 0
_current_screen_height = 0

# --- Continuous Spawning Control Variables ---
_spawn_event_index = 0
_time_until_next_enemy_spawn = 0.0 # This is the timer that decrements
_ENEMY_REFILL_INTERVAL = 0.125 # Time in seconds between individual enemy spawns to refill the pool

# --- Global Variables for Current Spawn Event State ---
_current_target_enemy_count = 0  # The 'count' from the active spawn_schedule entry
_current_enemy_weights = {}      # The 'enemies' dictionary from the active spawn_schedule entry

# --- Global List for Active EXP Gems ---
ACTIVE_EXP_GEMS = []

_enemy_orchestrator_instance = None

def set_enemy_orchestrator(orchestrator_instance):
    """
    Sets the single instance of EnemyOrchestrator for this module to use.
    This should be called once from main.
    """
    global _enemy_orchestrator_instance
    _enemy_orchestrator_instance = orchestrator_instance
    if DEBUG:
        print("[GameplayLoop] EnemyOrchestrator instance set.")

def reset_game_time():
    """
    Resets the global game time by setting the start tick to the current tick.
    Should be called after loading a new run or whenever game time needs a reset.
    """
    global GAME_TIME, _game_start_ticks
    _game_start_ticks = pygame.time.get_ticks() # Capture the current absolute tick time
    GAME_TIME = 0.0 # Also explicitly set GAME_TIME to 0.0 for consistency
    if DEBUG:
        print(f"[GameplayLoop] _game_start_ticks set to {_game_start_ticks}. GAME_TIME reset to 0.0.")

def reset_game_state():
    """
    Resets all game-run specific global variables and managers to their initial states.
    Called at the end of a game run (e.g., player death, stage clear).
    """
    global GAME_TIME, _spawn_event_index, _current_screen_width, _current_screen_height
    global ACTIVE_EXP_GEMS, _time_until_next_enemy_spawn
    global _current_target_enemy_count, _current_enemy_weights, _game_start_ticks
    global _enemy_orchestrator_instance

    GAME_TIME = 0.0
    _game_start_ticks = pygame.time.get_ticks()
    _spawn_event_index = 0
    _current_screen_width = 0
    _current_screen_height = 0
    ACTIVE_EXP_GEMS.clear()
    _time_until_next_enemy_spawn = 0.0
    _current_target_enemy_count = 0
    _current_enemy_weights = {}
    weapon_manager.WeaponEffectManager.reset_effects()

    if _enemy_orchestrator_instance:
        game_data.game_data_stats["total_killed_on_run"] = _enemy_orchestrator_instance.get_total_killed()
        _enemy_orchestrator_instance.reset_enemies()
        _enemy_orchestrator_instance.initialize_enemy_grid() # Initialize the grid when resetting game state
    else:
        if DEBUG:
            print("[GameplayLoop] WARNING: EnemyOrchestrator not set during reset_game_state.")

    weapon_manager.reset_player_weapons()

    # Reset player character state
    if game_data.player:
        game_data.player.current_hp = game_data.player.max_hp
        game_data.player.invincible_timer = 0.0
        game_data.player.is_flashing_red = False
        game_data.player.world_x = 0.0
        game_data.player.world_y = 0.0
        game_data.player.direction = "down"
        game_data.player.last_move_direction = "down"
        game_data.player.animation_frame = 0
        game_data.player.animation_timer = 0.0
        game_data.player.is_active = True
        if DEBUG:
            print("[GameplayLoop] Player state reset.")
    else:
        if DEBUG:
            print("[GameplayLoop] WARNING: game_data.player is None during reset_game_state. Cannot reset player.")

    if DEBUG:
        print("[GameplayLoop] Game state fully reset.")

def update_game_state(dt):
    """
    Updates the entire game state for one frame. This includes:
    - Incrementing game time.
    - Spawning enemies based on the stage schedule.
    - Updating enemy logic (movement, animation).
    - Handling player weapon attacks.
    - Checking for collisions between player/enemies and weapons/enemies.
    - Handling player taking damage.
    - Handling EXP gem collection.
    - Checking stage completion conditions.
    """
    global GAME_TIME
    global _enemy_orchestrator_instance

    if not _enemy_orchestrator_instance:
        if DEBUG:
            print("[GameplayLoop] ERROR: EnemyOrchestrator instance not set. Skipping enemy updates.")
        return

    GAME_TIME = (pygame.time.get_ticks() - _game_start_ticks) / 1000.0

    # Update the Item Manager to handle temporary buffs
    if hasattr(game_data, 'item_manager') and game_data.item_manager:
        game_data.item_manager.update(dt)

    # --- Step 1: Get Camera World Rectangle ---
    # The camera's current view in world coordinates, provided by gameplay_render
    camera_world_rect = gameplay_render.get_camera_world_rect()

    # --- Step 2: Handle Enemy Spawning & Update Enemies ---
    _handle_enemy_spawning(dt, camera_world_rect)  # Pass camera_world_rect for spawn position
    _enemy_orchestrator_instance.update_enemies(dt, camera_world_rect)  # Update enemies, passing camera for culling/relocation

    # --- Step 3: Handle Player Weapon Attacks ---
    # Player's position for weapon attacks is accessed directly from the player instance
    player_pos = game_data.player.get_world_center()
    player_direction_vector = _get_direction_vector(game_data.player.last_move_direction)  # Use player instance's direction

    # Update weapon effects and trigger attacks if ready
    for weapon in weapon_manager.get_player_weapons():
        weapon.update(dt)
        if weapon.is_ready_to_attack():
            weapon_manager.weapon_effect_manager.trigger_attack(weapon, player_pos, player_direction_vector)
            weapon.reset_cooldown()

    weapon_manager.weapon_effect_manager.update_effects(dt)

    # --- Step 4: Check Collisions ---
    _check_player_enemy_collisions()
    _check_weapon_enemy_collisions()

    # --- Step 5: Handle EXP Gem Collection ---
    _handle_exp_gem_collection(dt)

    # --- Step 6: Check for Game Over ---
    if game_data.player and game_data.player.current_hp <= 0:
        if DEBUG:
            print("[GameplayLoop] Player HP dropped to 0! Game Over.")
        # Future: Transition to a game over screen
        pass

    # --- Step 7: Check Stage Completion ---
    _check_stage_completion()

def _get_current_world_dimensions() -> tuple[float, float]:
    """Helper to retrieve current world dimensions from game_data.STAGE_CACHE."""
    stage_config = game_data.STAGE_CACHE
    world_width = float(stage_config.get("world_width", 20000.0))
    world_height = float(stage_config.get("world_height", 20000.0))
    return world_width, world_height

def _get_direction_vector(direction_str: str) -> pygame.math.Vector2:
    """
    Converts a direction string to a Pygame Vector2.
    This helper is still needed here as weapon_manager uses it.
    """
    if direction_str == "up":
        return pygame.math.Vector2(0, -1)
    elif direction_str == "down":
        return pygame.math.Vector2(0, 1)
    elif direction_str == "left":
        return pygame.math.Vector2(-1, 0)
    elif direction_str == "right":
        return pygame.math.Vector2(1, 0)
    return pygame.math.Vector2(0, 1)

def _handle_enemy_spawning(dt: float, camera_world_rect: pygame.Rect):
    """
    Manages enemy spawning based on the current stage's spawn schedule.
    Spawn positions are calculated relative to the camera_world_rect.
    This now handles both regular enemy refilling and one-time boss spawns.
    """
    global _spawn_event_index, _time_until_next_enemy_spawn
    global _current_target_enemy_count, _current_enemy_weights
    global _enemy_orchestrator_instance

    stage_config = game_data.STAGE_CACHE
    if not stage_config or "spawn_schedule" not in stage_config:
        if DEBUG:
            print("[GameplayLoop] WARNING: Stage config or spawn_schedule is missing. Cannot manage enemy spawning.")
        return

    spawn_schedule = stage_config.get("spawn_schedule", [])
    if not spawn_schedule:
        return

    if _spawn_event_index < len(spawn_schedule) and GAME_TIME >= spawn_schedule[_spawn_event_index]["time"]:
        spawn_event = spawn_schedule[_spawn_event_index]

        if "boss" in spawn_event:
            # Handle boss spawning
            boss_type_to_spawn = spawn_event["boss"]
            # No check for active boss here, as per user's request: spawn regardless if previous boss is alive.

            # Fetch boss dimensions for accurate spawn position calculation
            boss_config = game_resources.manager.get_enemy_data(boss_type_to_spawn)
            boss_width = boss_config.get("loaded_sprites", {}).get("down", [pygame.Surface((32, 32))])[
                0].get_width() if boss_config.get("loaded_sprites") else 32
            boss_height = boss_config.get("loaded_sprites", {}).get("down", [pygame.Surface((32, 32))])[
                0].get_height() if boss_config.get("loaded_sprites") else 32

            spawn_world_x, spawn_world_y, _ = _enemy_orchestrator_instance.calculate_enemy_spawn_position(
                boss_width, boss_height, camera_world_rect
            )
            _enemy_orchestrator_instance.spawn_boss(boss_type_to_spawn, spawn_world_x, spawn_world_y)
            if DEBUG:
                print(f"[GameplayLoop] Triggered boss spawn for: {boss_type_to_spawn} at time {GAME_TIME:.1f}s")
        else:
            # Handle regular enemy spawning (refilling type)
            _current_target_enemy_count = spawn_event.get("count", 0)
            _current_enemy_weights = spawn_event.get("enemies", {})
            if DEBUG:
                print(f"[GameplayLoop] Activating new spawn phase: event index {_spawn_event_index} (Time: {spawn_event['time']}s) "
                    f"Target Count: {_current_target_enemy_count}, Weights: {_current_enemy_weights}")

        _spawn_event_index += 1 # Move to the next event for future time checks

    # Decrement the spawn timer for regular enemies
    _time_until_next_enemy_spawn -= dt

    # Check if it's time to spawn a new regular enemy AND if we are below the target count
    # This logic only applies to regular "refilling" spawns, not boss spawns
    if _time_until_next_enemy_spawn <= 0 and \
            len(_enemy_orchestrator_instance.get_active_enemies()) < _current_target_enemy_count:
        if not _current_enemy_weights:
            if DEBUG:
                print("[GameplayLoop] WARNING: No enemy types defined for current active spawn event. Skipping regular enemy spawn.")
            _time_until_next_enemy_spawn = _ENEMY_REFILL_INTERVAL # Still respect interval
            return

        enemy_types = list(_current_enemy_weights.keys())
        weights = list(_current_enemy_weights.values())

        if enemy_types: # Ensure there's at least one enemy type to choose from
            chosen_enemy_type = random.choices(enemy_types, weights=weights, k=1)[0]

            # Get enemy's actual dimensions from ResourceManager to prevent spawning partially in-bounds
            enemy_config = game_resources.manager.get_enemy_data(chosen_enemy_type)
            # Default to 32x32 if sprite info is missing
            enemy_width = enemy_config.get("loaded_sprites", {}).get("down", [pygame.Surface((32, 32))])[
                0].get_width() if enemy_config.get("loaded_sprites") else 32
            enemy_height = enemy_config.get("loaded_sprites", {}).get("down", [pygame.Surface((32, 32))])[
                0].get_height() if enemy_config.get("loaded_sprites") else 32

            spawn_world_x, spawn_world_y, _ = _enemy_orchestrator_instance.calculate_enemy_spawn_position(
                enemy_width, enemy_height, camera_world_rect
            )
            _enemy_orchestrator_instance.spawn_enemy(chosen_enemy_type, spawn_world_x, spawn_world_y)

            if DEBUG:
                print(f"[GameplayLoop] Spawned regular enemy {chosen_enemy_type}. "
                      f"Active enemies: {len(_enemy_orchestrator_instance.get_active_enemies())}/{_current_target_enemy_count}")

        _time_until_next_enemy_spawn = _ENEMY_REFILL_INTERVAL # Reset timer for the next individual spawn

def _check_player_enemy_collisions():
    """
    Checks for collisions between the player and active enemies.
    Applies damage to the player if a collision occurs and player is not invincible.
    """
    global _enemy_orchestrator_instance

    if not game_data.player:
        if DEBUG:
            print("[GameplayLoop] WARNING: Player instance is None. Skipping player-enemy collision check.")
        return

    player_rect = game_data.player.get_rect()
    player_mask = game_data.player.get_current_mask()

    for enemy in _enemy_orchestrator_instance.get_active_enemies():
        enemy.rect.topleft = (int(enemy.x), int(enemy.y))

        # Broad phase collision check (rectangle overlap)
        if player_rect.colliderect(enemy.rect):
            enemy_mask = enemy.get_mask()
            offset_x = enemy.rect.x - player_rect.x
            offset_y = enemy.rect.y - player_rect.y

            if player_mask and enemy_mask and player_mask.overlap(enemy_mask, (offset_x, offset_y)):
                if DEBUG:
                    print(f"Player collided with enemy {enemy.id} ({enemy.type})!")

                # PlayerCharacter.take_damage handles invincibility, HP reduction, and flashing
                if game_data.player.take_damage(enemy.dmg):
                    if DEBUG:
                        print("Game Over! Player HP reached 0.")

def _check_weapon_enemy_collisions():
    """
    Checks for collisions between active weapon effects and enemies.
    Applies damage to enemies if a collision occurs.
    """
    global _enemy_orchestrator_instance
    active_effects = weapon_manager.weapon_effect_manager.get_renderable_effects()

    for effect in active_effects:
        hit_enemy_ids = effect.check_collisions_and_apply_damage()
        if DEBUG and hit_enemy_ids:
            for enemy_id in hit_enemy_ids:
                print(f"Weapon effect '{effect.weapon_name}' hit enemy ID: {enemy_id}!")

def _handle_exp_gem_collection(dt: float):
    """
    Checks if the player collects any experience gems.
    Removes collected gems and awards experience.
    """
    global ACTIVE_EXP_GEMS

    if not game_data.player:
        if DEBUG:
            print("[GameplayLoop] WARNING: Player instance is None. Skipping EXP gem collection check.")
        return

    player_center_x, player_center_y = game_data.player.get_world_center()
    player_pickup_radius = game_data.player.pickup_range

    gems_to_keep = []
    for gem in ACTIVE_EXP_GEMS:
        # Calculate distance from gem's center to player's center
        gem_center_x = gem.x + (gem.sprite.get_width() / 2) if gem.sprite else gem.x
        gem_center_y = gem.y + (gem.sprite.get_height() / 2) if gem.sprite else gem.y

        distance = math.hypot(player_center_x - gem_center_x, player_center_y - gem_center_y)

        if not gem.is_attracted and distance <= player_pickup_radius:
            gem.is_attracted = True # Once attracted, stays attracted

        gem.update(dt, (player_center_x, player_center_y))

        if gem.is_active:
            gems_to_keep.append(gem)
        else:
            if DEBUG:
                print(f"Player collected ExpGem {gem.id} with value {gem.value}!")
            game_data.player.add_experience(gem.value)
            # audio_manager.play_sfx("exp_collect")

    ACTIVE_EXP_GEMS = gems_to_keep

def update_spawn_parameters_from_screen():
    """
    Recalculates and caches current screen dimensions.
    This function is called when screen size might change (e.g., resolution change).
    """
    global _current_screen_width, _current_screen_height
    screen = pygame.display.get_surface()
    _current_screen_width = screen.get_width()
    _current_screen_height = screen.get_height()
    if DEBUG:
        print(f"[GameplayLoop] Screen dimensions updated to: {_current_screen_width}x{_current_screen_height}")

def _draw_enemies(screen, camera_offset_x, camera_offset_y):
    """
    Draws all active enemies on the screen.
    This function needs to be called from your main rendering loop.
    """
    global _enemy_orchestrator_instance # Need to access the global instance

    if not _enemy_orchestrator_instance:
        if DEBUG:
            print("[GameplayLoop] WARNING: EnemyOrchestrator instance not set. Skipping enemy drawing.")
        return

    for enemy in _enemy_orchestrator_instance.get_active_enemies():
        if enemy.current_sprite:
            enemy_screen_x = enemy.x - camera_offset_x
            enemy_screen_y = enemy.y - camera_offset_y
            screen.blit(enemy.current_sprite, (int(enemy_screen_x), int(enemy_screen_y)))


def _check_stage_completion():
    """
    Checks the conditions for stage completion.
    Stage completion requires all bosses to be defeated AND a certain time to have elapsed.
    """
    global GAME_TIME
    global _enemy_orchestrator_instance

    stage_config = game_data.STAGE_CACHE
    if not stage_config:
        if DEBUG:
            print("[GameplayLoop] WARNING: Stage config is missing. Cannot check stage completion.")
        return

    stage_end_time = stage_config.get("stage_end_time", 1200.0)  # Default placeholder for stage end time

    # Stage completion requires ALL bosses to be defeated AND time elapsed
    if not _enemy_orchestrator_instance.is_any_boss_alive() and GAME_TIME >= stage_end_time:
        game_data.LAST_GAME_WAS_VICTORY = True
        screen_state.set_screen_direct("victory")
        game_data.game_data_stats["current_stage_cleared"] = True  # Example flag
        print("--- STAGE CLEARED (ALL BOSSES DEFEATED & TIME ELAPSED) ---")