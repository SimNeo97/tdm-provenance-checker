"""Streamlit interface. Start it with:  streamlit run app.py"""

import io
import logging
from pathlib import Path

import streamlit as st

from checker.classify import CONDITIONAL, NO_OBSTACLE, OBSTACLE
from checker.logging_setup import set_up_logging
from checker.manifest import parse_manifest
from checker.pipeline import assess_source
from checker.report import (
    DISCLAIMER,
    LIMITATIONS,
    describe_licence,
    describe_robots,
    describe_tdmrep,
    render_markdown,
)

DEFAULT_MANIFEST = Path("data/manifest.csv")
LEVELS = [NO_OBSTACLE, CONDITIONAL, OBSTACLE]
ICONS = {NO_OBSTACLE: "🟢", CONDITIONAL: "🟡", OBSTACLE: "🔴"}

st.set_page_config(page_title="TDM Provenance Checker", layout="wide")


@st.cache_resource
def start_logging():
    """Streamlit re-runs this file on every click; set up logging only once."""
    return set_up_logging()


start_logging()
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------- Sidebar
with st.sidebar:
    st.header("1. Manifest")
    uploaded = st.file_uploader("CSV file with the data sources", type="csv")
    st.caption(
        "Required columns: name, url, declared_licence. "
        "Optional: rightsholder, licence_url."
    )

    st.header("2. Checks")
    run_clicked = st.button("Run checks", type="primary", width="stretch")

    st.divider()
    st.subheader("What is checked")
    st.markdown(
        "- **Licence**: what the declared licence permits, restricts and requires\n"
        "- **robots.txt**: whether known AI crawlers are disallowed\n"
        "- **TDMRep**: whether a TDM reservation is declared"
    )

# ---------------------------------------------------------------- Header
st.title("TDM Provenance Checker")
st.caption(
    "Reads a manifest of data sources and reports what can be detected about "
    "their licence, machine-readable TDM reservations and provenance."
)
st.info(DISCLAIMER)

# ---------------------------------------------------------------- Manifest
if uploaded is not None:
    manifest_text = uploaded.getvalue().decode("utf-8-sig")
    manifest_name = uploaded.name
elif DEFAULT_MANIFEST.exists():
    manifest_text = DEFAULT_MANIFEST.read_text(encoding="utf-8-sig")
    manifest_name = f"{DEFAULT_MANIFEST} (default)"
else:
    st.warning("Upload a manifest in the sidebar to start.")
    st.stop()

try:
    sources = parse_manifest(io.StringIO(manifest_text))
except ValueError as error:
    st.error(f"The manifest could not be read: {error}")
    st.stop()

# Results belong to one manifest: forget them when the manifest changes.
if st.session_state.get("manifest_text") != manifest_text:
    st.session_state["manifest_text"] = manifest_text
    st.session_state.pop("results", None)

# ---------------------------------------------------------------- Run
if run_clicked:
    progress = st.progress(0.0, text="Starting checks...")
    results = []
    for number, source in enumerate(sources, start=1):
        progress.progress((number - 1) / len(sources), text=f"Checking {source.name}...")
        results.append(assess_source(source))
    progress.empty()
    st.session_state["results"] = results

results = st.session_state.get("results")

# ---------------------------------------------------------------- Before the run
if not results:
    st.subheader(f"Sources in the manifest ({len(sources)})")
    st.caption(f"File: {manifest_name}")
    st.dataframe(
        [
            {
                "Source": source.name,
                "URL": source.url,
                "Declared licence": source.declared_licence or "not declared",
                "Rightsholder": source.rightsholder or "not declared",
            }
            for source in sources
        ],
        column_config={"URL": st.column_config.LinkColumn("URL")},
        hide_index=True,
        width="stretch",
    )
    st.write("Press **Run checks** in the sidebar to check these sources.")
    st.stop()

# ---------------------------------------------------------------- Summary
st.subheader("Summary")
columns = st.columns(len(LEVELS))
for column, level in zip(columns, LEVELS):
    count = sum(1 for result in results if result.assessment.level == level)
    column.metric(f"{ICONS[level]} {level}", count)

flagged = [result for result in results if result.assessment.flags]
if flagged:
    st.warning(
        f"{len(flagged)} source(s) need a human decision: "
        + ", ".join(result.source.name for result in flagged)
    )

st.dataframe(
    [
        {
            "Source": result.source.name,
            "Level": f"{ICONS[result.assessment.level]} {result.assessment.level}",
            "Licence": describe_licence(result),
            "robots.txt": describe_robots(result),
            "TDMRep": describe_tdmrep(result),
            "Flags": ", ".join(result.assessment.flags),
        }
        for result in results
    ],
    hide_index=True,
    width="stretch",
)

# ---------------------------------------------------------------- Per source
st.subheader("Per source")
chosen_levels = st.multiselect("Show levels", LEVELS, default=LEVELS)

for result in results:
    level = result.assessment.level
    if level not in chosen_levels:
        continue
    with st.container(border=True):
        st.markdown(f"#### {ICONS[level]} {result.source.name}")
        # The level is always shown next to its reasons, never as a colour alone.
        st.markdown(f"**{level}**")
        st.caption(
            f"{result.source.url} · Rightsholder: "
            f"{result.source.rightsholder or 'not declared'}"
        )

        for flag in result.assessment.flags:
            st.warning(flag)

        licence_column, robots_column, tdmrep_column = st.columns(3)
        licence_column.markdown("**Licence**")
        licence_column.write(describe_licence(result))
        if result.source.licence_url:
            licence_column.caption(f"Found at: {result.source.licence_url}")
        robots_column.markdown("**robots.txt**")
        robots_column.write(describe_robots(result))
        tdmrep_column.markdown("**TDMRep**")
        tdmrep_column.write(describe_tdmrep(result))

        st.markdown("**Why this level**")
        for reason in result.assessment.reasons:
            st.markdown(f"- {reason}")

# ---------------------------------------------------------------- Limits and export
with st.expander("What this tool does not verify", expanded=True):
    for item in LIMITATIONS:
        st.markdown(f"- {item}")

st.download_button(
    "Download report (Markdown)",
    data=render_markdown(results),
    file_name="tdm_provenance_report.md",
    mime="text/markdown",
)