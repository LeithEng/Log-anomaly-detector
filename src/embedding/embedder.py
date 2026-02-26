import numpy as np
import pandas as pd
from pathlib import Path
from sentence_transformers import SentenceTransformer


MODEL_NAME = "all-MiniLM-L6-v2"


def build_input_strings(df: pd.DataFrame) -> list[str]:
    """
    Combine level, component, and template into a single string per log entry.
    This is what gets embedded — not the raw message.
    """
    return [
        f"{row['level']} {row['component']}: {row['template']}"
        for _, row in df.iterrows()
    ]


def embed(strings: list[str], model: SentenceTransformer) -> np.ndarray:
    return model.encode(
        strings,
        show_progress_bar=True,
        batch_size=256,
        device="cuda",
        convert_to_numpy=True,
        convert_to_tensor=False,
    )

def load_model() -> SentenceTransformer:
    return SentenceTransformer(MODEL_NAME, device="cuda")


def save_embeddings(embeddings: np.ndarray, path: str | Path) -> None:
    np.save(path, embeddings)
    print(f"Saved embeddings to {path}")


def load_embeddings(path: str | Path) -> np.ndarray:
    return np.load(path)


def embed_and_save_chunked(strings: list[str], model: SentenceTransformer, 
                            output_path: str, chunk_size: int = 100000) -> None:
    output_path = Path(output_path)
    chunks_dir = output_path.parent / "chunks"
    chunks_dir.mkdir(exist_ok=True)
    
    total_chunks = len(strings) // chunk_size + 1
    
    for i in range(0, len(strings), chunk_size):
        chunk_idx = i // chunk_size
        chunk_file = chunks_dir / f"chunk_{chunk_idx:04d}.npy"
        
        # Skip already completed chunks
        if chunk_file.exists():
            print(f"Chunk {chunk_idx}/{total_chunks} already exists, skipping")
            continue
            
        chunk = strings[i:i + chunk_size]
        embeddings = model.encode(
            chunk,
            show_progress_bar=True,
            batch_size=256,
            device="cuda",
            convert_to_tensor=True,
        )
        np.save(chunk_file, embeddings.cpu().float().numpy().astype(np.float16))
        print(f"Saved chunk {chunk_idx}/{total_chunks}")
    
    # Merge all chunks using memory mapping
    print("Merging chunks...")
    all_chunks = sorted(chunks_dir.glob("chunk_*.npy"))

    # First pass: get total shape
    total_rows = 0
    for f in all_chunks:
        arr = np.load(f)
        total_rows += arr.shape[0]
        del arr

    # Second pass: write directly to memmap
    print(f"Total rows: {total_rows}, allocating output file...")
    merged = np.lib.format.open_memmap(
        output_path, 
        mode='w+', 
        dtype=np.float16, 
        shape=(total_rows, 384)
    )

    row = 0
    for i, f in enumerate(all_chunks):
        arr = np.load(f)
        merged[row:row + arr.shape[0]] = arr
        row += arr.shape[0]
        print(f"Merged chunk {i+1}/{len(all_chunks)}")
        del arr

    print(f"Saved merged embeddings to {output_path}, shape: {merged.shape}")