import click
import sys
import warnings
import hashlib
from pathlib import Path

warnings.filterwarnings("ignore")
sys.path.append(str(Path(__file__).parent))

from src.parsing.drain_parser import parse_log_file
from src.embedding.embedder import load_model, load_embeddings
from src.detection.isolation_forest import (
    aggregate_embeddings_by_block,
    predict,
    load_model as load_if_model,
)
from src.alerting.formatter import format_anomalies_for_llm
from src.alerting.llm_alerter import generate_alert
import pandas as pd
import numpy as np
import torch


def get_cache_path(log_file: str, suffix: str) -> Path:
    """Generate a cache path based on the log file name."""
    stem = Path(log_file).stem
    return Path(f"data/embeddings/{stem}_block_cache{suffix}")


@click.command()
@click.argument("log_file", type=click.Path(exists=True))
@click.option("--model-path", default="models/isolation_forest/HDFS_IF.pkl",
              help="Path to trained Isolation Forest model")
@click.option("--top-n", default=10, help="Number of top anomalies to explain")
@click.option("--output", default=None, help="Save report to file instead of stdout")
@click.option("--no-llm", is_flag=True, help="Skip LLM alerting, only show anomaly scores")
@click.option("--no-cache", is_flag=True, help="Force recompute even if cache exists")
def analyze(log_file, model_path, top_n, output, no_llm, no_cache):
    """
    Analyze a log file for anomalies and generate LLM-powered alerts.

    LOG_FILE: Path to the raw log file to analyze.
    """
    cache_df   = get_cache_path(log_file, "_df.parquet")
    cache_emb  = get_cache_path(log_file, "_emb.pt")
    use_cache  = cache_df.exists() and cache_emb.exists() and not no_cache

    if use_cache:
        click.echo("[1/5] Loading cached parsed data...")
        df = pd.read_parquet(cache_df)
        click.echo(f"      Loaded {len(df)} lines, {df['block_id'].nunique()} unique blocks")

        click.echo("[2/5] Loading embedding model...")
        sentence_model = load_model()

        click.echo("[3/5] Loading cached block embeddings...")
        block_df = pd.read_parquet(cache_emb.with_suffix(".parquet"))
        embeddings = torch.load(cache_emb)
        block_df["embedding"] = list(embeddings.numpy())
    else:
        click.echo(f"[1/5] Parsing {log_file}...")
        df = parse_log_file(log_file)
        click.echo(f"      Parsed {len(df)} lines, {df['block_id'].nunique()} unique blocks")
        df.to_parquet(cache_df)

        click.echo("[2/5] Loading embedding model...")
        sentence_model = load_model()

        click.echo("[3/5] Aggregating block sequences and embedding...")
        block_df = aggregate_embeddings_by_block(df, None, sentence_model)

        # Save cache
        embeddings_tensor = torch.tensor(
            np.stack(block_df["embedding"].values)
        )
        torch.save(embeddings_tensor, cache_emb)
        block_df.drop(columns=["embedding"]).to_parquet(
            cache_emb.with_suffix(".parquet")
        )

    click.echo("[4/5] Running anomaly detection...")
    if_model = load_if_model(model_path)
    block_df  = predict(if_model, block_df)

    n_anomalies = (block_df["predicted_label"] == "Anomaly").sum()
    click.echo(f"      Detected {n_anomalies} anomalous blocks")

    if no_llm:
        report = block_df[block_df["predicted_label"] == "Anomaly"] \
            .sort_values("anomaly_score") \
            .head(top_n)[["block_id", "sequence", "anomaly_score"]] \
            .to_string()
    else:
        click.echo("[5/5] Generating LLM alerts...")
        anomalies_json = format_anomalies_for_llm(block_df, df, top_n=top_n)
        report = generate_alert(anomalies_json)

    if output:
        Path(output).write_text(report)
        click.echo(f"\nReport saved to {output}")
    else:
        click.echo("\n" + "="*60)
        click.echo(report)


if __name__ == "__main__":
    analyze()