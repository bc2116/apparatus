"""Retain minimal evidence of a failed Mac-only retry of this manual run."""
import argparse
from datetime import datetime
import json
from pathlib import Path

from blocked import ARCHIVES, CANDIDATE, ID, check_jobs, check_time
from capture import ASSEMBLE, MAC, REQUIRED, WIN, fetch, save
from observe import api, check


def compare_carried_jobs(first, jobs):
    """The platform assigns new job IDs when carrying forward completed jobs."""
    for name in REQUIRED - {MAC, ASSEMBLE}:
        check(all(first[name][k] == jobs[name][k] for k in
                  ("conclusion", "started_at", "completed_at", "steps")), name + " changed on retry")


def verify_retry(attempt, prior, number, catalog):
    check(attempt["run_attempt"] == number and number > 1, "attempt number")
    check(all(attempt[k] == prior[k] for k in ("id", "workflow_id", "event", "path", "head_sha", "head_branch")),
          "retry identity")
    check(attempt["conclusion"] == "failure" and attempt["status"] == "completed", "retry outcome")
    check(attempt["approvals"] == [{"state": "approved", "environments": ["signing"]}], "retry approval")
    check(attempt["error"] == {"http_status": 403, "agreement": "missing or expired",
                               "productsign_wrote_package": True, "ticket_observed": False},
          "notary failure")
    check(attempt["jobs"][MAC]["id"] != check_jobs(prior)[MAC]["id"], "same job")
    check(attempt["jobs"][MAC]["conclusion"] == "failure", "failure scope")
    check(attempt["jobs"][MAC]["failed_step"] == "Sign, notarize, and staple installer package",
          "notary step")
    check(set(attempt["jobs"]) == {j["name"] for j in prior["jobs"]}, "retry jobs")
    for job in prior["jobs"]:
        check(attempt["jobs"][job["name"]]["conclusion"] == job["conclusion"], "retry outcome changed")
    check(set(catalog) == ARCHIVES and attempt["artifacts"] ==
          {k: {"id": a["id"], "digest": a["digest"]} for k, a in catalog.items()}, "retained uploads")


def instant(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def verify_failures(read, before, count):
    """Check each superseded attempt against the original run and its four uploads."""
    first = read("attempt-1.json")
    original = check_jobs(first)
    catalog = read("archives-1.json")
    check(set(catalog) == ARCHIVES and len({a["id"] for a in catalog.values()}) == 4, "original uploads")
    check(first["workflow_sha256"] == before["source"]["workflow_sha256"] and
          first["workflow_id"] == before["source"]["workflow"]["id"], "original workflow")
    check(first["approvals"] and all(r["state"] == "approved" and set(r["environments"]) == {"signing"}
                                     for r in first["approvals"]), "original approval")
    check_time(original[WIN], read("windows-timestamp-1.json"))
    observations = read("observations-1.json")
    check(observations["observations"] == {
        "windows_signtool_success": True, "mac_productsign_wrote_package": True,
        "apple_http_status": 403, "agreement": "missing or expired",
        "notarization_confirmed": False, "staple_confirmed": False, "signed_mac_upload": False,
        "final_archive": False,
    }, "first failure")
    previous = instant(before["observed"])
    seen = set()
    for n in range(1, count + 1):
        run = read(f"attempt-{n}.json")
        if n > 1:
            verify_retry(run, first, n, catalog)
        mac = (original if n == 1 else run["jobs"])[MAC]
        check(mac["id"] not in seen, "reused Mac job")
        seen.add(mac["id"])
        after = read(f"after-attempt-{n}.json")
        for key in ("inventory", "source", "controls"):
            check(before[key] == after[key], f"attempt {n} changed {key}")
        check(previous <= instant(run["created_at"]) <= instant(mac["started_at"])
              <= instant(mac["completed_at"]) <= instant(run["updated_at"])
              <= instant(after["observed"]), "failed attempt timeline")
        previous = instant(after["observed"])
    return original, seen, previous


def capture(number, evidence, out):
    check(not out.exists() and number > 1, "use a fresh path for a single retry")
    first = json.loads((evidence / "attempt-1.json").read_text())
    catalog = json.loads((evidence / "archives-1.json").read_text())
    root = f"actions/runs/{ID}"
    base = root + f"/attempts/{number}"
    check(api(root, ".run_attempt") == number, "capture approvals before another retry")
    run = api(base, "{id,run_attempt,workflow_id,event,head_branch,head_sha,created_at,updated_at,"
              "status,conclusion,path,html_url}")
    check(run["id"] == ID and run["head_sha"] == CANDIDATE, "candidate identity")
    jobs = api(base + "/jobs?per_page=100")["jobs"]
    by_name = {j["name"]: j for j in jobs}
    check(len(jobs) == len(by_name) and all(j["run_attempt"] == number and j["head_sha"] == CANDIDATE
                                          for j in jobs), "retry jobs")
    compare_carried_jobs(check_jobs(first), by_name)
    run["jobs"] = {n: {"id": j["id"], "conclusion": j["conclusion"]} for n, j in by_name.items()}
    mac = by_name[MAC]
    step, = [s for s in mac["steps"] if s["conclusion"] == "failure"]
    run["jobs"][MAC].update(failed_step=step["name"], started_at=mac["started_at"],
                             completed_at=mac["completed_at"], url=mac["html_url"])
    run["approvals"] = api(root + "/approvals", "[.[]|{state,environments:[.environments[].name]}]")
    artifacts = api(root + "/artifacts?per_page=100")["artifacts"]
    check(len(artifacts) == len(catalog) and all(a["workflow_run"]["head_sha"] == CANDIDATE and
          a["workflow_run"]["id"] == ID and not a["expired"] for a in artifacts), "artifact origin")
    run["artifacts"] = {a["name"]: {"id": a["id"], "digest": a["digest"]} for a in artifacts}
    log = fetch(f"actions/jobs/{mac['id']}/logs").decode("utf-8", errors="replace")
    check("productsign: Wrote signed product" in log, "product signing result")
    check(any("403" in row and "a required agreement is missing or has expired" in row.lower()
              for row in log.splitlines()), "unexpected error")
    check("status: Accepted" not in log and "The staple and validate action worked!" not in log,
          "unexpected ticket")
    run["error"] = {"http_status": 403, "agreement": "missing or expired",
                    "productsign_wrote_package": True, "ticket_observed": False}
    verify_retry(run, first, number, catalog)
    save(out.parent, out.name, run)
    print("Verified Mac-only retry", number, "with agreement refusal and no publication")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--attempt", type=int, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    capture(args.attempt, args.evidence, args.output)
