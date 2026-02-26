import json
import pandas as pd

def format_anomalies_for_llm(
    block_df: pd.DataFrame,
    raw_df: pd.DataFrame,
    top_n: int = 20,
) -> str:
    """
    Take the top_n most anomalous blocks and format them as a JSON string
    for the LLM prompt.
    """
    # Take top N most anomalous by score
    top_anomalies = (
    block_df[block_df["predicted_label"] == "Anomaly"]
    .sort_values("anomaly_score", ascending=True)
    .drop_duplicates(subset=["sequence"]) # Duplicate avoids showing identical diagnoses
    .head(top_n)
    )

    alerts = []
    for _, row in top_anomalies.iterrows():
        # Get a few sample raw log lines for this block
        sample_logs = (
            raw_df[raw_df["block_id"] == row["block_id"]]["message"]
            .head(3)
            .tolist()
        )

        alerts.append({
            "block_id":     row["block_id"],
            "sequence":     row["sequence"],
            "anomaly_score": round(float(row["anomaly_score"]), 4),
            "n_lines":      int(row["n_lines"]),
            "sample_logs":  sample_logs,
        })

    return json.dumps({"anomalies": alerts}, indent=2)