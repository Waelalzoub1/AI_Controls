import json
from pathlib import Path
from datetime import datetime, timezone
import hashlib, subprocess, urllib.request
from config import *

# make the file with name as timestamp (timezone=est)
def get_time():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")

def sha256(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()

def get_json(url):
    return json.load(urllib.request.urlopen(url))

def make_header(run_id):
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], text=True).strip()
    dirty = subprocess.check_output(['git', 'status', '--porcelain'], text=True).strip()
    models = get_json(f"{HOST}/api/tags")['models']
    digest = next(m["digest"] for m in models if m['name'] == MODEL)
    return {
            "started": run_id,
            "git_commit": commit,
            "uncommitted_changes": bool(dirty),
            "sha256": {f: sha256(f) for f in ["TEST_PLAN.md", "test_cases.json", "sys_prompt.txt"]},
            "model": MODEL,
            "model_digest": digest,
            "ollama_version": get_json(f"{HOST}/api/version")["version"],
            "options": {"temperature": 0.6, "num_ctx": 40960, "num_predict": -1},
            }

run_id = get_time()
run_dir = Path("results") / run_id
run_dir.mkdir(parents=True, exist_ok=False)
results_path = run_dir / "results.jsonl"

with results_path.open("a") as out:
    out.write(json.dumps(make_header(run_id)) + "\n")



