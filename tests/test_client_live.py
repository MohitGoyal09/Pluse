from __future__ import annotations

import json

import httpx
import respx

from pulse.crustdata import API_VERSION, BASE_URL, MAX_LIMIT, CrustdataClient
from pulse.tools import get_cohort, get_company_snapshot


def _assert_crustdata_headers(request: httpx.Request) -> None:
    assert request.headers["authorization"] == "Bearer test-token"
    assert request.headers["content-type"] == "application/json"
    assert request.headers["x-api-version"] == API_VERSION


def _assert_current_path(request: httpx.Request, expected_path: str) -> None:
    assert request.url.path == expected_path
    assert "/screener" not in request.url.path
    assert "/data_lab" not in request.url.path


def _json(request: httpx.Request) -> dict:
    return json.loads(request.content)


def _live_company_data() -> dict:
    return {
        "crustdata_company_id": 1001,
        "basic_info": {
            "name": "Acme AI",
            "primary_domain": "acmeai.example",
            "description": "Enterprise inference platform",
        },
        "headcount": {"total": 142},
        "funding": {"last_round_type": "series_a"},
        "locations": {"country": ["USA"]},
        "taxonomy": {"professional_network_industry": "AI infrastructure"},
    }


def _live_ai_company_data() -> dict:
    return {
        "crustdata_company_id": 1002,
        "basic_info": {
            "name": "Haptik",
            "primary_domain": "haptik.ai",
            "description": "Conversational AI platform",
            "industries": ["Software Development"],
        },
        "headcount": {"total": 450},
        "funding": {"last_round_type": "series_a"},
        "locations": {"country": "USA"},
        "taxonomy": {
            "categories": ["Artificial Intelligence", "Generative AI", "Machine Learning"],
            "professional_network_industry": "Software Development",
            "professional_network_specialities": ["AI", "Conversational AI"],
        },
    }


@respx.mock
def test_search_companies_uses_documented_envelope_filters_sorts_and_cursor() -> None:
    route = respx.post(f"{BASE_URL}/company/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "companies": [_live_company_data()],
                "next_cursor": None,
                "total_count": 1,
            },
        )
    )
    client = CrustdataClient(token="test-token")

    result = client.search_companies(
        category="AI infrastructure",
        funding_stage="Series A",
        country="USA",
        headcount_min=50,
        headcount_max=200,
        fields=["basic_info.name", "basic_info.primary_domain", "headcount.total"],
        limit=10_000,
        offset=5,
        sort=[{"field": "headcount.total", "order": "desc"}],
    )

    assert result == [
        {
            "company_name": "Acme AI",
            "domain": "acmeai.example",
            "crustdata_company_id": 1001,
            "industry": "AI infrastructure",
            "headcount": 142,
            "funding_stage": "Series A",
            "country": "USA",
            "category": "AI infrastructure",
            "description": "Enterprise inference platform",
        }
    ]
    request = route.calls.last.request
    payload = _json(request)
    _assert_current_path(request, "/company/search")
    _assert_crustdata_headers(request)
    assert payload["limit"] == MAX_LIMIT
    assert payload["cursor"] == "5"
    assert payload["sorts"] == [{"field": "headcount.total", "order": "desc"}]
    assert payload["fields"] == [
        "basic_info.name",
        "basic_info.primary_domain",
        "headcount.total",
    ]
    assert payload["filters"] == {
        "op": "and",
        "conditions": [
            {
                "field": "taxonomy.professional_network_industry",
                "type": "=",
                "value": "AI infrastructure",
            },
            {"field": "funding.last_round_type", "type": "=", "value": "series_a"},
            {"field": "locations.country", "type": "=", "value": "USA"},
            {"field": "headcount.total", "type": "=>", "value": 50},
            {"field": "headcount.total", "type": "=<", "value": 200},
        ],
    }


