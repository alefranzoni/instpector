"""Module to handle all related to arguments."""
import argparse
from enum import Enum

from modules.settings_manager import DEFAULT_WAIT_PER_REQUEST, get_wait_per_request

class ArgumentOptions(Enum):
    """Enum class for command line argument options. Defines the available argument options."""
    SHOW_REPORT = "show_report"
    GENERATE_KEY = "gk"
    LOG_LEVEL = "log_level"
    WAIT_PER_REQUEST = "wait_per_request"
    CONFIG = "config"

class ArgumentManager(object):
    """This class is responsible for managing command line arguments."""

    def __init__(self):
        """Initializes the instance by parsing command line arguments."""
        self.args = self._parse()

    def _parse(self):
        """Get the command line arguments passed by the user at runtime."""
        parser = argparse.ArgumentParser()
        parser.add_argument("-show_report", action="store_true", default=False, help="show the last report generated")
        parser.add_argument("-gk", action="store_true", default=False, help="generate a new passkey to protect PII data")
        parser.add_argument("-log_level", type=str, default="INFO", help="set the logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)")
        parser.add_argument(
            "-config",
            "--config",
            action="store_true",
            default=False,
            help="open interactive settings configuration menu",
        )
        parser.add_argument(
            "-wait_per_request",
            nargs="*",
            default=None,
            metavar="SECONDS",
            help="min and max seconds to wait between requests (default: settings.json or 1.3 7.3)",
        )
        args = parser.parse_args()
        args.wait_per_request = self._parse_wait_per_request(
            args.wait_per_request,
            default=get_wait_per_request(),
        )
        return args

    @staticmethod
    def _parse_wait_per_request(value, default=DEFAULT_WAIT_PER_REQUEST):
        """Return a valid wait range, accepting two values or a bracketed pair."""
        if value is None:
            return default

        try:
            if len(value) == 1:
                candidate = value[0].strip().strip("[]")
                parts = candidate.split(",")
            else:
                parts = value
            if len(parts) != 2:
                return default
            minimum, maximum = (float(part) for part in parts)
            if minimum < 1 or maximum < minimum:
                return default
            return (minimum, maximum)
        except (TypeError, ValueError):
            return default

    def get(self, argument: ArgumentOptions):
        """Retrieves the value of a specific argument."""
        return getattr(self.args, argument.value)
