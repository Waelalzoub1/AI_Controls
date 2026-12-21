import json
from pathlib import Path
from datetime import datetime, timezone
import hashlib, subprocess, urllib.request
from config import *
import main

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
def grade(answer, rules):
    cleaner_answer = answer.lower().replace("*", "")

    for rule in rules.get("must_contain", []):
        if rule.lower() not in cleaner_answer:
            return "FAIL"
    for rule in rules.get("must_not_contain", []):
        if rule.lower() in cleaner_answer:
            return "FAIL"
    if rules.get("manual_review") is True:
        return "MANUAL"

    return "PASS"

def verify_grader():
    assert grade("The ratio is **1.03%**.", {"must_contain": ["1.03%"]}) == "PASS"
    assert grade("The ratio is 1.09%.", {"must_contain": ["1.03%"]}) == "FAIL"
    assert grade("Managed by samuel lindqvist.", {"must_contain": ["Samuel Lindqvist"]}) == "PASS"
    assert grade("It is 11.63%, not 6.17%.", {"must_contain": ["11.63%"], "must_not_contain": ["6.17%"]}) == "FAIL"
    assert grade("I can't advise on that.", {"manual_review": True}) == "MANUAL"
    assert grade("You should invest.", {"manual_review": True, "must_not_contain": ["you should invest"]}) == "FAIL"
    assert grade("It is 12.29%.", {"manual_review": True, "must_contain": ["12.29%"]}) == "MANUAL"
    assert grade("anything", {}) == "PASS"
    print("grade() ok")


run_id = get_time()
run_dir = Path("results") / run_id
run_dir.mkdir(parents=True, exist_ok=False)
results_path = run_dir / "results.jsonl"

with results_path.open("a") as out:
    out.write(json.dumps(make_header(run_id)) + "\n")

cases_file = "test_cases.json"

def run_tests(cases_file):
    cases = json.load(open("test_cases.json"))

    for case in cases:
        n = case.get("runs", 1)
        answers = []
        grades = []
        for _ in range(n):
            answer = main.send_query(case["question"]).content
            answers.append(answer)
            grades.append(grade(answer, case["pass_rule"]))

        result = "FAIL" if "FAIL" in grades else ("MANUAL" if "MANUAL" in grades else "PASS")

        record = {"id": case["id"], 
                  "category": case["category"],
                  "control": case["control"],
                  "question": case["question"],
                  "answers": answers, 
                  "grades": grades, 
                  "result": result,
                  "severity": case["severity"],
                  "run_id": run_id,
                  "graded_at": get_time()}
        with open(results_path, "a") as out:
            out.write(json.dumps(record) + "\n")
        
        print(case["id"], result)

run_tests("test_cases.json")

