from flask import current_app, g
from flask_babel import get_locale

from src.core.db import db
from src.core.models import Question


def get_test_metadata(test_name):
    """
    A helper function to query the database for unique domains and styles
    associated with a specific test.

    Args:
        test_name (str): The name of the test (e.g., 'attachment_style_test').

    Returns:
        tuple: A tuple containing two lists: (available_domains, available_styles).
    """
    # Query for unique domains
    available_domains = [
        d.domain for d in db.session.query(Question.domain)
        .filter_by(test=test_name)
        .distinct()
        .all()
    ]

    # Query for unique styles
    available_added_styles = [
        s.style for s in db.session.query(Question.style)
        .filter_by(test=test_name)
        .distinct()
        .all()
    ]

    return available_domains, available_added_styles

def normalize_language(lang_input):
    """
    Accepts either:
      - code: 'en', 'hu'
      - native display name: 'Magyar'
      - English display name: 'Hungarian'
    Returns canonical language **code** (e.g. 'hu') if known, else returns the input trimmed.
    """
    if not lang_input:
        return lang_input
    li = lang_input.strip()

    # canonical LANGUAGES map from config, e.g. {'en': 'English', 'hu': 'Magyar'}
    languages = current_app.config.get('LANGUAGES', {}) or {}

    # if it's already a code
    if li in languages:
        return li

    # build name -> code mapping (native names)
    name_to_code = {v.lower(): k for k, v in languages.items()}

    lower = li.lower()
    if lower in name_to_code:
        return name_to_code[lower]

    # add common English aliases (in case LANGUAGES uses native names)
    aliases = {
        'english': 'en',
        'angol': 'en',
        'hungarian': 'hu',
        'magyar': 'hu'
    }

    if lower in aliases:
        return aliases[lower]

    # fallback: return trimmed input (caller may still handle it)
    return li

def localize_key_user_end(key_code):
    if not key_code:
        # Check 1: Did the key disappear?
        print("--- LKU FAILED: key_code is empty or None")
        return ""

    key_code = key_code.strip().lower().replace(' ', '_')
    current_locale = str(get_locale())
    print(f"--- Locale: {current_locale}")
    mapping = current_app.config.get('LOCALIZED_MAPPING', {})

    # Check 2: What are we actually searching for?
    print(f"--- LKU SEARCHING FOR: {key_code}")

    for section_name in ['languages', 'domains', 'styles', 'tags']:
        section = mapping.get(section_name, {})

        # Check 3: Is the section lookup failing?
        if not section:
            print(f"--- LKU WARNING: Section '{section_name}' is empty")

        if key_code in section:
            # This line is never hit. Why?
            print(f"--- LKU SUCCESS: Key '{key_code}' found in '{section_name}'")
            localized_data = section[key_code]
            return localized_data.get(current_locale, localized_data.get('en', key_code))

    # Check 4: Why did we fall through?
    print(f"--- LKU FAILED TO FIND: {key_code} in any section")
    return key_code

def localize_key_db_end(input_value):
    """
    Converts a user-provided translated string (e.g., 'Család', 'Angol')
    back to its canonical database key (e.g., 'family', 'en').
    """
    if not input_value:
        return input_value

    li = input_value.strip().lower()
    mapping = current_app.config.get('LOCALIZED_MAPPING', {})

    # Check languages, domains, styles, and tags
    for section_name in ['languages', 'domains', 'styles', 'tags']:
        for canonical_key, localized_data in mapping.get(section_name, {}).items():

            # 1. Check if input is the canonical key itself
            if isinstance(canonical_key, str) and li == canonical_key.lower():
                return canonical_key

            # 2. Check localized name (if it's a dict of translations)
            if isinstance(localized_data, dict):
                for display_name in localized_data.values():
                    if isinstance(display_name, str) and li == display_name.lower():
                        return canonical_key

            # 3. Handle direct language name -> code mappings (e.g., 'angol':'en' in the 'languages' section)
            elif isinstance(localized_data, str):
                if li == canonical_key.lower():
                    # If the user typed 'angol' (canonical_key) return 'en' (localized_data)
                    return localized_data

    return input_value

def capitalize_and_normalize_text(text: str) -> str:
    """
    Accepts a string where it removes the underscores and capitalizes the first letters
    """
    normalized_text = text.replace('_', ' ')
    return normalized_text.title()

def snake_caseify_text(text: str) -> str:
    """
    Accepts a string where it removes the underscores and capitalizes the first letters
    """
    stripped_text = text.strip()
    snake_case = stripped_text.replace(' ', '_')
    return snake_case.lower()