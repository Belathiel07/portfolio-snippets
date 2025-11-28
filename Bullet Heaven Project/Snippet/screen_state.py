# --- DEBUG Flag ---
DEBUG = False # Set to True to enable debug print statements

SCREEN_STACK = [] # This list will hold our navigation history

UI_SCREENS = {
    "menu",
    "stage_select",
    "character_select",
    "archive",
    "settings",
    "display",
    "user_experience",
    "audio",
    "control",
    "pause",
    "settings_pause",
    "level_up",
    "game_over",
    "victory",
    "score"
}

def init_screen_state(initial_screen="menu"):
    """
    Initializes the screen stack with the starting screen.
    Should be called once at game startup (e.g., in main()).
    """
    SCREEN_STACK.clear() # Ensure clean slate
    SCREEN_STACK.append(initial_screen)
    if DEBUG:
        print(f"[ScreenState] INIT: {initial_screen} | Stack: {SCREEN_STACK}")

def push_screen(name):
    """
    Pushes a new screen onto the stack. Use for forward navigation
    (e.g., Menu -> Settings, Pause -> Audio).
    Avoids pushing the same screen multiple times consecutively.
    """
    if not SCREEN_STACK or SCREEN_STACK[-1] != name:
        SCREEN_STACK.append(name)
        if DEBUG:
            print(f"[ScreenState] PUSH: {name} | Stack: {SCREEN_STACK}")

def pop_screen():
    """
    Removes the current screen from the stack and returns to the previous one.
    Use for 'Back' button functionality. Returns True if successful, False if at base.
    """
    if len(SCREEN_STACK) > 1:
        popped_screen = SCREEN_STACK.pop()
        if DEBUG:
            print(f"[ScreenState] POP: {popped_screen} | Stack: {SCREEN_STACK}")
        return popped_screen
    if DEBUG:
        print(f"[ScreenState] POP: Already at base | Stack: {SCREEN_STACK}")
    return False

def set_screen_direct(name):
    """
    Sets the screen directly, clearing the entire navigation history.
    Use for non-navigational transitions like starting a new game (New Game -> Stage 1)
    or going to a Game Over screen, or explicitly returning to the main menu from deep within
    the game without going through every step.
    """
    SCREEN_STACK.clear()
    SCREEN_STACK.append(name)
    if DEBUG:
        print(f"[ScreenState] SET_DIRECT: {name} | Stack: {SCREEN_STACK}")

def get_screen():
    """
    Retrieves the name of the current active screen (always the top of the stack).
    Returns "menu" if the stack somehow becomes empty (shouldn't happen with proper init).
    """
    current_screen = SCREEN_STACK[-1] if SCREEN_STACK else "menu"
    if DEBUG:
        print(f"[ScreenState] GET: {current_screen} | Stack: {SCREEN_STACK}")
    return current_screen