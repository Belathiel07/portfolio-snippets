import pygame
import math

# --- DEBUG Flag ---
DEBUG = False  # Set to True for debugging messages

class WeaponEffectBase:
    """
    Base class for all weapon effects (visuals, hitboxes, etc.).
    These effects are managed by WeaponEffectManager and are responsible for
    their own update logic and collision detection/damage application.
    They expose their state for external rendering.
    """

    def __init__(self, stats_source: any, world_pos: tuple[float, float], source_type: str,
                 mouse_aim: bool = False, target_random_enemy: bool = False, num_spawns: int = 1,
                 animated: bool = False, camera_offset_x: float = 0.0, camera_offset_y: float = 0.0,
                 animation_frames: list[pygame.Surface] | None = None, animation_speed: float = 0.0,
                 bounce: bool = False):
        """
        Args:
            stats_source (any): The object or dictionary providing weapon stats (e.g., ActiveWeapons instance, or enemy weapon config dict).
            world_pos (tuple[float, float]): Initial world position of the effect.
            source_type (str): "player" if from player, "enemy" if from an enemy. Determines collision target.
            mouse_aim (bool): True if this effect should aim towards the mouse cursor.
            target_random_enemy (bool): True if this effect should target a random enemy. (New)
            num_spawns (int): The number of effects to spawn. (New)
            animated (bool): True if this effect uses sprite-sheet animation.
            camera_offset_x (float): The current camera X offset (for mouse aiming).
            camera_offset_y (float): The current camera Y offset (for mouse aiming).
            animation_frames (list[pygame.Surface] | None): List of surfaces for sprite animation.
            animation_speed (float): Frames per second for sprite animation.
            bounce (bool): True if this effect should bounce off targets. (New)
        """
        self.stats_source = stats_source
        self.world_pos = list(world_pos)
        self._int_world_pos = (int(world_pos[0]), int(world_pos[1]))
        self.is_active = True
        self.source_type = source_type
        self.hit_targets_ids = set()

        self.mouse_aim = mouse_aim
        # The base class doesn't strictly need target_random_enemy or num_spawns if it doesn't use them,
        # but they must be in __init__'s signature to allow AreaOfEffectEffect to pass them to super().
        # self.target_random_enemy = target_random_enemy # Can be added if needed for base class logic
        # self.num_spawns = num_spawns # Can be added if needed for base class logic
        # self.bounce = bounce # Can be added if needed for base class logic

        self.camera_offset_x = camera_offset_x
        self.camera_offset_y = camera_offset_y

        # --- Animation Properties ---
        self.animated = animated
        self.animation_frames: list[pygame.Surface] = animation_frames if animation_frames is not None else []
        self.animation_speed = animation_speed  # Frames per second (FPS)
        self.current_frame_index = 0
        self.frame_timer = 0.0  # Time accumulated since last frame change

        original_sprite = stats_source.get_sprite() if hasattr(stats_source, 'get_sprite') else None

        # Apply area increase if applicable (mostly for player weapons)
        area_increase_value = 0.0
        if hasattr(stats_source, 'get_stat') and self.source_type == "player":
            area_increase_value = stats_source.get_stat("area_increase")

        # Determine initial sprite for rendering and mask
        if self.animated and self.animation_frames:
            # Use the first animation frame as the initial sprite
            initial_sprite = self.animation_frames[0]
            if DEBUG:
                print(f"BaseWeaponEffect: Initialized with animated sprite: {initial_sprite.get_size()}")
        elif original_sprite:
            initial_sprite = original_sprite
            if DEBUG:
                print(f"BaseWeaponEffect: Initialized with static sprite: {initial_sprite.get_size()}")
        else:
            # Fallback for no sprite, create a basic placeholder
            initial_sprite = pygame.Surface((32, 32), pygame.SRCALPHA)
            if self.source_type == "player":
                initial_sprite.fill((0, 255, 0, 150))  # Green for player
            else:
                initial_sprite.fill((255, 0, 0, 150))  # Red for enemy
            if DEBUG:
                print(f"BaseWeaponEffect: Initialized with placeholder sprite: {initial_sprite.get_size()}")

        # Scale the initial sprite based on area_increase
        if initial_sprite:
            original_width, original_height = initial_sprite.get_size()
            scale_factor = 1 + (area_increase_value / 100.0)  # area_increase is a percentage, e.g., 10 for 10%
            new_width = original_width * scale_factor
            new_height = original_height * scale_factor
            self.render_sprite = pygame.transform.scale(initial_sprite, (int(new_width), int(new_height)))
        else:
            self.render_sprite = initial_sprite  # Should be a placeholder at this point

        self.render_rect: pygame.Rect | None = self.render_sprite.get_rect(
            center=(int(world_pos[0]), int(world_pos[1])))
        self.mask = pygame.mask.from_surface(self.render_sprite)

        self.render_alpha: int = 255
        self.render_angle: float = 0.0

    def _get_angle_to_mouse(self, current_world_pos: tuple[float, float]) -> float:
        """Helper to calculate angle from current position to mouse cursor."""
        mouse_x, mouse_y = pygame.mouse.get_pos()
        # Adjust mouse position to world coordinates using camera offset
        mouse_world_x = mouse_x + self.camera_offset_x
        mouse_world_y = mouse_y + self.camera_offset_y

        direction_vector = pygame.math.Vector2(mouse_world_x, mouse_world_y) - pygame.math.Vector2(current_world_pos)

        if direction_vector.length() > 0:
            return direction_vector.angle_to(pygame.math.Vector2(0, -1))
        return 0.0

    def _update_sprite_animation(self, dt: float):
        """
        Updates the current frame of the sprite animation.
        This method should be called by subclasses in their update() method if animated is True.
        """
        if not self.animated or not self.animation_frames or self.animation_speed <= 0:
            return

        self.frame_timer += dt
        time_per_frame = 1.0 / self.animation_speed

        if self.frame_timer >= time_per_frame:
            self.frame_timer -= time_per_frame  # Subtract to keep excess time for smooth animation
            self.current_frame_index = (self.current_frame_index + 1) % len(self.animation_frames)

            # Update the render_sprite and mask
            old_center = self.render_rect.center if self.render_rect else self.world_pos

            # Get the raw new frame from animation_frames
            raw_new_frame = self.animation_frames[self.current_frame_index]

            # This ensures the scaling updates with weapon levels
            current_area_increase = 0.0
            if hasattr(self.stats_source, 'get_stat') and self.source_type == "player":
                current_area_increase = self.stats_source.get_stat("area_increase")

            original_width, original_height = raw_new_frame.get_size()
            scale_factor = 1 + (current_area_increase / 100.0)  # current_area_increase is a percentage
            new_width = original_width * scale_factor
            new_height = original_height * scale_factor

            self.render_sprite = pygame.transform.scale(raw_new_frame, (int(new_width), int(new_height)))
            self.render_rect = self.render_sprite.get_rect(center=(int(old_center[0]), int(old_center[1])))
            self.mask = pygame.mask.from_surface(self.render_sprite)

            if DEBUG:
                print(f"Animation: Updated to frame {self.current_frame_index}")

    def update(self, dt: float):
        """Update effect state (e.g., movement, animation timers)."""
        # Call the sprite animation update if this effect is animated
        self._update_sprite_animation(dt)
        pass  # To be overridden by specific effect types

    def check_collisions_and_apply_damage(self):
        """
        Checks for collisions and applies damage.
        To be overridden by specific effect types.
        """
        pass

    def get_render_data(self) -> list[dict]: # <--- CHANGED RETURN TYPE HINT
        """
        Returns the necessary data for rendering this effect.
        To be overridden by specific effect types.
        """
        return [] # <--- CHANGED DEFAULT RETURN VALUE