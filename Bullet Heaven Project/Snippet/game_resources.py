import os
import pygame

# --- ResourceManager Class ---
class ResourceManager:
    """
    Manages all loaded static game assets and configuration data.
    Acts as a centralized cache and single source of truth for resources.
    """
    def __init__(self):
        self.base_path = None
        # Configuration Data
        self.stages = {}                    # Stores all stage configurations (from .stages.json)
        self.enemies = {}                   # Stores all enemy configurations and their loaded sprites/masks (from .enemies.json)
        self.characters = {}                # Stores all character configurations and their loaded sprites (from .characters.json)
        self.weapons = {}                   # Stores all weapon configurations and their loaded images/masks (from .weapons.json)
        self.ui_buttons = {}                # Stores UI screen and button configurations (from .screens.json)
        self.audio_configs = {}             # Stores audio configurations (paths for music, pre-loaded Sound objects for SFX)
        self.levels = {}                    # Stores pre-calculated EXP requirements for each level (from .levels.json)
        self.neutral_items = {}             # Stores all neutral item configurations and their loaded images

        # Loaded Asset Objects (Pygame Surfaces, Fonts, Sounds, etc.)
        self.ui_assets = {}                 # Stores loaded UI images (pygame.Surface objects)
        self.game_fonts = {}                # Stores loaded game fonts (pygame.font.Font objects) - for general game text
        self.ui_fonts = {}                  # Stores loaded UI fonts (pygame.font.Font objects) - for UI text at various sizes
        self.exp_gem_sprites = {}           # Stores loaded EXP gem sprites (pygame.Surface objects)
        self.player_effect_surfaces = {}    # Stores reusable surfaces like the red tint for player effects
        self.stage_backgrounds = {}         # Stores loaded stage background images (pygame.Surface objects)
        self.image_cache = {}               # Cache for dynamically loaded images (e.g., animation frames)
        self.obstacle_images = {}           # Stores loaded obstacle images for active stage

        # Loading Screen Animation Assets
        self.loading_animation_frames = []  # List to hold loaded pygame.Surface objects for animation
        self.loading_animation_frame_duration = 0.1 # Default time (in seconds) each frame is displayed

        # --- Current World Dimensions (for the active stage) ---
        self.current_world_width: float = 0.0
        self.current_world_height: float = 0.0

        # --- Dynamic Runtime Assets ---
        self.blurred_mid_game_background: pygame.Surface = None

    # --- Public Getters (to be used by other modules) ---

    def get_image(self, path: str) -> pygame.Surface | None:
        """
        Loads an image from the given path, caches it, and returns the Pygame Surface.
        This is used for dynamic image loading, e.g., animation frames.
        """
        full_asset_path = os.path.join(self.base_path, path)
        if full_asset_path in self.image_cache:
            return self.image_cache[full_asset_path]
        try:
            image = pygame.image.load(full_asset_path).convert_alpha()
            self.image_cache[full_asset_path] = image
            return image
        except pygame.error as e:
            print(f"ERROR: ResourceManager: Could not load image from full path '{full_asset_path}' (original path: '{path}'): {e}")
            return None

    def get_stage_config(self, stage_id: str) -> dict:
        """Retrieves the configuration data for a specific stage."""
        return self.stages.get(str(stage_id), {})

    def get_enemy_data(self, enemy_id: str) -> dict:
        """Retrieves the full loaded data for a specific enemy type (config, sprites, masks)."""
        return self.enemies.get(str(enemy_id), {})

    def get_character_data(self, char_id: str) -> dict:
        """Retrieves the full loaded data for a specific character (config, sprites)."""
        return self.characters.get(str(char_id), {})

    def get_weapon_data(self, weapon_id: str) -> dict:
        """Retrieves the full loaded data for a specific weapon (config, image, mask)."""
        return self.weapons.get(str(weapon_id), {})

    def get_ui_button_config(self) -> dict:
        """Retrieves the entire UI button/screen configuration map."""
        return self.ui_buttons

    def get_ui_asset(self, asset_name: str, default_size=(100, 50)) -> pygame.Surface:
        """Retrieves a loaded UI image asset."""
        asset = self.ui_assets.get(asset_name)
        if asset:
            return asset
        print(f"[ResourceManager] Warning: UI asset '{asset_name}' not found. Using placeholder.")
        placeholder = pygame.Surface(default_size, pygame.SRCALPHA)
        placeholder.fill((100, 100, 100, 150))
        return placeholder

    def get_neutral_item_data(self, neutral_id: str) -> dict:
        """Retrieves the full loaded data for a specific neutral item (config, image)."""
        return self.neutral_items.get(str(neutral_id), {})

    def get_audio_sfx(self, sfx_name: str) -> pygame.mixer.Sound:
        """Retrieves a loaded sound effect object."""
        return self.audio_configs.get("sfx", {}).get(sfx_name)

    def get_audio_music_path(self, music_name: str) -> str:
        """Retrieves the path for a music track (music remains path-based for streaming)."""
        return self.audio_configs.get("music", {}).get(music_name)

    def get_game_font(self, size: int) -> pygame.font.Font:
        """Retrieves the primary game font at a specific size."""
        return self.game_fonts.get(size)

    def get_ui_font(self, size: int) -> pygame.font.Font:
        """Retrieves a UI font at a specific size."""
        font = self.ui_fonts.get(size)
        if font:
            return font
        print(f"[ResourceManager] Warning: UI font size {size} not pre-loaded. Using default Pygame font.")
        return pygame.font.Font(None, size)

    def get_exp_gem_sprite(self, value: int) -> pygame.Surface:
        """Retrieves the sprite for an EXP gem based on its value."""
        return self.exp_gem_sprites.get(value)

    def get_player_effect_surface(self, name: str) -> pygame.Surface:
        """Retrieves a pre-initialized player effect surface (e.g., red tint)."""
        return self.player_effect_surfaces.get(name)

    def get_stage_background(self) -> tuple[pygame.Surface, int, int]:
        """
        Retrieves the currently loaded stage background image and its dimensions.
        This assumes load_stage_background_for_run in game_loader has been called.
        """
        return self.stage_backgrounds.get("current_stage_bg", (None, 0, 0))

    def get_current_world_dimensions(self) -> tuple[float, float]:
        """
        Returns the width and height of the currently active game world.
        These are set by game_loader.configure_run_data based on the selected stage.
        """
        return self.current_world_width, self.current_world_height

    def get_blurred_mid_game_background(self) -> pygame.Surface:
        """
        Retrieves the dynamically generated blurred screenshot of the game world.
        Returns:
            pygame.Surface: The blurred game background surface, or None if not set.
        """
        return self.blurred_mid_game_background

    def get_obstacle_images(self) -> dict[str, pygame.Surface]:
        """Retrieves the dictionary of loaded obstacle images for the current stage."""
        return self.obstacle_images

    def set_base_path(self, path: str):
        """Sets the base path for resource loading, typically from game_loader."""
        self.base_path = path

# Create a single global instance of the ResourceManager
# This is the instance that game_loader will populate and other modules will access.
manager = ResourceManager()