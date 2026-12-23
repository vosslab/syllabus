# Usage

Maintain the active Spring 2027 syllabus sources, then regenerate the student website and complete
PDF and DOCX documents. Students use the published site; these commands are for maintainers.

## Source ownership and lifecycle

`site_docs/spring_2027/` is the sole active course authority. Its course directories are
`biol_301_lecture/`, `biol_301_lab/`, `bchm_355_lecture/`, and `bchm_356_lab/`. Edit each
course's Markdown, `syllabus.yml`, and `.meta.yml`; edit current shared policies, dates,
instructor information, and student resources under `site_docs/spring_2027/shared/`.

`site_docs/fall_2026/` is a frozen public archive preserving its finalized public routes. The
already retired Genetics and Biotechnology `DISCUSSION_MARKS.md` pages remain absent: the
`no_discussion` rule in [HUMAN_GUIDANCE.md](HUMAN_GUIDANCE.md) omits those pages entirely.
Its schedules remain tracked Markdown; its former generated date and points snippets are tracked
historical text in `site_docs/fall_2026/shared/fragments/archive/`. Normal builds do not read Fall
worksheets.

`pipeline/build_lib/terms.py` registers approved terms and course
directories and selects exactly one active term. Register a new course there, create its manifest
and public pages, and add navigation and download links. Creating a directory alone does not
register a course. All seven registered manifests are built together: three Fall archive courses
and four Spring courses produce seven PDF/DOCX pairs, or 14 unique downloads. Fall filenames are
preserved; BIOL 301-20A and BIOL 301-20B produce distinct filenames.

Migrate the instructor's existing Drive syllabi without changing course substance. Instructor
provided Banner facts govern logistics; points sources govern graded work when schedule and
points disagree. Spring 2024 PDFs are references, not current deadlines. Preliminary editions may
mark unresolved grading and date details instead of inventing them. Track migration and review
status in [spring_2027_rollover.md](active_plans/active/spring_2027_rollover.md).

The global [site_docs/EXTRA_CREDIT_MOVIES.md](../site_docs/EXTRA_CREDIT_MOVIES.md) is the approved
website-only exception; omit it from complete-document manifests. Keep public sources and
published outputs public-only. Ignored `raw/` may hold private internal references; private course
delivery belongs in Blackboard.

`site/`, `site_docs/downloads/`, `site_docs/generated/`, `department_checklists/`, and `output/`
are generated output. Regenerate them rather than editing them as content sources. See
[FILE_FORMATS.md](FILE_FORMATS.md) for manifest, table, and restricted include contracts.

## Edit content

- Edit course-specific details and assignment instructions in that course's folder.
- Edit a shared policy once under `shared/policies/`; do not copy it into course folders.
- Edit shared instructor facts in `shared/fragments/INSTRUCTOR_CONTACT_DETAILS.md`. Edit the
  student-services route list in `shared/STUDENT_RESOURCES.md` and service details in the matching
  `shared/student_services/` topic page.
- Edit assessment choices, discussion mode and lab status in each course's `syllabus.yml`.
- Until Spring course worksheets are configured, edit confirmed grading and preliminary schedules
  in course Markdown. Once configured, edit assignment names and scores in the points sheet and
  dates and topics in the schedule. Points govern graded work when the two disagree. Keep student
  data in Blackboard.

## Refresh Google Sheets

The default refresh selects the active term's configured sources. Spring currently has the
university calendar (`gid=1090334076`); no Spring course points or schedule worksheets are
registered yet. Course schedules and grading prose remain preliminary Markdown until those
sources are confirmed. Keep Fall worksheet IDs separate from Spring.

```bash
source source_me.sh && python3 launchers/sync_calendars.py
```

Use `--calendar university` to select only university dates. Spring course selectors and
`--calendar points` report an error until their sources are registered. The importer reads public
worksheets, validates all selected exports before replacing snapshots, and never writes to Google.
The active calendar fragment is `site_docs/generated/SPRING_2027_IMPORTANT_DATES.md`.

To compare the old Fall worksheets with frozen content, explicitly select the archive term:

```bash
source source_me.sh && python3 launchers/sync_calendars.py --term fall_2026
```

This comparison writes only under `output/calendar_comparison/fall_2026/`. It does not update
frozen Fall sources or public generated fragments. With this explicit term, `--calendar points`
selects three points tables, `--calendar university` selects the Fall calendar (`gid=910731999`),
and `--calendar biostats`, `--calendar genetics`, or `--calendar biotech` selects one schedule and
points pair. Archive comparisons are outside the production build.

## Build and preview

Run the production front door to refresh configured Spring sources, generate all registered
downloads, and build the strict static site:

```bash
source source_me.sh
python3 pipeline/build_site.py
```

To preview the generated pages, start a local server, open the address it prints and press
`Ctrl-C` when finished.

```bash
source source_me.sh && python3 -m http.server --bind 127.0.0.1 --directory site
```

To rebuild all registered PDF and DOCX outputs from current Markdown and generated fragments, run:

```bash
source source_me.sh
python3 pipeline/build_syllabi.py
```

Add `--archive` to also create one ZIP file per term under `output/archive/`.

## Review tables and checklists

Inspect the shared table-width calculation without writing outputs:

```bash
source source_me.sh
python3 tools/calculate_table_widths.py
```

Pass Markdown files or directories to narrow the report, or add `--json` for machine-readable
output. Capture every rendered table after a production build with:

```bash
./devel/capture_table_review.sh
```

Open `output/table_review/index.html` for desktop/mobile, light/dark screenshots and calculated
width evidence. The capture prints each captured page's route and table count. Before generating
DOCX, PDF, or website output, the wrapper refreshes configured active-term Google Sheets sources.
Review Spring pages and frozen Fall tables before publishing. To refresh and build without taking
screenshots, run `source source_me.sh && python3 pipeline/build_site.py`. If Chromium is missing,
run `./devel/setup_playwright.sh` from the repository root, then retry the capture.

Generate department-review checklists from the tracked rubric source:

```bash
source source_me.sh
python3 pipeline/build_department_checklists.py
```

The generated Markdown, DOCX, and tagged PDF files belong under repository-root
`department_checklists/`. The command refreshes configured active-term sheets and rebuilds
registered syllabus PDFs. It produces one Markdown/DOCX/PDF checklist set for each of the four
active Spring courses, keeping unresolved draft requirements open for review. It uses syllabus
destinations for references such as `Syllabus p. 8 - Coursework and grades` in the separate
checklist files. Checklist PDFs embed Atkinson Hyperlegible Next; DOCX files use the Arial-based
syllabus reference document and do not embed fonts. No web link is required. Edit
`pipeline/department_checklists.yml`, not the generated outputs. Each successful build replaces the
complete managed Markdown, DOCX, and PDF set, removing legacy checklist files left by earlier names
or course configurations.

## Validate

Run all local validation lanes before publishing a significant change:

```bash
./all_test.sh
```
It runs fast offline pytest, export and include-parity E2E checks, a strict production build, and
Playwright. For focused diagnosis, use one of these commands:

```bash
source source_me.sh && python3 -m pytest tests/
source source_me.sh && python3 tests/e2e/e2e_include_parity.py
source source_me.sh && python3 pipeline/build_site.py
npm run test:playwright
```

Check public external links as a separate live maintainer task:

```bash
source source_me.sh
python3 pipeline/check_links.py
```

It defaults to `site_docs/`; pass Markdown paths or directories to narrow its scope. Use
`--timeout` and `--workers` only when the checked network workload needs adjustment.
