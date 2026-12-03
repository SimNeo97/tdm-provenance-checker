# tdm-provenance-checker
Checks licences, TDM opt-outs and provenance of AI training data sources

TDM Provenance Checker

A small tool that reads a manifest of data sources and reports, for each one, what can be detected about its licence, its machine-readable text-and-data-mining (TDM) rights reservations, and its provenance documentation, before the source is used to train an AI model.

The tool reports what it detected. It does not say that a use is lawful. Its best result is "no obstacle detected", never "permitted".

Course project for Legal, Ethical and Policy Issues in Data Science (MSc in Data Science, Athens University of Economics and Business), prototype track. It is accompanied by a reflective essay on what can be automated in copyright compliance and what must remain human judgement.

Status

Work in progress. The base version comes first; the items marked "bonus" are added only if time allows.

[ ] Manifest loader and validation
[ ] Licence check
[ ] robots.txt check for AI crawlers
[ ] TDMRep check
[ ] Provenance completeness check
[ ] Three-level classification and per-source report
[ ] Streamlit interface
[ ] Tests
[ ] Bonus: draft export of a training-data summary (AI Act, Article 53(1)(d) template)
Why this exists

Under Article 4 of Directive (EU) 2019/790 (DSM Directive), text and data mining of lawfully accessible works is allowed unless the rightsholder has expressly reserved that use "in an appropriate manner, such as machine-readable means" (Article 4(3)). Greek law transposes this in Articles 21A–21B of Law 2121/1993. Article 53(1)(c) of Regulation (EU) 2024/1689 (AI Act) requires providers of general-purpose AI models to have a policy to identify and respect such reservations, and Article 53(1)(d) requires a public summary of training content.

In practice, someone assembling a training dataset has to answer three questions per source: what licence applies, whether the rightsholder has opted out, and whether the origin of the data is documented. This tool automates the part of those questions that a machine can answer, and is explicit about the part it cannot.

Scope
Input

A CSV manifest with one row per data source:

Column	Required	Description
name	yes	Human-readable name of the source
url	yes	URL of the source
declared_licence	yes (may be empty)	Licence as declared by whoever compiled the manifest, e.g. CC-BY-4.0
rightsholder	no	Declared rightsholder

Example (data/manifest_example.csv):

csv
name,url,declared_licence,rightsholder
Example encyclopedia,https://example.org,CC-BY-SA-4.0,Example Foundation
Example news site,https://news.example.com,All rights reserved,Example Media
Example blog,https://blog.example.net,,
Checks

1. Licence. The declared licence is matched against a lookup table of known licences (Creative Commons family, CC0, public domain, "all rights reserved"). For each recognised licence the tool records whether it allows commercial use and derivatives, and whether it requires attribution. Unrecognised or empty licences are flagged.

2. Machine-readable rights reservation. Two independent signals:

robots.txt (IETF RFC 9309): whether the site disallows known AI crawlers (e.g. GPTBot, CCBot, ClaudeBot, Google-Extended) for the source's path. The report states this as "crawler X is disallowed". A robots.txt rule blocks a crawler, not a purpose, so the tool does not translate it into "training is prohibited".
TDMRep (W3C TDM Reservation Protocol): whether a reservation is declared through /.well-known/tdmrep.json, the tdm-reservation HTTP header, or the tdm-reservation HTML meta tag, and whether a tdm-policy URL is given.

3. Provenance completeness. Missing licence, missing rightsholder, or an unreachable URL are flagged as incomplete documentation.

Licence and reservation together. When a source carries a licence that already permits reproduction (for example CC BY) but the site also declares a reservation, the tool raises a dedicated flag. In that case the use would rely on the licence rather than on the Article 4 exception, so the open question is whether a site-level reservation can restrict a licence already granted. The tool surfaces the situation and leaves the answer to a human.

Output

A per-source report with one of three levels and the reasons behind it:

Level	Meaning	Typical triggers
No obstacle detected	None of the checks found a barrier	Permissive licence, no reservation signal, documentation complete
Conditional use	Use may be possible subject to conditions a human must assess	Attribution or share-alike required, non-commercial clause, licence present together with a reservation
Obstacle detected or incomplete documentation	A barrier or a documentation gap was found	All rights reserved, AI crawlers disallowed, TDMRep reservation, missing licence, unreachable source

Every report ends with the same statement of limits (see below).

What the tool does not verify
Legal sufficiency of a reservation. It detects signals; it does not decide whether a given signal satisfies Article 4(3) of the DSM Directive or Article 21B of Law 2121/1993. There is no single agreed standard for "appropriate machine-readable means"; the IETF AI Preferences (aipref) working group is still developing a shared vocabulary for expressing such preferences.
Reservations in other forms. Opt-outs written in natural language (terms of use, notices on the page) are not read.
Who the rightsholder really is. The declared licence and rightsholder are taken from the manifest as given.
Personal data. A "no obstacle detected" result for copyright says nothing about lawfulness under the GDPR.
Lawful access, contractual terms, and law outside the EU.

The output is a documentation aid for a human reviewer. It is not legal advice.

Implementation

Python 3.11+, with Streamlit for the interface and pytest for tests.

tdm-provenance-checker/
├── README.md
├── LICENSE
├── requirements.txt
├── .gitignore
├── app.py                      # Streamlit interface
├── data/
│   └── manifest_example.csv
├── src/
│   └── checker/
│       ├── __init__.py
│       ├── manifest.py         # load and validate the CSV
│       ├── licences.py         # licence lookup table and matching
│       ├── robots.py           # robots.txt check for AI crawlers
│       ├── tdmrep.py           # TDMRep check (well-known file, header, meta tag)
│       ├── classify.py         # combine findings into one of three levels
│       └── report.py           # per-source report and export
└── tests/
    ├── test_licences.py
    ├── test_robots.py
    ├── test_tdmrep.py
    └── test_classify.py

Design choices:

Each check is a separate module that returns findings, not verdicts. Only classify.py turns findings into a level, so the decision rules are in one place and can be read and tested on their own.
The licence table is data, not logic. Adding a licence means adding a row.
Network checks fail visibly. If robots.txt or the TDMRep file cannot be fetched, the report says "could not be checked" rather than treating the absence of a signal as the absence of a reservation.
Tests use saved fixtures (sample robots.txt and tdmrep.json files), so they run without network access.
Getting started
bash
git clone https://github.com/SimNeo97/tdm-provenance-checker.git
cd tdm-provenance-checker

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py

Upload a manifest (or use data/manifest_example.csv) and read the report.

Run the tests:

bash
pytest
Legal and technical references
Directive (EU) 2019/790 on copyright in the Digital Single Market, Articles 3–4
Greek Law 2121/1993, Articles 21A–21B
Regulation (EU) 2024/1689 (AI Act), Article 53(1)(c)–(d), Recitals 105–106
IETF RFC 9309, Robots Exclusion Protocol
W3C Community Group, TDM Reservation Protocol (TDMRep)
Creative Commons licence deeds and legal code

The full bibliography, including case law and literature, is in the reflective essay.

AI collaboration

This project was developed with the help of an AI coding assistant. The AI Collaboration Statement appended to the essay describes what was generated, what was reviewed, and what was changed by hand.

Licence

Code released under the MIT Licence. See LICENSE.