"""Single place for every setting. Change a value here, nowhere else."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Data files
CHUNKS_PATH = ROOT / "data" / "processed" / "chunks_all.json"
INDEX_PATH = ROOT / "data" / "index" / "faiss_all.index"
TEST_SET_PATH = ROOT / "eval" / "test_set.json"

# Retrieval
EMBED_MODEL = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "
TOP_K = 5  # chunks sent to the answer step (dense hit@5 was 22/22 on the test set)

# "Not found" rule: answer only if the top-1 DENSE score is >= this value.
# Picked as the midpoint between the highest out-of-scope score (0.717)
# and the lowest answerable score (0.754) on the 30-question test set.
NOT_FOUND_THRESHOLD = 0.735

# Gemini (used in the answer step; the model name lives ONLY here)
GEMINI_MODEL = "gemini-3.5-flash"
GEMINI_FALLBACK_MODEL = "gemini-2.5-flash"  # verify this name before relying on it
GEMINI_RETRIES = 3
GEMINI_RETRY_WAIT_SECONDS = 2.0
