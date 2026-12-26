import unittest

from addons.integration_testing.runner.log_parsing.log_line_parser import (
    get_log_type,
)
from addons.integration_testing.runner.log_parsing.log_type import (
    LogType,
)


class TestGetLogType(unittest.TestCase):
    def test_warning_header_returns_warning(self) -> None:
        result = get_log_type("WARNING: Something happened")

        self.assertEqual(result, LogType.WARNING)

    def test_error_header_returns_error(self) -> None:
        result = get_log_type("ERROR: Something failed")

        self.assertEqual(result, LogType.ERROR)

    def test_script_error_header_returns_error(self) -> None:
        result = get_log_type("SCRIPT ERROR: Invalid call")

        self.assertEqual(result, LogType.ERROR)

    def test_continuation_line_returns_debug(self) -> None:
        result = get_log_type("    at: some_function()")

        self.assertEqual(result, LogType.DEBUG)

    def test_header_marker_later_in_line_returns_debug(self) -> None:
        result = get_log_type("prefix ERROR: Something failed")

        self.assertEqual(result, LogType.DEBUG)


if __name__ == "__main__":
    unittest.main()
