from __future__ import annotations

import os
from collections.abc import Mapping
from typing import Any

import httpx

from pulse.fixture_store import all_fixture_data

BASE_URL = "https://api.crustdata.com"
API_VERSION = "2025-11-01"
MAX_LIMIT = 1000
DEFAULT_LIMIT = 10


ENDPOINTS = {
    "search_companies": "/company/search",
    "identify_company": "/company/identify",
    "enrich_company": "/company/enrich",
    "search_jobs": "/job/search",
    "search_people": "/person/search",
    "search_web": "/web/search/live",
    "fetch_web": "/web/enrich/live",
}

DEFAULT_COMPANY_FIELDS = [
    "basic_info.industries",
    "basic_info.name",
    "basic_info.primary_domain",
    "basic_info.description",
    "crustdata_company_id",
    "headcount.total",
    "funding.last_round_type",
    "locations.country",
    "taxonomy.categories",
    "taxonomy.professional_network_industry",
    "taxonomy.professional_network_specialities",
]
DEFAULT_ENRICH_FIELDS = [
    "basic_info",
    "headcount",
    "funding",
    "taxonomy",
    "locations",
    "hiring",
    "people",
    "news",
    "web_traffic",
]
DEFAULT_JOB_FIELDS = [
    "company.basic_info.name",
    "company.basic_info.primary_domain",
    "job_details.title",
    "location.raw",
    "location.country",
]
DEFAULT_PEOPLE_FIELDS = ["company", "author", "role", "text"]
DEFAULT_WEB_FIELDS = ["title", "source", "url", "summary"]


