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

import reviews
import store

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
            err = reviews.check(rv)
            if err:
                sys.exit("NOT SAVED\n" + "\n".join(err))
            store.save(d / "review.json", rv)
            print("saved, the app shows it within a few seconds")


if __name__ == "__main__":
    main()
