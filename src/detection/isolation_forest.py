import numpy as np
import pandas as pd
import joblib
from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.metrics import classification_report, confusion_matrix
from sentence_transformers import SentenceTransformer


def aggregate_embeddings_by_block(
    df: pd.DataFrame,
    embeddings: np.ndarray,
    model: SentenceTransformer
) -> pd.DataFrame:
    """
    Instead of averaging line embeddings, encode the full event ID sequence
    per block as a single string and embed that.
    e.g. "E1 E3 E3 E6 E10 E10" -> one embedding vector
    """
    df = df.copy()

    block_records = []
    for block_id, group in df.groupby("block_id"):
        # Build event sequence string in chronological order
        sequence = " ".join(group.sort_values("time")["event_id"].astype(str).tolist())
        label = group["Label"].iloc[0] if "Label" in group.columns else None
        block_records.append({
            "block_id": block_id,
            "sequence": sequence,
            "label":    label,
            "n_lines":  len(group),
        })

    block_df = pd.DataFrame(block_records)

    # Embed all sequences at once
    sequences = block_df["sequence"].tolist()
    block_embeddings = model.encode(sequences, show_progress_bar=True, batch_size=64)
    block_df["embedding"] = list(block_embeddings)

    return block_df

def train(
    block_df: pd.DataFrame,
    contamination: float = 0.035,
    random_state: int = 42
) -> IsolationForest:
    X = np.stack(block_df["embedding"].values)
    model = IsolationForest(
        contamination=contamination,
        random_state=random_state,
        n_estimators=500,
    )
    model.fit(X)
    return model


def predict(model: IsolationForest, block_df: pd.DataFrame) -> pd.DataFrame:
    """
    Returns block_df with added columns:
    - anomaly_score: raw score (more negative = more anomalous)
    - predicted:     1 = normal, -1 = anomaly (sklearn convention)
    - predicted_label: "Normal" or "Anomaly"
    """
    X = np.stack(block_df["embedding"].values)
    block_df = block_df.copy()
    block_df["anomaly_score"]   = model.decision_function(X)
    block_df["predicted"]       = model.predict(X)
    block_df["predicted_label"] = block_df["predicted"].map({1: "Normal", -1: "Anomaly"})
    return block_df


def evaluate(block_df: pd.DataFrame) -> None:
    """
    Prints classification report and confusion matrix.
    Requires ground truth labels in block_df["label"].
    """
    y_true = (block_df["label"] == "Anomaly").astype(int)
    y_pred = (block_df["predicted_label"] == "Anomaly").astype(int)

    print("Classification Report:")
    print(classification_report(y_true, y_pred, target_names=["Normal", "Anomaly"]))

    print("Confusion Matrix (rows=actual, cols=predicted):")
    print(confusion_matrix(y_true, y_pred))


def save_model(model: IsolationForest, path: str | Path) -> None:
    joblib.dump(model, path)
    print(f"Model saved to {path}")


def load_model(path: str | Path) -> IsolationForest:
    return joblib.load(path)