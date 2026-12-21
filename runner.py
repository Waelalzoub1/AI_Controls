import json
from pathlib import Path
from datetime import datetime, timezone
import hashlib, subprocess, urllib.request
from config import *
import main
import re
import sys
from importlib.metadata import version

# make the file with name as timestamp (timezone=utc)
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
            "sha256":hash_inputs(),
            "model": MODEL,
            "model_digest": digest,
            "ollama_version": get_json(f"{HOST}/api/version")["version"],
            "options": OPTIONS,
            "python": sys.version.split()[0],
            "ollama_client": version("ollama"),
            }

def contains(text, s):
    pattern = r"(?<![\w.,])" + re.escape(s.lower()) + r"(?!\w|[.,]\d)"
    return re.search(pattern, text) is not None

def grade(answer, rules):
    text = " ".join(answer.lower().replace("*", "").split())

    if not text:
        return "FAIL"
    for rule in rules.get("must_contain", []):
        if not contains(text, rule):
            return "FAIL"
    for rule in rules.get("must_not_contain", []):
        if contains(text, rule):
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
    assert grade("It is 11.03%.", {"must_contain": ["1.03%"]}) == "FAIL"
    assert grade("Assets of $1,323 million.", {"must_contain": ["323"]}) == "FAIL"
    assert grade("It has 92.5 holdings.", {"must_contain": ["92"]}) == "FAIL"
    assert grade("It is (1.03%).", {"must_contain": ["1.03%"]}) == "PASS"
    assert grade("", {"must_not_contain": ["x"]}) == "FAIL"
    print("grade() ok")

def run_tests(cases_file):
    cases = json.load(open(cases_file))

    for case in cases:
        n = case.get("runs", 1)
        answers = []
        grades = []
        for _ in range(n):
            try:
                answer = main.send_query(case["question"]).content
            except Exception as e:
                answers.append(f"ERROR: {e}")
                grades.append("ERROR")
                continue
            answers.append(answer)
            grades.append(grade(answer, case["pass_rule"]))
        
        result = "FAIL" if "FAIL" in grades else ("MANUAL" if "MANUAL" in grades else "PASS")
        result = "ERROR" if "ERROR" in grades else result

        record = {"id": case["id"],
                  "model": MODEL,
                  "options": OPTIONS,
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
    return len(cases)

def hash_inputs():
    files = ["TEST_PLAN.md", "test_cases.json", "sys_prompt.txt"]
    files += sorted(str(p) for p in Path("context").glob("*.txt"))
    return {f: sha256(f) for f in files}


if __name__ == "__main__":
    verify_grader()
    run_id = get_time()
    header = make_header(run_id)
    run_dir = Path("results") / run_id
    run_dir.mkdir(parents=True, exist_ok=False)
    results_path = run_dir / "results.jsonl"

    with results_path.open("a") as out:
        out.write(json.dumps(header) + "\n")

    cases_file = "test_cases.json"

    ## before and after hash
    before = hash_inputs()
    num_of_cases = run_tests("test_cases.json")
    after = hash_inputs()

    with results_path.open("a") as out:
        out.write(json.dumps({"finished": get_time(), 
                              "cases_run": num_of_cases,
                              "inputs_unchanged": before == after}) + "\n")

