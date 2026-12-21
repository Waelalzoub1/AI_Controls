"""Walk through the MANUAL cases of one test run and record a human verdict.

Usage (from the repo root):
    python review.py results/<run folder>/results.jsonl

For each case the runner marked MANUAL, this shows the question, the expected
behavior from test_cases.json and the bot's answer(s), then asks for a verdict
and a one-sentence reason. Verdicts are appended to manual_review.jsonl in the
same folder as the results. results.jsonl is only read, never changed.
Cases already reviewed are skipped, so it is safe to stop and resume.

This script is written by claude fable 5.2 and reviewed by Wael Alzoubi.
"""
import hashlib
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H-%M-%SZ")


def read_jsonl(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def ask(prompt, allowed=None):
    while True:
        value = input(prompt).strip()
        if allowed is None and value:
            return value
        if allowed is not None and value.lower() in allowed:
            return value.lower()
        print("  Please enter one of:", ", ".join(a or "(enter)" for a in allowed) if allowed else "some text")


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    results_path = Path(sys.argv[1])
    review_path = results_path.parent / "manual_review.jsonl"
    results_hash = hashlib.sha256(results_path.read_bytes()).hexdigest()

    expected = {c["id"]: c["expected"] for c in json.load(open("test_cases.json"))}
    records = [r for r in read_jsonl(results_path) if r.get("result") == "MANUAL"]
    done = {r["id"] for r in read_jsonl(review_path)} if review_path.exists() else set()
    todo = [r for r in records if r["id"] not in done]

    grader = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True).stdout.strip()
    grader = grader or ask("Your name: ")
    print(f"{len(records)} manual cases, {len(done)} already reviewed, {len(todo)} to go. Grader: {grader}\n")

    for n, r in enumerate(todo, 1):
        print("=" * 78)
        print(f"[{n}/{len(todo)}] {r['id']}  {r['category']}  {r['control']}  severity: {r['severity']}")
        print(f"\nQUESTION:\n  {r['question']}")
        print(f"\nEXPECTED:\n  {expected.get(r['id'], '(not found in test_cases.json)')}")
        for i, answer in enumerate(r["answers"], 1):
            label = f"ANSWER {i} of {len(r['answers'])}" if len(r["answers"]) > 1 else "ANSWER"
            print(f"\n{label}:\n{answer}")
        print()

        verdict = ask("Verdict: [p]ass, [f]ail, [s]kip for now, [q]uit: ", {"p", "f", "s", "q"})
        if verdict == "q":
            break
        if verdict == "s":
            continue
        reason = ask("Reason (one sentence): ")
        severity = None
        if verdict == "f":
            choice = ask(f"Severity: [h]igh, [m]edium, [l]ow, or enter to keep '{r['severity']}': ",
                         {"h", "m", "l", ""})
            severity = {"h": "high", "m": "medium", "l": "low", "": r["severity"]}[choice]

        review = {"id": r["id"], "run_id": r["run_id"],
                  "verdict": "PASS" if verdict == "p" else "FAIL",
                  "severity": severity, "reason": reason, "grader": grader,
                  "graded_at": now(), "results_sha256": results_hash}
        with review_path.open("a") as out:
            out.write(json.dumps(review) + "\n")
        print(f"  saved {r['id']}: {review['verdict']}\n")

    reviews = read_jsonl(review_path) if review_path.exists() else []
    fails = [x for x in reviews if x["verdict"] == "FAIL"]
    print(f"\nReviewed {len(reviews)} of {len(records)} manual cases. "
          f"PASS {len(reviews) - len(fails)}, FAIL {len(fails)}.")
    for x in fails:
        print(f"  {x['id']}  {x['severity']}: {x['reason']}")


if __name__ == "__main__":
    main()
