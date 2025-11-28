import os
import importlib.util

from src.core.localizations import LOCALIZED_MAPPING

def load_orchestrator(manager, base_dir):
    """
    Orchestrates the process of loading all necessary test blueprints.
    This is the main function that should be called from app_globals.
    """
    _test_loader(manager, base_dir)
    _localization_loader(manager)

def _test_loader(manager, base_dir):
    """
    INTERNAL HELPER FUNCTION: Dynamically finds Flask Blueprints in the tests directory
    and populates the given ResourceManager instance with them.
    """
    tests_dir = os.path.join(base_dir, 'app', 'tests')

    if not os.path.exists(tests_dir):
        print(f"Warning: Tests directory not found at {tests_dir}")
        return

    for item in os.listdir(tests_dir):
        test_path = os.path.join(tests_dir, item)

        if os.path.isdir(test_path) and os.path.exists(os.path.join(test_path, 'routes.py')):
            module_name = f'src.app.tests.{item}.routes'

            try:
                spec = importlib.util.find_spec(module_name)
                if spec:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)

                    blueprint_name = item.replace('-', '_')
                    if hasattr(module, blueprint_name):
                        blueprint_instance = getattr(module, blueprint_name)

                        friendly_name = item.replace('_', ' ').title()
                        manager.tests[friendly_name] = blueprint_instance
                    else:
                        print(f"Warning: Could not find blueprint variable '{blueprint_name}' in module '{module_name}'.")

            except ImportError as e:
                print(f"Error importing module {module_name}: {e}")

def _localization_loader(manager):
    """
    INTERNAL HELPER: Loads the localization map into the ResourceManager.
    """
    manager.localizations = LOCALIZED_MAPPING