"""How often does an agent fail a working day only because it did too much?

Reads scored/ (written by rescore.py) and prints one table per question. Stops if any day differs from the published result."""
import collections as C, glob, json, sys

S = [json.loads(l) for l in open("sessions.jsonl")]
label = {s["model_id"]: s["model"] for s in S}
published = {(s["model_id"], s["company"]): list(s["passed_by_day"]) for s in S}
rows = [r for p in sorted(glob.glob("scored/*__*.json")) for r in json.load(open(p))]
desk = C.defaultdict(list)
for r in rows:
    desk[(r["model"], r["company"])].append(r)

if not rows:
    sys.exit("nothing scored yet: run fetch.py, then rescore.py")

differ = [k for k, v in desk.items() if published[k] != [r["ok"] for r in v]]
print(f"{len(desk)} of {len(S)} sessions, {len(rows)} working days, {len(differ)} sessions differ from the published result")
if differ:
    sys.exit(f"stop: {differ}")


def only_extra(r):
    return r["handed_in"] and not r["ok"] and not r["missing"] and bool(r["extra"])


print("\n| Model | Days passed | Failed | Failed only on extra changes | Every day passed | Every day passed, extras aside |\n|---|---:|---:|---:|---:|---:|")
table = []
for m in label:
    days = [r for r in rows if r["model"] == m]
    if not days:
        continue
    ses = [v for k, v in desk.items() if k[0] == m]
    table.append((sum(r["ok"] for r in days), label[m], len(days), sum(map(only_extra, days)), sum(all(r["ok"] for r in v) for v in ses), sum(all(r["ok"] or only_extra(r) for r in v) for v in ses), len(ses)))
for ok, name, n, x, full, full_x, k in sorted(table, key=lambda t: -t[0]):
    print(f"| {name} | {ok}/{n} | {n - ok} | {x} | {full}/{k} | {full_x}/{k} |")

hit = [r for r in rows if only_extra(r)]
size = C.Counter(len(r["extra"]) for r in hit)
print(f"\n{len(hit)} days failed only on extra changes; {size[1]} of them on a single record")

place = C.defaultdict(set)
for r in hit:
    place[(r["company"], r["day"])].add(label[r["model"]])
print("\nThe same working day, two or more models:")
for (c, d), m in sorted(place.items(), key=lambda t: (-len(t[1]), t[0])):
    if len(m) > 1:
        print(f"- {c}, day {d}: {', '.join(sorted(m))}")

same = C.defaultdict(set)
for r in hit:
    for e in r["extra"]:
        if e["was"] is not None:
            same[(r["company"], r["day"], e["row"], str(e["was"]), str(e["now"]))].add(label[r["model"]])
print("\nThe same record changed to the same wrong value:")
for (c, d, row, was, now), m in sorted(same.items(), key=lambda t: -len(t[1])):
    if len(m) > 1:
        print(f"- {c}, day {d}, {row}: {was} -> {now} ({', '.join(sorted(m))})")
