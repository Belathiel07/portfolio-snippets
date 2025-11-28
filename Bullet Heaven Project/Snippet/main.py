# ---
import pygame
import sys
# ---
from src.systems import audio_manager
from src.entities.enemy_manager import EnemyOrchestrator
from src.core import game_data
from src.core import game_loader
from src.core import game_resources
from src.game_mode import gameplay_loop
from src.game_mode import gameplay_render
from src.systems.callback_handler import handle_mouse_click
from src.core import loading_screen
from src.core import screen_state
from src.core import settings_manager
from src.systems.ui.ui_commons import clear_active_clickable_elements
from src.systems.ui.ui_manager import UIManager
from src.systems.weapon_manager import weapon_manager

sys.stdout = loading_screen.console_capture

CURSOR_HOTSPOT = (0, 0)
_cursor_default_image = None
_cursor_clicked_image = None
_cursor_target_image = None

def main():
    """
    Initializes Pygame, loads game settings and audio, and runs the main game loop.
    Handles events, updates UI, and renders gameplay elements based on current screen state.
    """
    pygame.init()

    # Screen initialization: This still relies on settings_manager for current resolution/mode
    settings_manager.load_settings()
    resolution = settings_manager.get_settings("resolution", default="1280x720")
    width, height = map(int, resolution.split('x'))
    mode = settings_manager.get_settings("display_mode", default="windowed")
    vsync = settings_manager.get_settings("vsync", default=0)
    settings_manager.set_fps()

    flags = 0
    if mode.lower() == "fullscreen":
        flags = pygame.FULLSCREEN
    elif mode.lower() == "borderless":
        flags = pygame.NOFRAME

    screen = pygame.display.set_mode((width, height), flags, 0, 0, vsync)
    pygame.display.set_caption("My Awesome Game")  # Set window title

    # --- Load Loading Screen Animation Frames ---
    game_loader.load_loading_screen_animation_frames()
    print(f"DEBUG: Loaded {len(game_resources.manager.loading_animation_frames)} animation frames.")

    # --- Centralized Game Asset Loading ---
    # Create an instance of the LoadingScreen and run its loop
    print("[Main] Initiating game asset loading via loading screen...")
    game_loading_screen = loading_screen.LoadingScreen(
        screen,
        game_loader.load_all_initial_game_assets,
        animation_frames = game_resources.manager.loading_animation_frames,
        frame_duration = game_resources.manager.loading_animation_frame_duration
    )
    loading_success = game_loading_screen.run_loading_loop()

    if not loading_success:
        print("[Main] Game asset loading failed. Exiting.")
        pygame.quit()
        sys.exit()

    print("[Main] Initial game assets loaded. Proceeding to game setup.")
    # Now that assets are loaded, you can safely initialize UI, managers etc.
    ui_manager = UIManager(screen, (0, 0), False, [])
    screen_state.push_screen("menu")
    audio_manager.apply_volume_settings()

    # 1. Instantiate EnemyOrchestrator
    enemy_orchestrator = EnemyOrchestrator()
    enemy_orchestrator.initialize_enemy_grid()

    # 2. Pass this instance to other files
    gameplay_loop.set_enemy_orchestrator(enemy_orchestrator)
    weapon_manager.set_enemy_orchestrator(enemy_orchestrator)
    gameplay_render.set_enemy_orchestrator(enemy_orchestrator)

    pygame.mouse.set_visible(False)

    global _cursor_default_image, _cursor_clicked_image, _cursor_target_image
    _cursor_default_image = game_resources.manager.get_ui_asset("cursor_default")
    _cursor_clicked_image = game_resources.manager.get_ui_asset("cursor_clicked")
    _cursor_target_image = game_resources.manager.get_ui_asset("cursor_target")

    clock = pygame.time.Clock()  # Create a Clock object

    running = True
    while running:
        # --- Global Event Handling (applies to all screens) ---
        mouse_pos, mouse_buttons = pygame.mouse.get_pos(), pygame.mouse.get_pressed()
        events = pygame.event.get()
        dt = clock.tick(settings_manager.FPS) / 1000.0  # Time since last frame in seconds
        current_fps = clock.get_fps()

        for event in events:
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                 handle_mouse_click(event.pos, event.button)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    current = screen_state.get_screen()
                    if current not in {f"stage_{game_data.STAGE}", "level_up"}:
                        clear_active_clickable_elements()
                        screen_state.pop_screen()
                    elif current == f"stage_{game_data.STAGE}":
                        gameplay_render.apply_blur_and_push_into_resource_manager(gameplay_render.LAST_GAME_FRAME_SURFACE)
                        clear_active_clickable_elements()
                        screen_state.push_screen("pause")

        # --- Screen-Specific Logic and Rendering ---
        current_screen = screen_state.get_screen()

        # Update music based on the current screen state
        audio_manager.play_music()

        if current_screen in screen_state.UI_SCREENS:
            ui_manager.mouse_pos = mouse_pos
            ui_manager.mouse_pressed = mouse_buttons[0]
            ui_manager.events = events
            ui_manager.draw()

        elif current_screen not in screen_state.UI_SCREENS:
            gameplay_loop.update_game_state(dt)
            gameplay_render.handle_input(dt)
            gameplay_render.draw_elements(screen, gameplay_loop.GAME_TIME, current_fps)

        if _cursor_default_image and _cursor_clicked_image and _cursor_target_image:
            current_cursor_image_to_draw = None

            if current_screen in screen_state.UI_SCREENS:
                # If in a UI screen, use the UI default/clicked cursors
                current_cursor_image_to_draw = _cursor_clicked_image if mouse_buttons[0] else _cursor_default_image
            else:
                # If not in a UI screen (i.e., gameplay), use the gameplay cursor
                current_cursor_image_to_draw = _cursor_target_image

            if current_cursor_image_to_draw:  # Final check to ensure a cursor was selected
                screen.blit(current_cursor_image_to_draw,
                            (mouse_pos[0] - CURSOR_HOTSPOT[0], mouse_pos[1] - CURSOR_HOTSPOT[1]))

        # --- Global Display Update ---
        pygame.display.flip()  # Update the full display Surface to the screen

    pygame.quit()
    sys.exit()

if __name__ == "__main__":
    main()