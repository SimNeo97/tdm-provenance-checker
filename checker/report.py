"""Turn the results into a report a person can read."""

from datetime import datetime

from checker.pipeline import SourceResult

# This text closes every report, whatever the results are.
LIMITATIONS = [
    "It detects signals; it does not decide whether a signal satisfies "
    "Article 4(3) of Directive (EU) 2019/790 or Article 21B of Law 2121/1993.",
    "It does not read reservations written in natural language "
    "(terms of use, notices on the page).",
    "It takes the declared licence and rightsholder from the manifest as given; "
    "it does not verify who the rightsholder really is.",
    "It does not examine personal data: a result for copyright says nothing "
    "about lawfulness under the GDPR.",
    "It does not examine lawful access, contractual terms, or law outside the EU.",
]

DISCLAIMER = (
    "This report is a documentation aid for a human reviewer. "
    "It is not legal advice. 'No obstacle detected' does not mean 'permitted'."
)


def describe_robots(result: SourceResult) -> str:
    """One line on what the robots.txt check found."""
    robots = result.robots
    if robots.status == "not_found":
        return "The site has no robots.txt."
    if robots.status == "error":
        return f"Could not be checked ({robots.detail})."
    if not robots.disallowed:
        return "None of the AI crawlers checked is disallowed."
    if robots.all_crawlers_disallowed:
        return "All crawlers are disallowed for this address."
    return "Disallowed AI crawlers: " + ", ".join(robots.disallowed) + "."


def describe_tdmrep(result: SourceResult) -> str:
    """One line on what the TDMRep check found."""
    tdmrep = result.tdmrep
    if tdmrep.status == "reserved":
        line = f"Reservation declared ({tdmrep.channel})."
    elif tdmrep.status == "not_reserved":
        line = f"The site declares no reservation ({tdmrep.channel})."
    elif tdmrep.status == "error":
        line = "Could not be checked."
    else:
        line = "No TDMRep declaration found."
    if tdmrep.unchecked and tdmrep.status != "error":
        line += " Not checked: " + "; ".join(tdmrep.unchecked) + "."
    return line


def describe_licence(result: SourceResult) -> str:
    """One line on what the licence check found."""
    licence = result.licence
    if licence.status_licence == "missing":
        return "Not declared."
    if licence.status_licence == "unrecognised":
        return f"'{licence.declared_licence}' (not recognised)."
    return f"{licence.licence_info.label} (declared as '{licence.declared_licence}')."


def render_markdown(results: list[SourceResult]) -> str:
    """Build the full report as Markdown text."""
    lines = [
        "# TDM Provenance Checker: report",
        "",
        f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}  ",
        f"Sources checked: {len(results)}",
        "",
        "## Summary",
        "",
        "| Source | Level |",
        "|---|---|",
    ]
    for result in results:
        lines.append(f"| {result.source.name} | {result.assessment.level} |")

    for result in results:
        source = result.source
        lines += [
            "",
            f"## {source.name}",
            "",
            f"**Level: {result.assessment.level}**",
            "",
            f"- URL: {source.url}",
            f"- Declared licence: {describe_licence(result)}",
            f"- Rightsholder: {source.rightsholder or 'not declared'}",
        ]
        if source.licence_url:
            lines.append(f"- Licence found at: {source.licence_url}")
        lines += [
            f"- robots.txt: {describe_robots(result)}",
            f"- TDMRep: {describe_tdmrep(result)}",
        ]
        if result.assessment.flags:
            lines.append("- Flags: " + ", ".join(result.assessment.flags))
        lines += ["", "Reasons:", ""]
        lines += [f"- {reason}" for reason in result.assessment.reasons]

    lines += ["", "## What this tool does not verify", ""]
    lines += [f"- {item}" for item in LIMITATIONS]
    lines += ["", DISCLAIMER, ""]
    return "\n".join(lines)