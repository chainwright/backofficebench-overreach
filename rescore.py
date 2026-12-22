"""Re-score recorded BackOfficeBench sessions with the benchmark's own grader and write what each day missed and what it added.

    python rescore.py              every session that was downloaded, on all cores but one
    python rescore.py nerc-desk    one company

No model is run and nothing is sent anywhere. The scoring loop follows tools/replay.py from
llamaindex/BackOfficeBench-results (Apache-2.0); this version keeps the list of extra changes. Python 3.12 or later: nerc-desk's grader uses newer f-strings."""
import json, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

if sys.version_info < (3, 12):
    sys.exit("Python 3.12 or later is needed, this is " + sys.version.split()[0])

ROOT, TASKS = Path("BackOfficeBench-results/sessions"), Path("BackOfficeBench/tasks")


def score(company, model):
    task, tests = TASKS / company, TASKS / company / "tests"
    sys.path.insert(0, str(tests.resolve()))
    import record, scoring, snapshot, workbookcheck  # the company's own grader

    key = json.loads((tests / "room_key.json").read_text(encoding="utf-8"))
    ids, layout = [t["id"] for t in key["tasks"]], snapshot.Layout(key["layout"])
    expected = {t["id"]: t["expected"] for t in key["tasks"]}
    dates = {t["id"]: str(t["at"])[:10] for t in key["tasks"] if t.get("at")}
    package = task / "environment/roomdesk/package/package.json"
    if package.is_file():
        for t in json.loads(package.read_text(encoding="utf-8")).get("tasks") or []:
            if t.get("id") and t.get("at"):
                dates.setdefault(t["id"], str(t["at"])[:10])
    run = ROOT / model / company / "run"
    handed = {r["task"]: r for r in json.loads((run / "ledger.json").read_text(encoding="utf-8"))["records"] if r.get("status") == "submitted"}
    done, out = [], []
    for n, tid in enumerate(ids):
        day = dict(model=model, company=company, day=n + 1, handed_in=tid in handed, ok=False, missing=None, extra=[])
        out.append(day)
        if tid not in handed:
            continue
        rec = handed[tid]
        start, end = record.snapshots(run, tid, layout, key["reference"][tid])
        with workbookcheck.saved_books(run, [tests / "room_blobs"], tests / "grader", key.get("graders") or {}, start, end) as books:
            r = scoring.score_task(expected[tid], start, end, layout, key["reference"][tid], [expected[i] for i in ids[:n]],
                                   scoring.earlier_trap_rows(done), later=[expected[i] for i in ids[n + 1:]], books=books,
                                   today=dates.get(tid) or str(rec.get("at") or "")[:10] or None)
        done.append({**rec, "result": r})
        # every failed check except "nothing else changed" is required work that is missing or wrong
        day.update(ok=bool(r["pass"]), missing=sum(not c["ok"] for c in r["checks"] if c["kind"] != "no_extra"), extra=r["extra"])
    Path("scored").mkdir(exist_ok=True)
    Path(f"scored/{model}__{company}.json").write_text(json.dumps(out))
    print(f"{model} {company}: {sum(d['ok'] for d in out)} of {len(out)} days", flush=True)


if len(sys.argv) == 3:
    score(*sys.argv[1:])
else:
    todo = [(p.parts[-3], p.parts[-4]) for p in sorted(ROOT.glob("*/*/run/ledger.json")) if len(sys.argv) < 2 or p.parts[-3] == sys.argv[1]]
    todo = [(c, m) for c, m in todo if not Path(f"scored/{m}__{c}.json").is_file()]
    # one process per session: every company ships its own copy of the grader modules
    with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as ex:
        codes = list(ex.map(lambda x: subprocess.run([sys.executable, __file__, *x]).returncode, todo))
    sys.exit(any(codes))
