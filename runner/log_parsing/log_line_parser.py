import re

from .log_type import LogType

LOG_TYPE_PATTERNS = {
    LogType.WARNING: ("^WARNING: ",),
    LogType.ERROR: ("^ERROR: ", "^SCRIPT ERROR: "),
}


def get_log_type(line: str) -> LogType:
    for log_type, patterns in LOG_TYPE_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, line):
                return log_type

    return LogType.DEBUG