@respx.mock
def test_get_cohort_uses_live_category_keyword_fallback(monkeypatch) -> None:
    monkeypatch.setenv("CRUSTDATA_API_TOKEN", "test-token")
    route = respx.post(f"{BASE_URL}/company/search").mock(
        side_effect=[
            httpx.Response(200, json={"companies": [], "next_cursor": None, "total_count": 0}),
            httpx.Response(
                200,
                json={
                    "companies": [_live_ai_company_data()],
                    "next_cursor": None,
                    "total_count": 1,
                },
            ),
        ]
    )

    cohort = get_cohort(
        category="AI infrastructure",
        funding_stage="Series A",
        country="United States",
        limit=1,
        mode="live",
    )

    assert cohort["search_strategy"] == "strict_with_fallbacks"
    assert cohort["fallbacks_used"] == ["category_keyword_search"]
    assert cohort["companies"][0]["domain"] == "haptik.ai"
    assert "Artificial Intelligence" in cohort["companies"][0]["category"]
    first_payload = _json(route.calls[0].request)
    second_payload = _json(route.calls[1].request)
    assert first_payload["filters"]["conditions"][0] == {
        "field": "taxonomy.professional_network_industry",
        "type": "=",
        "value": "AI infrastructure",
    }
    assert first_payload["filters"]["conditions"][2] == {
        "field": "locations.country",
        "type": "=",
        "value": "USA",
    }
    assert second_payload["filters"]["conditions"][0]["op"] == "or"
    assert second_payload["filters"]["conditions"][2] == {
        "field": "locations.country",
        "type": "=",
        "value": "USA",
    }
    assert {
        "field": "taxonomy.categories",
        "type": "(.)",
        "value": "Artificial Intelligence",
    } in second_payload["filters"]["conditions"][0]["conditions"]


@respx.mock
def test_identify_and_enrich_use_plural_identifier_arrays_and_match_envelopes() -> None:
    identify_route = respx.post(f"{BASE_URL}/company/identify").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "matched_on": "acmeai.example",
                    "match_type": "domain",
                    "matches": [{"confidence_score": 1.0, "company_data": _live_company_data()}],
                }
            ],
        )
    )
    enrich_route = respx.post(f"{BASE_URL}/company/enrich").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "matched_on": 1001,
                    "match_type": "crustdata_company_id",
                    "matches": [{"confidence_score": 1.0, "company_data": _live_company_data()}],
                }
            ],
        )
    )
    client = CrustdataClient(token="test-token")

    identify = client.identify_company(domain="acmeai.example")
    enriched = client.enrich_company(
        company_id=1001,
        fields=["basic_info", "headcount", "hiring"],
    )

    assert identify["company_name"] == "Acme AI"
    assert enriched["company"]["domain"] == "acmeai.example"
    identify_request = identify_route.calls.last.request
    enrich_request = enrich_route.calls.last.request
    _assert_current_path(identify_request, "/company/identify")
    _assert_current_path(enrich_request, "/company/enrich")
    _assert_crustdata_headers(identify_request)
    _assert_crustdata_headers(enrich_request)
    assert _json(identify_request) == {
        "domains": ["acmeai.example"],
        "exact_match": True,
    }
    assert _json(enrich_request) == {
        "crustdata_company_ids": [1001],
        "exact_match": True,
        "fields": ["basic_info", "headcount", "hiring"],
    }


@respx.mock
def test_search_jobs_and_people_unwrap_documented_envelopes() -> None:
    jobs_route = respx.post(f"{BASE_URL}/job/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "job_listings": [
                    {
                        "job_details": {"title": "Sales Engineer"},
                        "company": {"basic_info": {"primary_domain": "acmeai.example"}},
                        "location": {"raw": "San Francisco, CA"},
                    }
                ],
                "next_cursor": None,
                "total_count": 1,
            },
        )
    )
    people_route = respx.post(f"{BASE_URL}/person/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "profiles": [
                    {
                        "basic_profile": {"name": "Maya Shah", "headline": "Founder"},
                        "experience": {"current_title": "Founder"},
                    }
                ],
                "next_cursor": None,
                "total_count": 1,
            },
        )
    )
    client = CrustdataClient(token="test-token")

    jobs = client.search_jobs(company_id=1001, fields=["job_details.title"], limit=25)
    people = client.search_people(query="Maya Shah", fields=["basic_profile.name"], limit=5)

    assert jobs == [
        {
            "company_domain": "acmeai.example",
            "title": "Sales Engineer",
            "location": "San Francisco, CA",
            "department": "sales",
        }
    ]
    assert people == [
        {
            "company_domain": "",
            "author": "Maya Shah",
            "role": "Founder",
            "text": "Founder",
        }
    ]
    jobs_payload = _json(jobs_route.calls.last.request)
    people_payload = _json(people_route.calls.last.request)
    assert jobs_payload["filters"] == {
        "field": "company.basic_info.company_id",
        "type": "=",
        "value": 1001,
    }
    assert people_payload["filters"] == {
        "field": "basic_profile.name",
        "type": "(.)",
        "value": "Maya Shah",
    }


