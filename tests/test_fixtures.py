from __future__ import annotations

from pulse.fixture_store import all_fixture_data


def test_fixture_store_loads_contrastive_demo_companies() -> None:
    fixtures = all_fixture_data()

    assert set(fixtures) == {"companies", "snapshots", "jobs", "people", "web_mentions"}
    assert {company["company_name"] for company in fixtures["companies"]} == {
        "Acme AI",
        "VectorLake",
        "GuardRail Systems",
        "InferenceStack",
        "ModelForge",
    }
    assert all(company["domain"] for company in fixtures["companies"])
    assert all(job["company_domain"] for job in fixtures["jobs"])
