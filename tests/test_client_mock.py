from __future__ import annotations

from pulse.crustdata import MAX_LIMIT, CrustdataClient


def test_from_env_defaults_to_mock_mode_without_token(monkeypatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)

    client = CrustdataClient.from_env()

    assert client.is_mock is True


def test_from_env_treats_whitespace_token_as_mock(monkeypatch) -> None:
    monkeypatch.setenv("CRUSTDATA_API_TOKEN", "   ")

    client = CrustdataClient.from_env()

    assert client.is_mock is True


def test_search_companies_uses_fixture_filters_and_clamps_limit(monkeypatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)
    client = CrustdataClient.from_env()

    companies = client.search_companies(
        category="AI infrastructure",
        country="USA",
        headcount_min=80,
        headcount_max=180,
        limit=10_000,
    )

    assert len(companies) <= MAX_LIMIT
    assert {company["domain"] for company in companies} == {
        "acmeai.example",
        "vectorlake.example",
        "inferencestack.example",
    }
    assert all(isinstance(company, dict) for company in companies)


def test_identify_company_returns_plain_fixture_dict(monkeypatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)
    client = CrustdataClient.from_env()

    company = client.identify_company(domain="guardrailsystems.example")

    assert company["company_name"] == "GuardRail Systems"
    assert company["crustdata_company_id"] == 1003
    assert type(company) is dict


def test_enrich_company_joins_company_jobs_people_and_web_fixture_data(monkeypatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)
    client = CrustdataClient.from_env()

    enriched = client.enrich_company(domain="acmeai.example")

    assert enriched["company"]["company_name"] == "Acme AI"
    assert enriched["snapshot"]["web_traffic_mom_pct"] == 31
    assert {job["department"] for job in enriched["jobs"]} >= {"sales", "engineering"}
    assert enriched["people"][0]["author"] == "Maya Shah"
    assert enriched["web_mentions"][0]["url"] == "https://example.com/acme-enterprise"


def test_mock_search_methods_return_lists_and_honor_company_filters(monkeypatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)
    client = CrustdataClient.from_env()

    jobs = client.search_jobs(company_domain="guardrailsystems.example", limit=2)
    people = client.search_people(company_domain="guardrailsystems.example")
    web = client.search_web(
        query="partnership",
        filters={"company_domain": "guardrailsystems.example"},
    )

    assert [job["company_domain"] for job in jobs] == [
        "guardrailsystems.example",
        "guardrailsystems.example",
    ]
    assert people == [
        {
            "company_domain": "guardrailsystems.example",
            "author": "Elena Morris",
            "role": "Founder",
            "text": (
                "AI governance is moving from experimentation to procurement, security review, "
                "and implementation at global enterprises."
            ),
        }
    ]
    assert web[0]["title"] == "GuardRail Systems signs financial services partnership"


def test_fetch_web_returns_matching_fixture_or_url_fallback(monkeypatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)
    client = CrustdataClient.from_env()

    match = client.fetch_web(url="https://example.com/vectorlake-benchmark")
    missing = client.fetch_web(url="https://example.com/missing")

    assert match["source"] == "AI Systems Weekly"
    assert missing == {"url": "https://example.com/missing"}


def test_fetch_web_rejects_non_http_urls(monkeypatch) -> None:
    monkeypatch.delenv("CRUSTDATA_API_TOKEN", raising=False)
    client = CrustdataClient.from_env()

    try:
        client.fetch_web(url="file:///etc/passwd")
    except ValueError as error:
        assert "http://" in str(error)
    else:
        raise AssertionError("expected non-http URL to be rejected")
