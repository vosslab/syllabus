# Syllabus

An accessibility-focused publishing system that gives biology students a navigable course website
and complete PDF and DOCX syllabi from the same public course sources.

## Open the live syllabi

**[Open the course syllabi on GitHub Pages](https://vosslab.github.io/syllabus/)**

Students can use the public site without installing anything. The current build contains
Spring 2027 syllabi for Cellular and Molecular Biology lecture and lab, Biochemistry,
and Experimental Methods in Biochemistry and Biotechnology. It includes shared dates, policies,
resources, syllabus downloads, and the three Fall 2026 courses in a frozen public archive.

The screenshots below show the Fall 2026 archive interface.

<!-- screenshots:begin (managed by screenshot-docs) -->
![Fall 2026 syllabus homepage showing three biology course routes and student resource navigation](docs/screenshots/fall_2026_home_light.png)
![General Genetics course page in dark theme showing the Find what you need navigation cards](docs/screenshots/general_genetics_dark.png)
![Biotechnology project expectations page showing the project purpose, collaboration, and deliverables](docs/screenshots/biotech_project_expectations.png)
<!-- screenshots:end -->

## Find the next thing you need

The website is the practical front door for the semester; the complete documents remain available
when you need an offline or archival copy.

| If you need to... | Use the public site to... |
| --- | --- |
| Start a course | Open its concise landing page and use the "Find what you need" links. |
| Check a deadline | Open **Important dates and deadlines** from the Spring 2027 navigation. |
| Understand a policy or find support | Use the shared course-policy and student-services pages. |
| Save or print the full syllabus | Download the complete PDF or DOCX from your course page. |

The four current course routes share one Spring policy and resource set. The frozen Fall archive
retains its own historical policies and course pages.

## One source, three student-ready forms

Students should not need to navigate a 30-page document to find one deadline or policy. This
project keeps web pages short and task-oriented while preserving a complete downloadable syllabus.
Shared policy topics and resources stay independently editable and are assembled once during each
build. Repeated context such as office hours is embedded from one canonical Markdown fragment.

```text
course Markdown + shared policies + student resources + Google Sheets
  |-- MkDocs Material --------------------> navigable static website
  |-- Pandoc + reference document --------> complete DOCX
  `-- Python-Markdown + WeasyPrint -------> complete tagged PDF
```

- [Refresh configured Google Sheets sources](docs/USAGE.md#refresh-google-sheets). Spring currently
  uses the university calendar; course worksheets await confirmation. Course directions, learning
  frameworks, schedules, and policies live in Markdown.
- Course-specific colors provide a restrained website and PDF identity; DOCX remains neutral.
- Atkinson Hyperlegible Next is self-hosted for predictable, readable website typography.
- Credential scanning rejects common meeting links, passcodes, and private invitations.
- The [Spring review list](docs/active_plans/audits/spring_2027_syllabus_gaps.md) tracks open
  decisions outside the student-facing syllabi.

## Build the student-ready site

Students can begin at the live site above. The following is the primary maintainer path for editing
the public Spring 2027 source, producing all downloadable syllabi, and building the strict static
site. It uses macOS, Homebrew, and Python 3.12:

```bash
brew bundle
source source_me.sh && python3 -m pip install -r pip_requirements.txt -r pip_requirements-dev.txt
source source_me.sh && python3 pipeline/build_site.py
```

The build refreshes the Spring university calendar and builds every registered syllabus: four
Spring courses plus three frozen Fall archive courses, yielding seven PDF/DOCX pairs and 14
unique downloads. It writes `site/index.html` and documents under `site_docs/downloads/`. To preview
the result locally, run the following command.

```bash
source source_me.sh && python3 -m http.server --bind 127.0.0.1 --directory site
```

Open the address printed by the server. Press `Ctrl-C` when finished. See
[docs/INSTALL.md](docs/INSTALL.md) for system dependencies, optional browser-audit setup, and the
document-rendering stack.

## Authoring a course

Public content is organized by term. Each course owns its short student pages and a manifest that
defines the complete-document order; term-wide pages live together under `shared/`:

```text
site_docs/spring_2027/
|-- index.md
|-- biol_301_lecture/
|-- biol_301_lab/
|-- bchm_355_lecture/
|-- bchm_356_lab/
|-- shared/
|   |-- IMPORTANT_DATES.md
|   |-- INSTRUCTOR_INFORMATION.md
|   |-- STUDENT_RESOURCES.md          Student-services overview
|   |-- student_services/             Task-focused service pages
|   |-- fragments/
|   |   |-- assessments/             Assessment sections and selected policy topics
|   |   |-- discussions/             Three course-selected discussion modes
|   |   |-- labs/                    Manifest-selected lab attendance policy
|   |   |-- INSTRUCTOR_CONTACT_DETAILS.md
|   |   |-- ROOSEVELT_LEARNING_GOALS.md
|   |   `-- TERM_COURSES.md
|   `-- policies/
|       |-- index.md
|       |-- ACADEMIC_INTEGRITY.md
|       |-- ASSESSMENT.md
|       |-- EXTRA_CREDIT.md
|       `-- ...
`-- ...
```

Each course `syllabus.yml` selects its assessment categories, one discussion mode, and whether the
syllabus includes Dr. Voss's lab attendance policy. See
[docs/FILE_FORMATS.md](docs/FILE_FORMATS.md) for the exact manifest contract.

The website-only approved movie catalog lives at
[site_docs/EXTRA_CREDIT_MOVIES.md](site_docs/EXTRA_CREDIT_MOVIES.md), outside the term tree and
complete-document manifests.

For Spring 2027, `site_docs/spring_2027/` is the only live course-content authority. Add new course
pages directly there, using the listed file structure and a current course as a structural guide.
Shared policies stay in the term's `shared/policies/` branch rather than being copied into courses
or a parallel template tree. The global movie catalog is the deliberate website-only exception.
Public shared pages remain directly navigable; include-only Markdown lives under
`shared/fragments/`. The website, PDF files, and DOCX files are generated views of this Markdown
and must not be edited as content sources or committed as substitutes for it.

The registry in `pipeline/build_lib/terms.py` selects Spring as the sole active term and lists
courses whose downloads are built. Fall pages, schedules, and frozen date/points fragments retain
their existing public routes. Normal builds do not read Fall worksheets. See
[docs/USAGE.md](docs/USAGE.md) for authoring, preview, validation, and archive comparisons.

## Verification

Run every local validation lane with one command:

```bash
./all_test.sh
```

The runner prints a banner for each phase and stops at the first failure. It runs fast pytest, the
production-oriented export E2E and strict site build, then the Pages production builder and
Playwright. Both build paths refresh configured active-term worksheets. When investigating a failure,
run the affected step separately.

```bash
source source_me.sh
python3 -m pytest tests/
python3 tests/e2e/e2e_include_parity.py
python3 pipeline/build_site.py
npm run test:playwright
```

Accessibility findings guide improvement but do not claim legal or PDF/UA compliance.

## Status and validation

Spring 2027 is the active public course authority. [VERSION](VERSION) identifies the current
rolling publication series. Local validation checks source behavior, document exports, the strict
site build, and the Pages build in a browser. The GitHub Pages workflow handles deployment.
See [docs/NEWS.md](docs/NEWS.md) for the current build summary and
[docs/RELEASE_HISTORY.md](docs/RELEASE_HISTORY.md) for repository milestones.

## Documentation

- [docs/index.md](docs/index.md) - maintainer guide for term rollover, campus guide updates, and
  export troubleshooting.
- [docs/INSTALL.md](docs/INSTALL.md) - system tools, Python dependencies, fonts, and audit setup.
- [docs/USAGE.md](docs/USAGE.md) - course authoring, generation, validation, and source ownership.
- [docs/CODE_ARCHITECTURE.md](docs/CODE_ARCHITECTURE.md) - source, rendering, validation, and
  deployment flow.
- [docs/FILE_STRUCTURE.md](docs/FILE_STRUCTURE.md) - repository map and generated boundaries.
- [docs/FILE_FORMATS.md](docs/FILE_FORMATS.md) - syllabus manifest and Markdown include contracts.
- [docs/GITHUB_PAGES_BUILD.md](docs/GITHUB_PAGES_BUILD.md) - artifact-build and deployment boundary,
  local-only semantic tests, and deployment failure triage.
- [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md) - focused recovery steps for build, export,
  browser, links, and Pages publication failures.
- [docs/HCI_BRIEF.md](docs/HCI_BRIEF.md) - student navigation and accessibility design rationale.
- [docs/RELATED_PROJECTS.md](docs/RELATED_PROJECTS.md) - direct publishing, document, deployment,
  and validation foundations.
- [docs/active_plans/reports/fall_2026_content_review.md](docs/active_plans/reports/fall_2026_content_review.md)
  - non-blocking editorial refinement checklist.
- [docs/CHANGELOG.md](docs/CHANGELOG.md) - implementation decisions, failures, and verification
  evidence.

## License

Course materials are available under the
[Creative Commons Attribution 4.0 International license](LICENSE.CC-BY-4.0).
Repository software is available under the
[GNU Lesser General Public License 3.0](LICENSE.LGPL-3.0).
