from __future__ import annotations

from fastmcp import FastMCP

from pulse import tools

mcp = FastMCP(
    "Pulse",
    instructions=(
        "Pulse provides cohort-level company intelligence on top of Crustdata-style "
        "company, jobs, people, and web evidence. Use these tools to gather compact "
        "signals, then synthesize the final answer in the MCP client."
    ),
)


def register_tools(app: FastMCP = mcp) -> FastMCP:
    app.tool(
        name="get_cohort",
        description=(
            "Find a company cohort by category, funding stage, country, headcount range, "
            "and limit. Returns normalized company summaries and mock/live mode metadata."
        ),
    )(tools.get_cohort)
    app.tool(
        name="get_company_snapshot",
        description=(
            "Normalize one company into a stable snapshot with team shape, growth, open jobs, "
            "people posts, web mentions, and compact evidence."
        ),
    )(tools.get_company_snapshot)
    app.tool(
        name="compare_cohort_jobs",
        description=(
            "Compare open roles across companies and return functional hiring counts, ratios, "
            "phase hints, and notable job titles."
        ),
    )(tools.compare_cohort_jobs)
    app.tool(
        name="classify_company_phase",
        description=(
            "Classify a company as research building, product building, GTM expansion, "
            "enterprise expansion, operationalizing, international expansion, or unclear."
        ),
    )(tools.classify_company_phase)
    app.tool(
        name="generate_company_brief",
        description=(
            "Generate a structured organizational intelligence brief for one company with "
            "phase evidence, gap analysis, trajectory, entry point, confidence, and evidence."
        ),
    )(tools.generate_company_brief)
    app.tool(
        name="generate_cohort_brief",
        description=(
            "Generate a cohort-level brief with phase distribution, top phase shifts, "
            "interesting companies, and cross-company pattern."
        ),
    )(tools.generate_cohort_brief)
    app.tool(
        name="export_brief",
        description=(
            "Render a company or cohort brief as Markdown or JSON. Optionally write the "
            "rendered artifact to an output path."
        ),
    )(tools.export_brief)
    return app


register_tools()


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
