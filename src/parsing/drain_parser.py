import re
import pandas as pd
from pathlib import Path
from drain3 import TemplateMiner
from drain3.template_miner_config import TemplateMinerConfig
from .log_formats import parse_hdfs_line


def build_drain_config() -> TemplateMinerConfig:
    config = TemplateMinerConfig()
    config.drain_sim_th = 0.4
    config.drain_depth = 4
    config.drain_max_children = 100

    return config


# Pre-masking: apply these regex substitutions BEFORE feeding to Drain3
MASKING_PATTERNS = [
    (re.compile(r"blk_-?\d+"),                       "<BLOCK>"),
    (re.compile(r"\d{1,3}(\.\d{1,3}){3}(:\d+)?"),   "<IP>"),
    (re.compile(r"(?<!\w)\d+(?!\w)"),                "<NUM>"),
]


def mask_message(message: str) -> str:
    for pattern, replacement in MASKING_PATTERNS:
        message = pattern.sub(replacement, message)
    return message


def parse_log_file(log_path: str | Path) -> pd.DataFrame:
    log_path = Path(log_path)
    config = build_drain_config()
    miner = TemplateMiner(config=config)

    records = []
    block_pattern = re.compile(r"(blk_-?\d+)")

    with open(log_path, "r") as f:
        for line in f:
            fields = parse_hdfs_line(line)
            if fields is None:
                continue

            # Extract block ID from original message before masking
            block_match = block_pattern.search(fields["message"])
            block_id = block_match.group(1) if block_match else None

            # Mask message then feed to Drain3
            masked = mask_message(fields["message"])
            result = miner.add_log_message(masked)

            records.append({
                "date":      fields["date"],
                "time":      fields["time"],
                "pid":       fields["pid"],
                "level":     fields["level"],
                "component": fields["component"],
                "message":   fields["message"],
                "masked":    masked,
                "block_id":  block_id,
                "template":  result["template_mined"],
                "event_id":  f"E{result['cluster_id']}",
            })

    return pd.DataFrame(records)