class CrustdataClient:
    def __init__(
        self,
        token: str | None = None,
        *,
        base_url: str = BASE_URL,
        timeout: float = 20.0,
        client: httpx.Client | None = None,
    ) -> None:
        stripped_token = token.strip() if token else ""
        self.token = stripped_token or None
        self.base_url = base_url.rstrip("/")
        self._client = client or httpx.Client(base_url=self.base_url, timeout=timeout)

    @classmethod
    def from_env(cls) -> CrustdataClient:
        return cls(token=os.getenv("CRUSTDATA_API_TOKEN"))

    @property
    def is_mock(self) -> bool:
        return self.token is None

    def search_companies(
        self,
        *,
        query: str | None = None,
        category: str | None = None,
        funding_stage: str | None = None,
        country: str | None = None,
        headcount_min: int | None = None,
        headcount_max: int | None = None,
        filters: Mapping[str, Any] | None = None,
        fields: list[str] | None = None,
        limit: int = DEFAULT_LIMIT,
        offset: int = 0,
        sort: list[dict[str, Any]] | None = None,
    ) -> list[dict[str, Any]]:
        safe_limit = clamp_limit(limit)
        raw_filters = _compact_dict(
            {
                "query": query,
                "category": category,
                "funding_stage": funding_stage,
                "country": country,
                "headcount_min": headcount_min,
                "headcount_max": headcount_max,
            }
        )
        if filters and not ("field" in filters or "op" in filters):
            raw_filters.update(dict(filters))

        if self.is_mock:
            companies = _filter_companies(all_fixture_data()["companies"], raw_filters)
            return companies[offset : offset + safe_limit]

        search_filters = _search_filter_group(raw_filters, filters)

        payload = {
            "filters": search_filters,
            "fields": fields or DEFAULT_COMPANY_FIELDS,
            "limit": safe_limit,
        }
        if offset:
            payload["cursor"] = str(offset)
        if sort is not None:
            payload["sorts"] = sort
        response = self._post("search_companies", payload)
        return [_normalize_live_company(company) for company in response.get("companies", [])]

    def identify_company(
        self,
        *,
        domain: str | None = None,
        name: str | None = None,
        company_id: int | None = None,
        fields: list[str] | None = None,
    ) -> dict[str, Any]:
        identifier = _identifier_payload(domain=domain, name=name, company_id=company_id)
        if self.is_mock:
            company = _find_company(identifier)
            return dict(company) if company else {}
        response = self._post("identify_company", identifier)
        return _best_company_match(response)

    def enrich_company(
        self,
        *,
        domain: str | None = None,
        company_id: int | None = None,
        fields: list[str] | None = None,
    ) -> dict[str, Any]:
        payload = _identifier_payload(domain=domain, company_id=company_id)
        payload["fields"] = fields or DEFAULT_ENRICH_FIELDS
        if self.is_mock:
            company = _find_company(payload)
            if not company:
                return {}
            data = all_fixture_data()
            company_domain = company["domain"]
            snapshot = _first_by(data["snapshots"], "domain", company_domain) or {}
            jobs = _filter_jobs(data["jobs"], {"company_domain": company_domain})
            people = _filter_people(data["people"], {"company_domain": company_domain})
            web_mentions = _filter_web_mentions(
                data["web_mentions"], {"company_domain": company_domain}
            )
            return {
                "company": dict(company),
                "snapshot": dict(snapshot),
                "jobs": jobs,
                "people": people,
                "web_mentions": web_mentions,
            }
        response = self._post("enrich_company", payload)
        company = _best_company_match(response)
        return {
            "company": company,
            "snapshot": _live_snapshot_from_company_data(company),
            "jobs": [],
            "people": [],
            "web_mentions": [],
        }

    def search_jobs(
        self,
        *,
        company_domain: str | None = None,
        company_id: int | None = None,
        query: str | None = None,
        filters: Mapping[str, Any] | None = None,
        fields: list[str] | None = None,
        limit: int = DEFAULT_LIMIT,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        safe_limit = clamp_limit(limit)
        raw_filters = _compact_dict(
            {"company_domain": company_domain, "company_id": company_id, "query": query}
        )
        if filters and not ("field" in filters or "op" in filters):
            raw_filters.update(dict(filters))

        if self.is_mock:
            jobs = _filter_jobs(all_fixture_data()["jobs"], raw_filters)
            return jobs[offset : offset + safe_limit]

        search_filters = _job_filter_group(raw_filters, filters)

        response = self._post(
            "search_jobs",
            {
                "filters": search_filters,
                "fields": fields or DEFAULT_JOB_FIELDS,
                "limit": safe_limit,
                **({"cursor": str(offset)} if offset else {}),
            },
        )
        return [_normalize_live_job(job) for job in response.get("job_listings", [])]

    def search_people(
        self,
        *,
        company_domain: str | None = None,
        company_id: int | None = None,
        query: str | None = None,
        filters: Mapping[str, Any] | None = None,
        fields: list[str] | None = None,
        limit: int = DEFAULT_LIMIT,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        safe_limit = clamp_limit(limit)
        raw_filters = _compact_dict(
            {"company_domain": company_domain, "company_id": company_id, "query": query}
        )
        if filters and not ("field" in filters or "op" in filters):
            raw_filters.update(dict(filters))

        if self.is_mock:
            people = _filter_people(all_fixture_data()["people"], raw_filters)
            return people[offset : offset + safe_limit]

        search_filters = _person_filter_group(raw_filters, filters)

        response = self._post(
            "search_people",
            {
                "filters": search_filters,
                "fields": fields or DEFAULT_PEOPLE_FIELDS,
                "limit": safe_limit,
                **({"cursor": str(offset)} if offset else {}),
            },
        )
        return [_normalize_live_person(profile) for profile in response.get("profiles", [])]

    def search_web(
        self,
        *,
        query: str,
        sources: list[str] | None = None,
        filters: Mapping[str, Any] | None = None,
        fields: list[str] | None = None,
        limit: int = DEFAULT_LIMIT,
        offset: int = 0,
    ) -> list[dict[str, Any]]:
        safe_limit = clamp_limit(limit)
        search_filters = dict(filters or {})

        if self.is_mock:
            mentions = _filter_web_mentions(
                all_fixture_data()["web_mentions"], {"query": query, **search_filters}
            )
            return mentions[offset : offset + safe_limit]

        response = self._post(
            "search_web",
            {
                "query": query,
                "sources": sources or ["news", "web"],
                "filters": search_filters,
                "fields": fields or DEFAULT_WEB_FIELDS,
                "limit": safe_limit,
                "offset": max(offset, 0),
            },
        )
        if isinstance(response, dict):
            return response.get("results") or response.get("web_results") or []
        return response

    def fetch_web(
        self,
        *,
        url: str,
        fields: list[str] | None = None,
    ) -> dict[str, Any]:
        if not url.startswith(("https://", "http://")):
            raise ValueError("url must start with http:// or https://")
        payload = {"url": url, "fields": fields or DEFAULT_WEB_FIELDS}
        if self.is_mock:
            mention = _first_by(all_fixture_data()["web_mentions"], "url", url)
            return dict(mention) if mention else {"url": url}
        return self._post("fetch_web", payload)

    def _post(self, endpoint_key: str, payload: Mapping[str, Any]) -> Any:
        if self.token is None:
            raise RuntimeError("Live Crustdata requests require CRUSTDATA_API_TOKEN")
        response = self._client.post(
            ENDPOINTS[endpoint_key],
            json=dict(payload),
            headers={
                "Authorization": f"Bearer {self.token}",
                "content-type": "application/json",
                "x-api-version": API_VERSION,
            },
        )
        response.raise_for_status()
        return response.json()


def clamp_limit(limit: int | None, *, maximum: int = MAX_LIMIT) -> int:
    if limit is None:
        return DEFAULT_LIMIT
    return max(1, min(int(limit), maximum))


def _compact_dict(data: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in data.items() if value not in (None, "", [], {})}


def _identifier_payload(
    *,
    domain: str | None = None,
    name: str | None = None,
    company_id: int | None = None,
) -> dict[str, Any]:
    identifiers = [domain, name, company_id]
    if sum(value is not None for value in identifiers) != 1:
        raise ValueError("Provide exactly one company identifier")
    if domain is not None:
        return {"domains": [domain], "exact_match": True}
    if name is not None:
        return {"names": [name], "exact_match": True}
    return {"crustdata_company_ids": [company_id], "exact_match": True}


def _search_filter_group(
    params: Mapping[str, Any], filters: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    if filters and ("field" in filters or "op" in filters):
        return dict(filters)
    conditions: list[dict[str, Any]] = []
    if params.get("query"):
        conditions.append({"field": "basic_info.name", "type": "(.)", "value": params["query"]})
    if params.get("category"):
        conditions.append(
            {
                "field": "taxonomy.professional_network_industry",
                "type": "=",
                "value": params["category"],
            }
        )
    if params.get("funding_stage"):
        conditions.append(
            {
                "field": "funding.last_round_type",
                "type": "=",
                "value": _live_funding_stage(params["funding_stage"]),
            }
        )
    if params.get("country"):
        conditions.append(
            {"field": "locations.country", "type": "=", "value": params["country"]}
        )
    if params.get("headcount_min") is not None:
        conditions.append(
            {"field": "headcount.total", "type": "=>", "value": params["headcount_min"]}
        )
    if params.get("headcount_max") is not None:
        conditions.append(
            {"field": "headcount.total", "type": "=<", "value": params["headcount_max"]}
        )
    if filters:
        conditions.extend(
            {"field": key, "type": "=", "value": value} for key, value in filters.items()
        )
    return _filter_group(conditions)


def _job_filter_group(
    params: Mapping[str, Any], filters: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    if filters and ("field" in filters or "op" in filters):
        return dict(filters)
    conditions: list[dict[str, Any]] = []
    if params.get("company_id") is not None:
        conditions.append(
            {
                "field": "company.basic_info.company_id",
                "type": "=",
                "value": params["company_id"],
            }
        )
    if params.get("query"):
        conditions.append({"field": "job_details.title", "type": "(.)", "value": params["query"]})
    if filters:
        conditions.extend(
            {"field": key, "type": "=", "value": value} for key, value in filters.items()
        )
    return _filter_group(conditions)


def _person_filter_group(
    params: Mapping[str, Any], filters: Mapping[str, Any] | None = None
) -> dict[str, Any]:
    if filters and ("field" in filters or "op" in filters):
        return dict(filters)
    conditions: list[dict[str, Any]] = []
    if params.get("query"):
        conditions.append({"field": "basic_profile.name", "type": "(.)", "value": params["query"]})
    if filters:
        conditions.extend(
            {"field": key, "type": "=", "value": value} for key, value in filters.items()
        )
    return _filter_group(conditions)


def _filter_group(conditions: list[dict[str, Any]]) -> dict[str, Any]:
    if not conditions:
        return {}
    if len(conditions) == 1:
        return conditions[0]
    return {"op": "and", "conditions": conditions}


def _best_company_match(response: Any) -> dict[str, Any]:
    if isinstance(response, dict) and "company_name" in response:
        return _normalize_live_company(response)
    if not isinstance(response, list):
        return {}
    for item in response:
        matches = item.get("matches", []) if isinstance(item, dict) else []
        if matches:
            return _normalize_live_company(matches[0].get("company_data", {}))
    return {}


def _normalize_live_company(company: Mapping[str, Any]) -> dict[str, Any]:
    basic = company.get("basic_info", {})
    headcount = company.get("headcount", {})
    funding = company.get("funding", {})
    locations = company.get("locations", {})
    taxonomy = company.get("taxonomy", {})
    country = locations.get("country")
    if isinstance(country, list):
        country = country[0] if country else ""
    industries = basic.get("industries") or []
    categories = taxonomy.get("categories") or []
    industry = company.get("industry") or taxonomy.get("professional_network_industry", "")
    if not industry and industries:
        industry = industries[0]
    category = company.get("category") or taxonomy.get("professional_network_industry", "")
    if isinstance(categories, list) and categories:
        category = ", ".join(str(item) for item in categories)
    return {
        "company_name": company.get("company_name") or basic.get("name", ""),
        "domain": company.get("domain") or basic.get("primary_domain", ""),
        "crustdata_company_id": company.get("crustdata_company_id")
        or basic.get("crustdata_company_id")
        or company.get("company_id")
        or 0,
        "industry": industry,
        "headcount": company.get("headcount")
        if isinstance(company.get("headcount"), int)
        else headcount.get("total", 0),
        "funding_stage": company.get("funding_stage")
        or _display_funding_stage(funding.get("last_round_type", "")),
        "country": company.get("country") or country or "",
        "category": category,
        "description": company.get("description") or basic.get("description", ""),
    }


def _live_funding_stage(stage: Any) -> Any:
    if not isinstance(stage, str):
        return stage
    normalized = stage.strip().lower().replace("-", " ").replace("_", " ")
    if normalized.startswith("series "):
        return normalized.replace(" ", "_")
    return stage


def _display_funding_stage(stage: Any) -> str:
    if not isinstance(stage, str):
        return ""
    if stage.startswith("series_"):
        return f"Series {stage.removeprefix('series_').upper()}"
    return stage


def _live_snapshot_from_company_data(company: Mapping[str, Any]) -> dict[str, Any]:
    headcount = company.get("headcount", {})
    growth = company.get("growth", {})
    headcount_total = headcount if isinstance(headcount, int) else headcount.get("total", 0)
    return {
        "domain": _normalize_live_company(company)["domain"],
        "team_shape": company.get("team_shape", {}),
        "growth": {
            "headcount_6mo_pct": growth.get("headcount_6mo_pct", 0),
            "engineering_6mo_pct": growth.get("engineering_6mo_pct", 0),
            "sales_6mo_pct": growth.get("sales_6mo_pct", 0),
            "research_6mo_pct": growth.get("research_6mo_pct", 0),
            "product_6mo_pct": growth.get("product_6mo_pct", 0),
            "operations_6mo_pct": growth.get("operations_6mo_pct", 0),
        },
        "web_traffic_mom_pct": company.get("web_traffic", {}).get("mom_pct", 0),
        "headcount_total": headcount_total,
    }


def _normalize_live_job(job: Mapping[str, Any]) -> dict[str, Any]:
    details = job.get("job_details", {})
    company = job.get("company", {}).get("basic_info", {})
    location = job.get("location", {})
    title = job.get("title") or details.get("title", "")
    return {
        "company_domain": company.get("primary_domain", ""),
        "title": title,
        "location": location.get("raw") or location.get("country") or "",
        "department": _department_from_title(title),
    }


def _normalize_live_person(profile: Mapping[str, Any]) -> dict[str, Any]:
    basic = profile.get("basic_profile", {})
    experience = profile.get("experience", {})
    return {
        "company_domain": "",
        "author": basic.get("name", ""),
        "role": experience.get("current_title", ""),
        "text": basic.get("headline", ""),
    }


def _department_from_title(title: str) -> str:
    lowered = title.lower()
    if any(term in lowered for term in ("account executive", "sales", "sdr", "revops")):
        return "sales"
    if any(term in lowered for term in ("research", "scientist", "eval")):
        return "research"
    if "product" in lowered:
        return "product"
    if any(term in lowered for term in ("support", "success", "operations", "sre")):
        return "operations"
    return "engineering"


def _find_company(identifier: Mapping[str, Any]) -> dict[str, Any] | None:
    companies = all_fixture_data()["companies"]
    if identifier.get("crustdata_company_ids"):
        return _first_by(companies, "crustdata_company_id", identifier["crustdata_company_ids"][0])
    if identifier.get("domains"):
        return _first_by(companies, "domain", identifier["domains"][0])
    if identifier.get("names"):
        name = str(identifier["names"][0]).lower()
        return next(
            (company for company in companies if company["company_name"].lower() == name),
            None,
        )
    if identifier.get("company_id") is not None:
        return _first_by(companies, "crustdata_company_id", identifier["company_id"])
    if identifier.get("domain"):
        return _first_by(companies, "domain", identifier["domain"])
    if identifier.get("name"):
        name = str(identifier["name"]).lower()
        return next(
            (company for company in companies if company["company_name"].lower() == name),
            None,
        )
    return None


def _first_by(records: list[dict[str, Any]], field: str, expected: Any) -> dict[str, Any] | None:
    return next((record for record in records if record.get(field) == expected), None)


def _filter_companies(
    companies: list[dict[str, Any]], filters: Mapping[str, Any]
) -> list[dict[str, Any]]:
    query = str(filters.get("query", "")).lower()
    filtered = []
    for company in companies:
        if query and query not in _company_search_text(company):
            continue
        if filters.get("category") and company.get("category") != filters["category"]:
            continue
        if (
            filters.get("funding_stage")
            and company.get("funding_stage") != filters["funding_stage"]
        ):
            continue
        if filters.get("country") and company.get("country") != filters["country"]:
            continue
        if filters.get("headcount_min") is not None and company.get("headcount", 0) < int(
            filters["headcount_min"]
        ):
            continue
        if filters.get("headcount_max") is not None and company.get("headcount", 0) > int(
            filters["headcount_max"]
        ):
            continue
        filtered.append(dict(company))
    return filtered


def _filter_jobs(jobs: list[dict[str, Any]], filters: Mapping[str, Any]) -> list[dict[str, Any]]:
    company_domain = _company_domain_from_filters(filters)
    query = str(filters.get("query", "")).lower()
    filtered = []
    for job in jobs:
        if company_domain and job.get("company_domain") != company_domain:
            continue
        if query and query not in f"{job.get('title', '')} {job.get('department', '')}".lower():
            continue
        filtered.append(dict(job))
    return filtered


def _filter_people(
    people: list[dict[str, Any]], filters: Mapping[str, Any]
) -> list[dict[str, Any]]:
    company_domain = _company_domain_from_filters(filters)
    query = str(filters.get("query", "")).lower()
    filtered = []
    for person in people:
        if company_domain and person.get("company_domain") != company_domain:
            continue
        if query and query not in f"{person.get('author', '')} {person.get('text', '')}".lower():
            continue
        filtered.append(dict(person))
    return filtered


def _filter_web_mentions(
    mentions: list[dict[str, Any]], filters: Mapping[str, Any]
) -> list[dict[str, Any]]:
    company_domain = _company_domain_from_filters(filters)
    query = str(filters.get("query", "")).lower()
    filtered = []
    for mention in mentions:
        if company_domain and mention.get("company_domain") != company_domain:
            continue
        haystack = (
            f"{mention.get('title', '')} {mention.get('summary', '')} {mention.get('source', '')}"
        )
        if query and query not in haystack.lower():
            continue
        filtered.append(dict(mention))
    return filtered


def _company_domain_from_filters(filters: Mapping[str, Any]) -> str | None:
    if filters.get("company_domain"):
        return str(filters["company_domain"])
    if filters.get("domain"):
        return str(filters["domain"])
    if filters.get("company_id") is not None:
        company = _find_company({"company_id": filters["company_id"]})
        return str(company["domain"]) if company else None
    return None


def _company_search_text(company: Mapping[str, Any]) -> str:
    return " ".join(
        str(company.get(field, "")).lower()
        for field in ("company_name", "domain", "industry", "category", "description")
    )
