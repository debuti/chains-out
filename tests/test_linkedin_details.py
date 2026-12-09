from datetime import datetime, timedelta

from chainsout import pipeline
from chainsout.models import Job
from chainsout.sources.linkedin_details import job_id


class FakeFetcher:
    def __init__(self, ok=True, block_after=None):
        self.ok, self.block_after, self.calls, self.blocks = ok, block_after, [], 0

    @property
    def blocked(self):
        return self.block_after is not None and len(self.calls) >= self.block_after

    def details(self, url):
        self.calls.append(url)
        if not self.ok:
            return None
        return {"description": "Fully remote within EU. Firmware in Rust for Cortex-M.",
                "job_type": "fulltime", "salary_min": None, "salary_max": None,
                "currency": "", "salary_interval": ""}


def li(n, title="Firmware Engineer", desc="", **kw):
    return Job(source="linkedin", url=f"https://www.linkedin.com/jobs/view/{n}",
               title=title, company=f"Acme {n}", location="Spain", description=desc, **kw)


def ingest(db, *jobs):
    pipeline.ingest(db, list(jobs))


def test_job_id():
    assert job_id("https://es.linkedin.com/jobs/view/firmware-at-x-4123456789?trk=a") == "4123456789"
    assert job_id("https://example.com/x") is None


def test_fetches_only_new_without_description_and_good_title(db, profile):
    ingest(db, li(1), li(2, title="Embedded Software Intern"), li(3, desc="already here, remote"))
    f = FakeFetcher()
    c = pipeline.enrich_linkedin(db, profile, f)
    assert c["linkedin_desc"] == 1 and len(f.calls) == 1 and f.calls[0].endswith("/1")
    pre = pipeline.prefilter_new(db, profile)
    assert pre["pending"] == 2  # 1 (ya con descripción) y 3


def test_without_description_waits_then_gives_up(db, profile):
    ingest(db, li(1))
    pipeline.enrich_linkedin(db, profile, FakeFetcher(ok=False))
    assert pipeline.prefilter_new(db, profile)["waiting_description"] == 1
    assert db.jobs_by_status("new")
    old = (datetime.now() - timedelta(days=3)).isoformat(timespec="seconds")
    db.conn.execute("UPDATE jobs SET fetched_at = ?", (old,))
    assert pipeline.prefilter_new(db, profile)["prefiltered"] == 1


def test_stops_when_blocked(db, profile):
    ingest(db, *[li(i) for i in range(1, 6)])
    f = FakeFetcher(ok=False, block_after=2)
    c = pipeline.enrich_linkedin(db, profile, f)
    assert len(f.calls) == 2 and c["linkedin_bloqueado"] == 1


def test_rotate_linkedin_queries(db):
    from chainsout.sources.jobspy_source import LINKEDIN_OFFSET_KEY, _rotate

    plan = [("linkedin", {"n": i}) for i in range(5)] + [("indeed", {"n": 9})]
    out, start = _rotate(plan, "linkedin", 2, db)
    assert start == 0 and [p[1]["n"] for p in out] == [0, 1, 9]
    db.kv_set(LINKEDIN_OFFSET_KEY, "4")
    out, start = _rotate(plan, "linkedin", 2, db)
    assert [p[1]["n"] for p in out] == [0, 4, 9]  # da la vuelta
    assert _rotate(plan, "linkedin", 0, db)[0] == plan


def test_partial_429_is_not_a_block(monkeypatch):
    import logging

    import pandas as pd

    from chainsout.sources import jobspy_source as js

    monkeypatch.setattr(js.time, "sleep", lambda s: None)
    calls = []

    def fake(site_name, **kw):
        calls.append(kw["search_term"])
        logging.getLogger("jobspy.linkedin").warning("response status code 429 (blocked)")
        rows = [] if kw["search_term"].startswith("vacía") else [
            {"site": "linkedin", "job_url": f"https://www.linkedin.com/jobs/view/{len(calls)}",
             "title": "Firmware", "company": "X", "location": "Spain"}]
        return pd.DataFrame(rows)

    cap = js._Capture()
    jl = logging.getLogger("jobspy")
    jl.addHandler(cap)
    try:
        plan = [("linkedin", {"search_term": t}) for t in
                ["a", "b", "c", "d", "vacía1", "vacía2", "vacía3", "e"]]
        stats = {}
        js._run_plan(fake, plan, stats, 24, 25, 0, 0, cap, [])
    finally:
        jl.removeHandler(cap)
    st = stats["linkedin"]
    assert st["partial"] == 4 and st["errors"] == 3 and "e" not in calls
