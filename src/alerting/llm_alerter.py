import requests
import json
from pathlib import Path


LLM_URL = "http://localhost:1234/v1/chat/completions"
MODEL_NAME = "qwen2.5-3b-instruct"  

PROMPT_PATH = Path(__file__).parent.parent.parent / "prompts" / "alert_generation.txt"

def load_prompt() -> str:
    return PROMPT_PATH.read_text()
    
def generate_alert(anomalies_json: str) -> str:
    system_prompt = load_prompt()

    payload = {
        "model": MODEL_NAME,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Here are the anomalous blocks to analyze:\n\n{anomalies_json}"}
        ],
        "temperature": 0.3,
        "stream": False,
    }

    response = requests.post(LLM_URL, json=payload)
    response.raise_for_status()

    return response.json()["choices"][0]["message"]["content"]