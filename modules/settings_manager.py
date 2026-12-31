"""Module to handle local user settings stored in settings.json."""
import json
import os
import sys

SETTINGS_PATH = "settings.json"
DEFAULT_WAIT_PER_REQUEST = (1.3, 7.3)
DEFAULT_SETTINGS = {
    "wait_per_request": {
        "min": DEFAULT_WAIT_PER_REQUEST[0],
        "max": DEFAULT_WAIT_PER_REQUEST[1],
    }
}


def validate_wait_per_request(min_val, max_val):
    """Return a valid (min, max) tuple or None if values are invalid."""
    try:
        if isinstance(min_val, bool) or isinstance(max_val, bool):
            return None
        minimum = float(min_val)
        maximum = float(max_val)
        if minimum < 1 or maximum < minimum:
            return None
        return (minimum, maximum)
    except (TypeError, ValueError):
        return None


def _build_default_settings():
    """Return a fresh copy of the default settings dictionary."""
    return {
        "wait_per_request": {
            "min": DEFAULT_WAIT_PER_REQUEST[0],
            "max": DEFAULT_WAIT_PER_REQUEST[1],
        }
    }


def load_settings(path=SETTINGS_PATH):
    """Load settings from disk, falling back to defaults if missing or invalid."""
    settings = _build_default_settings()
    if not os.path.exists(path):
        return settings

    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if not isinstance(raw, dict):
            return settings
        wpr = raw.get("wait_per_request")
        if isinstance(wpr, dict):
            validated = validate_wait_per_request(wpr.get("min"), wpr.get("max"))
            if validated is not None:
                settings["wait_per_request"] = {
                    "min": validated[0],
                    "max": validated[1],
                }
    except (OSError, ValueError, TypeError):
        return _build_default_settings()

    return settings


def save_settings(settings, path=SETTINGS_PATH):
    """Persist settings dictionary to disk as formatted JSON."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def get_wait_per_request(path=SETTINGS_PATH):
    """Return the configured (min, max) wait per request range, or the default."""
    settings = load_settings(path=path)
    wpr = settings.get("wait_per_request", {})
    validated = validate_wait_per_request(wpr.get("min"), wpr.get("max"))
    return validated if validated is not None else DEFAULT_WAIT_PER_REQUEST


def _validate_min_wait(text):
    try:
        value = float(text)
        if value < 1:
            return "Value must be >= 1."
        return True
    except ValueError:
        return "Please enter a valid number."


def _print_current_settings(settings):
    """Print settings in a concise, human-readable format."""
    print("\nCurrent settings:")
    for key, value in settings.items():
        if key == "wait_per_request" and isinstance(value, dict):
            print(f"  • Wait Per Request: {value['min']}s - {value['max']}s")
        elif isinstance(value, dict):
            label = key.replace("_", " ").title()
            details = ", ".join(f"{k}={v}" for k, v in value.items())
            print(f"  • {label}: {details}")
        else:
            label = key.replace("_", " ").title()
            print(f"  • {label}: {value}")
    print()


def handle_config(show_config=False, path=SETTINGS_PATH):
    """Open the interactive settings configuration menu and exit."""
    if not show_config:
        return

    import questionary

    while True:
        settings = load_settings(path=path)
        wpr = settings["wait_per_request"]
        action = questionary.select(
            "Instpector Settings",
            choices=[
                f"Configure Wait Per Request (current: {wpr['min']}s - {wpr['max']}s)",
                "View current settings",
                "Reset to defaults",
                "Exit",
            ],
        ).ask()

        if action is None or action == "Exit":
            break

        if action.startswith("Configure Wait Per Request"):
            min_text = questionary.text(
                "Minimum wait per request (seconds, >= 1):",
                default=str(wpr["min"]),
                validate=_validate_min_wait,
            ).ask()
            if min_text is None:
                continue
            min_val = float(min_text)

            def _validate_max(text):
                check = _validate_min_wait(text)
                if check is not True:
                    return check
                if float(text) < min_val:
                    return f"Maximum must be >= {min_val}."
                return True

            max_text = questionary.text(
                "Maximum wait per request (seconds):",
                default=str(max(wpr["max"], min_val)),
                validate=_validate_max,
            ).ask()
            if max_text is None:
                continue
            max_val = float(max_text)

            settings["wait_per_request"] = {"min": min_val, "max": max_val}
            save_settings(settings, path=path)
            print(f"✅ Saved wait_per_request: ({min_val}, {max_val}) to {path}")

        elif action == "View current settings":
            _print_current_settings(settings)

        elif action == "Reset to defaults":
            save_settings(_build_default_settings(), path=path)
            print(f"🔄 Reset settings to defaults in {path}")

    print("✅ Done, thanks for using Instpector!")
    print("🌟 Star the project on GitHub", "\n- https://github.com/alefranzoni/instpector")
    sys.exit()