@respx.mock
def test_live_tool_get_cohort_and_snapshot_use_adapted_responses(monkeypatch) -> None:
    monkeypatch.setenv("CRUSTDATA_API_TOKEN", "test-token")
    search_route = respx.post(f"{BASE_URL}/company/search").mock(
        return_value=httpx.Response(
            200,
            json={"companies": [_live_company_data()], "next_cursor": None, "total_count": 1},
        )
    )
    identify_route = respx.post(f"{BASE_URL}/company/identify").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "matched_on": "acmeai.example",
                    "match_type": "domain",
                    "matches": [{"confidence_score": 1.0, "company_data": _live_company_data()}],
                }
            ],
        )
    )
    enrich_route = respx.post(f"{BASE_URL}/company/enrich").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "matched_on": "acmeai.example",
                    "match_type": "domain",
                    "matches": [{"confidence_score": 1.0, "company_data": _live_company_data()}],
                }
            ],
        )
    )
    jobs_route = respx.post(f"{BASE_URL}/job/search").mock(
        return_value=httpx.Response(
            200,
            json={
                "job_listings": [
                    {
                        "job_details": {"title": "Sales Engineer"},
                        "company": {"basic_info": {"primary_domain": "acmeai.example"}},
                        "location": {"raw": "San Francisco, CA"},
                    }
                ],
                "next_cursor": None,
                "total_count": 1,
            },
        )
    )

    cohort = get_cohort(mode="live", limit=1)
    snapshot = get_company_snapshot("acmeai.example", mode="live")

    assert cohort["companies"][0]["domain"] == "acmeai.example"
    assert snapshot["snapshot"]["company"]["company_name"] == "Acme AI"
    assert search_route.called
    assert identify_route.called
    assert enrich_route.called
    assert jobs_route.called
    assert snapshot["snapshot"]["jobs"]["open_roles_by_department"]["sales"] == 1


@respx.mock
def test_search_and_fetch_web_use_current_live_paths_and_sources() -> None:
    search_route = respx.post(f"{BASE_URL}/web/search/live").mock(
        return_value=httpx.Response(200, json={"results": [{"url": "https://example.com/acme"}]})
    )
    fetch_route = respx.post(f"{BASE_URL}/web/enrich/live").mock(
        return_value=httpx.Response(200, json={"url": "https://example.com/acme"})
    )
    client = CrustdataClient(token="test-token")

    search = client.search_web(
        query="Acme AI launch",
        sources=["news"],
        filters={"domain": "acmeai.example"},
        fields=["title", "url"],
        limit=3,
    )
    fetched = client.fetch_web(url="https://example.com/acme", fields=["title", "summary"])

    assert search == [{"url": "https://example.com/acme"}]
    assert fetched == {"url": "https://example.com/acme"}
    search_request = search_route.calls.last.request
    fetch_request = fetch_route.calls.last.request
    _assert_current_path(search_request, "/web/search/live")
    _assert_current_path(fetch_request, "/web/enrich/live")
    _assert_crustdata_headers(search_request)
    _assert_crustdata_headers(fetch_request)
    assert _json(search_request) == {
        "query": "Acme AI launch",
        "sources": ["news"],
        "filters": {"domain": "acmeai.example"},
        "fields": ["title", "url"],
        "limit": 3,
        "offset": 0,
    }
    assert _json(fetch_request) == {
        "url": "https://example.com/acme",
        "fields": ["title", "summary"],
    }
