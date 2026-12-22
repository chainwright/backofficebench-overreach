"""Download what the re-score needs: answer keys and graders (about 250 MB) and the recorded hand-ins (about 11 MB a model).

    python fetch.py                      every model
    python fetch.py --only neon opus-5-6 some models (ids as in sessions.jsonl)
    python fetch.py --company nerc-desk  one company

Standard library only. Files that are already here are kept."""
import argparse, concurrent.futures as cf, json, os, time, urllib.request

API = "https://huggingface.co/api/datasets/llamaindex/{}/tree/main/{}?recursive=true"
FILE = "https://huggingface.co/datasets/llamaindex/{}/resolve/main/{}"
TASKS, RUNS = "BackOfficeBench", "BackOfficeBench-results"


def get(url):
    for attempt in range(6):
        try:
            return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "overreach-fetch"}), timeout=60)
        except Exception as e:
            if attempt == 5:
                raise SystemExit(f"{url}: {e}")
            time.sleep(3 * (attempt + 1))


def listing(repo, folder):
    url, out = API.format(repo, folder), []
    while url:
        r = get(url)
        out += [(repo, x["path"]) for x in json.loads(r.read()) if x["type"] == "file"]
        link = r.headers.get("Link") or ""
        url = link.split("<")[1].split(">")[0] if 'rel="next"' in link else None
    return out


def save(repo, path, to=None):
    to = to or f"{repo}/{path}"
    if os.path.exists(to):
        return
    data = get(FILE.format(repo, path)).read()
    os.makedirs(os.path.dirname(to) or ".", exist_ok=True)
    with open(to + ".part", "wb") as f:
        f.write(data)
    os.replace(to + ".part", to)


a = argparse.ArgumentParser(); a.add_argument("--only", nargs="*"); a.add_argument("--company", nargs="*"); a = a.parse_args()
save(RUNS, "sessions.jsonl", "sessions.jsonl")
sessions = [json.loads(l) for l in open("sessions.jsonl")]
companies = a.company or sorted({s["company"] for s in sessions})
models = a.only or list(dict.fromkeys(s["model_id"] for s in sessions))
folders = [(TASKS, f"tasks/{c}/tests") for c in companies] + [(RUNS, f"sessions/{m}/{c}/run") for m in models for c in companies]
with cf.ThreadPoolExecutor(8) as ex:
    files = [f for part in ex.map(lambda x: listing(*x), folders) for f in part]
    files += [(TASKS, f"tasks/{c}/environment/roomdesk/package/package.json") for c in companies]
    print(len(files), "files", flush=True)
    list(ex.map(lambda f: save(*f), files))
print("done")
