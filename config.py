import os
import sys
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT_DIR = Path(__file__).parent
RAW_DIR = ROOT_DIR / "raw"
WIKI_DIR = ROOT_DIR / "wiki"
EMBEDDINGS_DIR = ROOT_DIR / "embeddings"
GRAPH_PATH = ROOT_DIR / "graph.json"

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
# Override deprecated models
deprecated_models = ["llama3-8b-8192", "llama3-70b-8192"]
if GROQ_MODEL in deprecated_models:
    GROQ_MODEL = "llama-3.3-70b-versatile"
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "all-MiniLM-L6-v2")
LINK_THRESHOLD = float(os.getenv("LINK_THRESHOLD", "0.75"))
RAG_TOP_K = int(os.getenv("RAG_TOP_K", "5"))

# Python executable path for running scripts
PYTHON_EXE = sys.executable or "python"
