# File structure

## Repository map

```text
.
|-- .github/workflows/       GitHub Pages build and deployment
|-- devel/                   Maintainer setup, version, and changelog tools
|   `-- capture_table_review.sh  Refresh, build, and capture rendered tables
|-- department_checklists/   Ignored generated department-submission files
|-- docs/                    Repository documentation and working records
|-- launchers/               Thin maintainer command entry points
|-- overrides/               Material theme template overrides
|-- pipeline/                Calendar and syllabus processing code
|-- site_docs/               Public website and syllabus source authority
|-- tests/                   Fast, export E2E, and browser validation
|-- tools/                   Optional repository-analysis utilities
|-- all_test.sh              Complete local validation front door
|-- mkdocs.yml               Site, navigation, theme, and Markdown configuration
|-- package.json             Playwright audit dependencies and command
|-- pip_requirements*.txt    Python runtime and development dependencies
|-- Brewfile                 macOS document-rendering tools
`-- source_me.sh             Python 3.12 environment bootstrap
```

```text
launchers/
`-- sync_calendars.py        Refreshes dates, course schedules and points
```

## Public source tree

```text
site_docs/
|-- index.md                         Student homepage
|-- EXTRA_CREDIT_MOVIES.md           Global website-only approved movie catalog
|-- assets/
|   |-- fonts/                       Self-hosted text/icon fonts and licenses
|   |-- images/                      Protein logo, portraits, Schaumburg maps and entrance photo
|   |-- javascripts/accessibility.js Accessible table behavior
|   `-- stylesheets/                 Website and PDF presentation
|-- spring_2027/
|   |-- index.md                     Sole active-term overview
|   |-- biol_301_lecture/             BIOL 301-20A sources
|   |-- biol_301_lab/                 BIOL 301-20B sources
|   |-- bchm_355_lecture/             BCHM 355/455 sources
|   |-- bchm_356_lab/                 BCHM 356/456 sources
|   `-- shared/                      Current policies, instructor, dates, and services
|       `-- SCHAUMBURG.md             Spring website campus guide
|-- fall_2026/
|   |-- index.md                     Frozen archive overview
|   |-- biostats/                    BIOL 318/418 sources
|   |-- genetics/                    BIOL 351/451 sources
|   |-- biotech/                     BIOL 480 sources
|   `-- shared/
|       |-- IMPORTANT_DATES.md       Public wrapper for frozen Fall dates
|       |-- INSTRUCTOR_INFORMATION.md
|       |-- STUDENT_RESOURCES.md     Student-services overview
|       |-- student_services/        Task-focused student-service topics
|       |-- fragments/               Frozen term, contact, assessment, discussion, and lab content
|       |   `-- archive/              Tracked historical points and university dates
|       `-- policies/                Canonical Dr. Voss policy topics
|-- generated/                       Ignored points tables and university dates
`-- downloads/                       Ignored generated PDF and DOCX files
```

Each course directory contains an `index.md`, `COURSE_DETAILS.md`,
`COURSE_LEARNING_FRAMEWORK.md`, `ASSIGNMENTS_AND_GRADING.md`, `SCHEDULE.md`, a `syllabus.yml`
manifest, and `.meta.yml` website/PDF course-theme metadata. Courses that award discussion marks
also contain `DISCUSSION_MARKS.md`. Biotechnology additionally has
[site_docs/fall_2026/biotech/PROJECTS.md](../site_docs/fall_2026/biotech/PROJECTS.md) and
[site_docs/fall_2026/biotech/TALKING_POINTS.md](../site_docs/fall_2026/biotech/TALKING_POINTS.md)
for its course-specific project and presentation expectations.
The explicit registry in `pipeline/build_lib/terms.py` lists four Spring courses and three Fall
archive courses. Their seven manifests produce 14 unique PDF/DOCX downloads; BIOL 301 section
suffixes distinguish its lecture and lab filenames. Fall sources retain their public routes.
Course palette preferences and metadata edit locations are in [COURSE_COLORS.md](COURSE_COLORS.md).
The shared `INSTRUCTOR_INFORMATION.md` is linked from every course landing page and listed once in
each course manifest; instructor facts remain in its include-only fragments rather than in course
directories.

## Website template overrides

```text
overrides/
|-- main.html                    Course-specific color metadata
`-- partials/
    |-- copyright.html           Static footer new-tab description
    `-- social.html              Social links using the footer description
```

## Pipeline files

