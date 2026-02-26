import re

HDFS_FORMAT = re.compile(
    r"(?P<date>\d{6})\s+"
    r"(?P<time>\d{6})\s+"
    r"(?P<pid>\d+)\s+"
    r"(?P<level>\w+)\s+"
    r"(?P<component>[\w.$]+):\s+"
    r"(?P<message>.+)"
)

def parse_hdfs_line(line: str) -> dict | None:
    match = HDFS_FORMAT.match(line.strip())
    if match:
        return match.groupdict()
    return None