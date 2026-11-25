"""Claude's side of the tool. Any Python 3.9+ runs it.

  python claude_tool.py list                       recent attempts
  python claude_tool.py show [ID|latest]           transcript + measurements
  python claude_tool.py brief COMPANY              print the saved research brief and its path
  python claude_tool.py add-question --text "..." [--company X --role Y --kind K --think S --limit S]
  python claude_tool.py review ID review.json      validate and publish a review to the app
"""
import argparse
import json
import sys
from pathlib import Path

import store

VERDICTS = ("supported", "wrong", "unverified", "outdated")


def check(v):
    err = []
    if type(v.get("content_score")) is not int or not 0 <= v["content_score"] <= 100:
        err.append("content_score must be an integer 0-100")
    if not isinstance(v.get("verdict"), str) or not v["verdict"].strip():
        err.append("verdict must be a short string")
    comp = v.get("competencies")
    if not (isinstance(comp, list) and 1 <= len(comp) <= 3):
        err.append("competencies must be a list of 1-3")
    elif not all(isinstance(c, dict) and c.get("name") in store.COMPETENCIES and type(c.get("level")) is int
                 and 1 <= c["level"] <= 5 and all(isinstance(c.get(k), str) and c[k].strip() for k in ("evidence", "next"))
                 for c in comp):
        err.append(f"each competency needs level 1-5, evidence, next, and a name from {list(store.COMPETENCIES)}")
    pts = v.get("parts")
    if not (isinstance(pts, list) and 1 <= len(pts) <= 6 and all(
            isinstance(x, dict) and x.get("part") and x.get("answered") in ("yes", "partly", "no")
            and isinstance(x.get("note", ""), str) for x in pts)):
        err.append("parts must be 1-6 of {part, answered: yes|partly|no, note}")
    for k in ("strengths", "fixes"):
        x = v.get(k)
        if not (isinstance(x, list) and 1 <= len(x) <= 5 and all(isinstance(s, str) for s in x)):
            err.append(f"{k} must be 1-5 strings")
    for f in v.get("fact_checks", []):
        if not (isinstance(f, dict) and f.get("claim") and f.get("verdict") in VERDICTS):
            err.append(f"each fact_check needs a claim and a verdict from {VERDICTS}")
        elif f["verdict"] != "unverified" and not str(f.get("source", "")).startswith("https://"):
            err.append(f"fact_check '{f['claim'][:40]}' needs an https source, or mark it unverified")
    for k in ("research_to_add", "follow_up_question"):
        if not isinstance(v.get(k, ""), str):
            err.append(f"{k} must be a string")
    return err


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    s = p.add_subparsers(dest="cmd", required=True)
    s.add_parser("list")
    s.add_parser("show").add_argument("id", nargs="?", default="latest")
    s.add_parser("brief").add_argument("company")
    a = s.add_parser("add-question")
    a.add_argument("--text", required=True)
    a.add_argument("--kind", default="", choices=("", *store.KINDS), help="left out: detected from the question")
    for k in ("company", "role", "competency"):
        a.add_argument("--" + k, default="")
    a.add_argument("--think", type=int, default=30)
    a.add_argument("--limit", type=int, default=90)
    v = s.add_parser("review")
    v.add_argument("id")
    v.add_argument("file")
    o = p.parse_args()

    if o.cmd == "list":
        for x in store.attempts()[:20]:
            c = "-" if x["content"] is None else x["content"]
            print(f"{x['id']} | delivery {x['scores']['delivery']} prose {x['scores']['prose']} content {c} | "
                  f"{x['question']['company']} | {x['question']['text']}")
    elif o.cmd == "brief":
        bp = store.brief_path(o.company)
        print(bp)
        print(bp.read_text("utf-8") if bp and bp.exists() else "(no brief yet)")
    elif o.cmd == "add-question":
        print("added", store.add_question(vars(o)))
    else:
        if o.id == "latest":
            got = store.attempts()
            if not got:
                sys.exit("no attempts recorded yet")
            o.id = got[0]["id"]
        try:
            d = store.attempt_dir(o.id)
        except KeyError:
            sys.exit(f"no attempt {o.id}")
        if o.cmd == "show":
            print(store.markdown(o.id))
        else:
            rv = json.loads(Path(o.file).read_text("utf-8"))
            err = check(rv)
            if err:
                sys.exit("NOT SAVED\n" + "\n".join(err))
            store.save(d / "review.json", rv)
            print("saved, the app shows it within a few seconds")


if __name__ == "__main__":
    main()