```text
pipeline/
|-- department_checklist_pdf.css        Print layout for generated rubric checklists
|-- build_department_checklists.py      Page-referenced department checklist generator
|-- build_site.py                       Production build front door
|-- build_syllabi.py                    Complete DOCX and PDF entry point
|-- check_links.py                      Live external-link audit with source locations
|-- mkdocs_hooks.py                     Website metadata, include, and link adapter loaded by MkDocs
|-- create_syllabus_reference_docx.py   Intentional DOCX style-asset generator
|-- syllabus_reference.docx             Tracked Pandoc reference document
|-- department_checklists.yml           Rubric evidence and course-specific doubts
|-- pandoc_filters/
|   |-- docx_image_layout.lua            Portable image metadata to native DOCX sizing
|   `-- docx_line_breaks.lua             Documented HTML breaks to native DOCX breaks
`-- build_lib/
    |-- terms.py                         Approved terms, courses, and sole active term
    |-- course_urls.py                   Short course paths and static redirects for shared links
    |-- calendar_sync.py                 Active Sheets refresh and archive comparison coordination
    |-- course_points.py                 Course totals, subtotals and student points tables
    |-- external_links.py                Static website external-link attributes
    |-- google_sheets.py                 Bounded, redirect-validated CSV exports
    |-- biostats_schedule.py             Biostatistics schedule parsing and rendering
    |-- biotech_schedule.py              BIOL 480 schedule parsing and rendering
    |-- genetics_schedule.py             Genetics schedule parsing and rendering
    |-- important_dates.py               University calendar parsing and rendering
    |-- markdown_includes.py             Shared include grammar and expansion engine
    |-- markdown_text.py                 Spreadsheet text normalization and Markdown escaping
    |-- syllabus_content.py              Source validation and Markdown composition
    |-- syllabus_model.py                Manifest model, loading, and path validation
    |-- syllabus_numbering.py            Section numbers and stable heading IDs
    |-- syllabus_rendering.py            DOCX/PDF rendering, checks, and publication
    `-- table_layouts.py                  Content-derived cross-format table sizing
```

[launchers/](../launchers/) holds thin maintainer command entry points. The calendar command adds
`pipeline/` to the Python import path and calls
[`pipeline/build_lib/calendar_sync.py`](../pipeline/build_lib/calendar_sync.py). Existing production
build front doors remain under `pipeline/`; their reusable implementation units live under
[`pipeline/build_lib/`](../pipeline/build_lib/).

## Test layout

- `tests/test_*.py` contains the fast pytest lane.
- [tests/e2e/e2e_syllabus_export.sh](../tests/e2e/e2e_syllabus_export.sh) runs the
  production-oriented export gate.
- [tests/e2e/e2e_include_parity.py](../tests/e2e/e2e_include_parity.py) runs that export gate and
  checks include content in the built website, DOCX, and PDF artifact corpora.
- `tests/playwright/syllabus_smoke.mjs` audits the built site in Chromium.
- `tests/playwright/helper_server.mjs` serves the local static build over HTTP.
- `tests/playwright/capture_readme_screenshots.mjs` captures documentation images from the built
  site.
- `tests/playwright/capture_table_review.mjs` captures every built table and records its calculated
  and rendered widths under ignored `output/table_review/`.
- `tools/calculate_table_widths.py` reports the shared width calculation directly from selected
  Markdown files or directories.

## Documentation layout

Durable reference documents use uppercase names directly under `docs/`. Active plans, audits,
reports, decisions, and workstreams use snake case under `docs/active_plans/`. Completed planning
artifacts move to `docs/archive/`.

The active documentation entry points are:

- [INSTALL.md](INSTALL.md) for clean-machine setup.
- [USAGE.md](USAGE.md) for authoring, building, and validation.
- [CODE_ARCHITECTURE.md](CODE_ARCHITECTURE.md) for component and data flow.
- [FILE_FORMATS.md](FILE_FORMATS.md) for manifest and source contracts.
- [GITHUB_PAGES_BUILD.md](GITHUB_PAGES_BUILD.md) for publication architecture.
- [BIOLOGY_MAJOR_COMPETENCIES.md](BIOLOGY_MAJOR_COMPETENCIES.md) for the six undergraduate Biology
  competency areas and the maintained Fall 2026 course mappings.
- [CSHP_LEADERSHIP_REFERENCE.md](CSHP_LEADERSHIP_REFERENCE.md) for the public-safe college
  leadership, advisor, and laboratory-contact roster used during syllabus review.
- [DBPS_FALL_2026_REFERENCE.md](DBPS_FALL_2026_REFERENCE.md) for the public-safe department chair
  update, contacts, Fall 2026 dates, and faculty procedures.

## Generated boundaries

The following paths are outputs, not editable sources:

- `site/` - complete MkDocs output uploaded to GitHub Pages.
- `site_docs/downloads/` - generated student PDF and DOCX files.
- `site_docs/generated/` - configured active-term synchronized dates and points fragments.
- `department_checklists/` - generated department-submission Markdown, DOCX, and PDF files.
- `output/` - optional local archives and other generated output.

The ignored top-level `raw/` directory is not a generated artifact or a source subtree. It may
hold local public or private internal reference material, but no tracked file may live there and it
is never read by the publication pipeline. Copy confirmed public facts into the tracked
`site_docs/` authority.
