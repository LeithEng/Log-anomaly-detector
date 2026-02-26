# Log Anomaly Detector

> An end-to-end AIOps pipeline that detects anomalies in system logs using unsupervised ML and explains them in plain English using a locally running LLM.

## Overview

Log Anomaly Detector is a two-stage pipeline for detecting and explaining anomalous behavior in distributed system logs. In the first stage, raw log files are parsed, templated, and embedded into vector representations, which are then scored by an Isolation Forest trained on normal block-level event sequences. In the second stage, the flagged anomalies are passed to a locally running LLM that generates concise, actionable alerts for on-call engineers — without any data leaving the machine.

The system is validated on the [HDFS dataset](https://github.com/logpai/loghub) from the LogHub benchmark collection, achieving **61% precision and 37% recall** at the optimal contamination threshold using a fully unsupervised approach with no labeled training data.

---

## Architecture

![Pipeline Architecture](architecture.png)

---

## Results

### Full HDFS Dataset (575,061 blocks)

| Contamination | Precision | Recall | F1   | False Alarms |
|---------------|-----------|--------|------|--------------|
| 0.01          | 1.00      | 0.29   | 0.44 | 0            |
| **0.02**      | **0.61**  | **0.37**| **0.46** | **4,028** |
| 0.035         | 0.33      | 0.39   | 0.36 | 13,360       |
| 0.05          | 0.27      | 0.46   | 0.34 | 21,006       |
| 0.07          | 0.22      | 0.51   | 0.30 | 31,587       |

`contamination=0.02` was selected as the optimal operating point, offering the best F1 score and the highest precision while keeping false alarms manageable.

### 2k Sample vs Full Dataset

| Dataset | Precision | Recall | F1   |
|---------|-----------|--------|------|
| HDFS 2k | 0.26     | 0.10   | 0.15 |
| HDFS Full | 0.61   | 0.37   | 0.46 |

The improvement confirms that the sequence-based embedding approach scales correctly — richer block sequences in the full dataset give the Isolation Forest meaningfully more signal to work with.

---

## Installation

```bash
git clone https://github.com/yourusername/log-anomaly-detector
cd log-anomaly-detector
pip install -r requirements.txt
```

You will also need a locally running LLM server. The project is configured to use [LM Studio](https://lmstudio.ai) with `Qwen2.5-3B-Instruct` running on `http://localhost:1234`. Download the model from LM Studio's model browser (search `Qwen2.5-3B-Instruct-GGUF`) and start the local server before running the CLI. You could also use another local model if you want, all you'd need to do is change the "MODEL_NAME" variable in llm_alerter.py to the model of your choice.

---

## Usage

### Analyze a log file
```bash
# Full pipeline with LLM alerts (first run — parses and embeds, results cached)
python cli.py data/raw/HDFS.log --model-path models/isolation_forest/HDFS_IF.pkl --top-n 10

# Subsequent runs on the same file are fast — cache is loaded automatically
python cli.py data/raw/HDFS.log --model-path models/isolation_forest/HDFS_IF.pkl --top-n 10

# Force recompute and ignore cache
python cli.py data/raw/HDFS.log --model-path models/isolation_forest/HDFS_IF.pkl --no-cache

# Fast mode — anomaly scores only, no LLM
python cli.py data/raw/HDFS.log --model-path models/isolation_forest/HDFS_IF.pkl --no-llm

# Save report to file
python cli.py data/raw/HDFS.log --model-path models/isolation_forest/HDFS_IF.pkl --output report.txt
```

> **Note:** The first run on a new log file is slow (~5 minutes for 11M lines) due to parsing and embedding. Subsequent runs load from cache and complete in seconds. Cache files are stored in `data/embeddings/` and are excluded from version control.

### Example output

```
[1/5] Parsing data/raw/HDFS.log...
      Parsed 11175629 lines, 575061 unique blocks
[2/5] Loading embedding model...
[3/5] Aggregating block sequences and embedding...
Batches: 100%|█████████████████████████████████████████████████████████████████████| 8986/8986 [04:35<00:00, 32.61it/s]
[4/5] Running anomaly detection...
      Detected 10297 anomalous blocks
[5/5] Generating LLM alerts...

============================================================
### Alert for Block `blk_-7150140213169610993`

**Summary:** Allocation of block followed by immediate receiving, indicating a potential issue with the allocation process.

**Root Cause:** The sequence suggests that the block was allocated (`BLOCK* NameSystem.allocateBlock`) but immediately received (`Receiving block blk_-7150140213169610993 src: /10.251.126.83:51476 dest: /10.251.126.83:50010`), which is unusual and may indicate a problem with the allocation or replication process.

**Follow-Up Actions:**
- Investigate the allocation logs for any errors.
- Check if there are any inconsistencies in block allocation times.
- Review the replication status to ensure blocks are being properly replicated.

### Alert for Block `blk_9146244940595989753`

**Summary:** Allocation of block followed by immediate receiving, indicating a potential issue with the allocation process.

**Root Cause:** The sequence suggests that the block was allocated (`BLOCK* NameSystem.allocateBlock`) but immediately received (`Receiving block blk_9146244940595989753 src: /10.251.31.160:55493 dest: /10.251.31.160:50010`), which is unusual and may indicate a problem with the allocation or replication process.

**Follow-Up Actions:**
- Investigate the allocation logs for any errors.
- Check if there are any inconsistencies in block allocation times.
- Review the replication status to ensure blocks are being properly replicated.

### Alert for Block `blk_-1262765270959122916`

**Summary:** Allocation of block followed by immediate receiving, indicating a potential issue with the allocation process.

**Root Cause:** The sequence suggests that the block was allocated (`BLOCK* NameSystem.allocateBlock`) but immediately received (`Receiving block blk_-1262765270959122916 src: /10.251.111.37:49421 dest: /10.251.111.37:50010`), followed by another allocation (`BLOCK* NameSystem.allocateBlock`) and immediate receiving, indicating a problem with the block's lifecycle.

**Follow-Up Actions:**
- Investigate the allocation logs for any errors.
- Check if there are any inconsistencies in block allocation times.
- Review the replication status to ensure blocks are being properly replicated.

### Alert for Block `blk_2695271377505791120`

**Summary:** Allocation of block followed by immediate receiving, indicating a potential issue with the allocation process.

**Root Cause:** The sequence suggests that the block was allocated (`BLOCK* NameSystem.allocateBlock`) but immediately received (`Receiving block blk_2695271377505791120 src: /10.251.214.130:52828 dest: /10.251.214.130:50010`), followed by another allocation (`BLOCK* NameSystem.allocateBlock`) and immediate receiving, indicating a problem with the block's lifecycle.

**Follow-Up Actions:**
- Investigate the allocation logs for any errors.
- Check if there are any inconsistencies in block allocation times.
- Review the replication status to ensure blocks are being properly replicated.

### Alert for Block `blk_-3863512975869299806`

**Summary:** Allocation of block followed by immediate receiving, indicating a potential issue with the allocation process.

**Root Cause:** The sequence suggests that the block was allocated (`BLOCK* NameSystem.allocateBlock`) but immediately received (`Receiving block blk_-3863512975869299806 src: /10.251.74.79:52648 dest: /10.251.74.79:50010`), followed by another allocation (`BLOCK* NameSystem.allocateBlock`) and immediate receiving, indicating a problem with the block's lifecycle.

**Follow-Up Actions:**
- Investigate the allocation logs for any errors.
- Check if there are any inconsistencies in block allocation times.
- Review the replication status to ensure blocks are being properly replicated.

```

---

## Dataset

This project uses the **HDFS** dataset from the [LogHub](https://github.com/logpai/loghub) benchmark collection, available for download on [Zenodo](https://zenodo.org/records/8196385) (HDFS_v1.zip).

The dataset contains 11,175,629 log lines from a Hadoop Distributed File System deployment, with ground truth anomaly labels at the block level (575,061 blocks total, 2.93% anomalous).

---

## Project Structure

```
log-anomaly-detector/
│
├── data/
│   ├── raw/                        # Raw .log files
│   ├── parsed/                     # Drain3 output CSVs
│   └── embeddings/                 # Saved embeddings
│
├── models/
│   └── isolation_forest/           # Saved IF models (.pkl)
│
├── src/
│   ├── parsing/
│   │   ├── drain_parser.py         # Drain3 parsing logic
│   │   └── log_formats.py          # Regex patterns per log source
│   ├── embedding/
│   │   └── embedder.py             # Sentence-transformer embedding
│   ├── detection/
│   │   └── isolation_forest.py     # IF training, prediction, evaluation
│   └── alerting/
│       ├── formatter.py            # Anomaly JSON formatter
│       └── llm_alerter.py          # LM Studio API integration
│
├── notebooks/
│   ├── 01_data_exploration.ipynb
│   ├── 02_parsing_validation.ipynb
│   ├── 03_embedding_visualization.ipynb
│   └── 04_model_evaluation.ipynb
│
├── prompts/
│   └── alert_generation.txt        # LLM system prompt
│
├── cli.py                          # Click CLI entry point
├── config.yaml                     # Configurable parameters
├── requirements.txt
└── README.md
```

---

## Design Decisions

**Why Drain3 over simple regex parsing?**
Raw log messages contain dynamic values (block IDs, IP addresses, sizes) that change with every line but carry no semantic meaning for anomaly detection. Drain3 automatically extracts the static template from each message, normalizing `PacketResponder 1 for block blk_38865049064139660 terminating` and `PacketResponder 2 for block blk_-695229... terminating` into the same event type. This means the embedding model captures *what kind of event occurred*, not the noise of which specific block or IP was involved.

**Why block-level detection instead of line-level?**
Individual log lines in HDFS are not anomalous in isolation: an INFO line from a PacketResponder looks identical whether the block is healthy or not. Anomalies in HDFS manifest as unusual *sequences* of events on a block: a block that gets allocated and starts receiving data but never gets verified or replicated is anomalous, even though each individual line looks normal. Grouping lines by block ID and representing each block as its event sequence is what gives the model meaningful signal to work with.

**Why sequence embeddings over averaged embeddings?**
Averaging the embeddings of all lines in a block loses ordering and composition information. Two blocks with different event sequences but the same event types would produce identical average embeddings. Encoding the full sequence `"E2 E1 E3 E6 E10"` as a single string and embedding that preserves the structure of what happened to the block, which is exactly what the Isolation Forest needs to identify unusual patterns.

**Why Isolation Forest?**
The anomaly detection problem here is unsupervised. The model has no labeled examples of anomalies at training time. Isolation Forest is well-suited for this: it detects anomalies by measuring how easily a point can be isolated from the rest of the data, without assuming any particular distribution. It's also fast, interpretable via anomaly scores, and has a single meaningful hyperparameter (`contamination`) that can be tuned against ground truth labels when available.

**Why a two-stage ML + LLM architecture?**
A large language model alone cannot detect anomalies in a log file with millions of lines: context window limitations make it impossible, and it has no notion of what "normal" looks like for a specific system. Conversely, the Isolation Forest can detect unusual patterns efficiently but produces scores, not explanations. The two-stage design lets each component do what it does best: the ML model handles detection at scale, and the LLM handles explanation for the small subset of flagged anomalies. This mirrors how production AIOps tools work in practice.

---

## Limitations & Future Work

**Current limitations:**
- The Isolation Forest model is trained on a specific log source and must be retrained for new systems. This is by design and architecturally correct, but means there is no zero-shot generalization across log sources.
- Recall is modest (37-51% depending on threshold): the model misses a significant portion of anomalies. This is a known limitation of unsupervised approaches on this dataset; supervised methods achieve 70-90% recall.
- The 2k sample results are weak due to most blocks having only a single log line, making sequence-based detection ineffective at small scale.
- LLM alert quality is limited when multiple flagged blocks share the same event sequence, producing repetitive output.

**Future work:**
- Implement an autoencoder as an alternative detection model and compare against Isolation Forest.
- Add a Streamlit dashboard for interactive exploration of anomaly scores and alerts.
- Experiment with LSTM or Transformer-based sequence models for detection, which have shown stronger recall on this dataset in published work.
- Add incremental/streaming processing to handle live log ingestion rather than batch files.