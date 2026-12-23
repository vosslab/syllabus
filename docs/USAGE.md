# Usage

Maintain the active Spring 2027 syllabus sources, then regenerate the student website and complete
PDF and DOCX documents. Students use the published site; these commands are for maintainers.

## Share links in slides

Use the Spring 2027 prefix `https://vosslab.github.io/syllabus/sp27/`. These schedule links
also work as course links when you remove the final `schedule/`.

- BIOL 301-20A lecture uses `https://vosslab.github.io/syllabus/sp27/301/schedule/`.
- BIOL 301-20B lab uses `https://vosslab.github.io/syllabus/sp27/301lab/schedule/`.
- BCHM 355/455 uses `https://vosslab.github.io/syllabus/sp27/biochem/schedule/`.
- BCHM 356/456 uses `https://vosslab.github.io/syllabus/sp27/bchm_lab/schedule/`.

Replace `schedule/` with `grades/` for coursework and grades, `info/` for course information,
or `goals/` for objectives, outcomes and goals. To jump to a unit, copy its heading link,
such as `https://vosslab.github.io/syllabus/sp27/301/schedule/#unit-2`.

Shared links use `dates/`, `policies/`, `instructor/`, `campus/` or `help/` directly after
`sp27/`. For example, use `https://vosslab.github.io/syllabus/sp27/policies/`.

Keep using relative Markdown links in the source. MkDocs derives the prefix from each
registered semester and redirects the original course addresses. Add new course directory
names to [course_urls.py](../pipeline/build_lib/course_urls.py) when registering a term.
The Fall 2026 archive keeps its original URLs.

For example, registering Fall 2027 with the existing Fall course directories would produce
these schedule links. These examples are for planning future slides.

- BIOL 351/451 lecture (`genetics`) uses `https://vosslab.github.io/syllabus/fa27/genetics/schedule/`.
- BIOL 318/418 (`biostats`) uses `https://vosslab.github.io/syllabus/fa27/biostats/schedule/`.
- BIOL 480 (`biotech`) uses `https://vosslab.github.io/syllabus/fa27/480/schedule/`.
  Its projects and talking points pages use `projects/` and `talking-points/` when present.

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

The global [site_docs/EXTRA_CREDIT_MOVIES.md](../site_docs/EXTRA_CREDIT_MOVIES.md) is the approved
website-only exception; omit it from complete-document manifests. Keep public sources and
published outputs public-only. Ignored `raw/` may hold private internal references; private course
delivery belongs in Blackboard.

`site/`, `site_docs/downloads/`, `site_docs/generated/`, `department_checklists/`, and `output/`
are generated output. Regenerate them rather than editing them as content sources. See
[FILE_FORMATS.md](FILE_FORMATS.md) for manifest, table, and restricted include contracts.

## Roll a term forward

1. Create the new term's public pages and manifests. Carry forward the instructor's course
   substance from the existing syllabi. Preserve the instructor's original assignment names from
   the course materials, such as Shark Tank Assignment, even before a points sheet is available.
   Review shared policies and services against the latest applicable term guidance before reusing
   them.
2. Use current Banner logistics and apply the instructor's confirmed updates when they supersede
   earlier syllabus wording or Banner delivery notes. Confirm current dates and use the points
   source for graded work, scores and exact assignment labels when it differs from the schedule.
   Track open decisions in the instructor's review list. Keep publication status labels out
   of course pages and downloads. For Spring 2027, the instructor
   confirmed that all lectures, labs, quizzes and exams take place in person and that Zoom is only
   for office hours. This update supersedes the earlier Banner Zoom note for the Tuesday BIOL 301
   lecture, which meets in SCH 612.
3. Add the term and its course directories in `pipeline/build_lib/terms.py`, select it as the sole
   active term, and update navigation and download links. Opt the new term into generated section
   numbers by adding its key to `NUMBERED_TERMS` when approved. Keep Markdown headings unnumbered
   so the renderer can derive numbers from the manifest order.
4. Before building, pin the new term's university calendar tab `gid` and allowed date windows in
   `UNIVERSITY_WORKSHEETS` in `pipeline/build_lib/important_dates.py`. When course worksheets are
   confirmed, register schedule parsers that expose `prepare_output()` in `COURSE_SCHEDULES` in
   `pipeline/build_lib/calendar_sync.py`. In `pipeline/build_lib/course_points.py`, register the
   points worksheets in `POINTS_SHEETS` and their course headers in `EXPECTED_HEADERS`. Check
   each worksheet format against its parser before enabling the refresh.
5. Archive the outgoing term at its existing public routes and filenames. Preserve its schedule
   Markdown and freeze any generated date and points fragments as tracked public text. Update its
   includes to read those snapshots. Preserve existing `NUMBERED_TERMS` entries for frozen
   numbered terms. Set `search.exclude` to `true` in the outgoing term's `.meta.yml`, following the
   [Fall 2026 example](../site_docs/fall_2026/.meta.yml).
6. Build and preview the active pages and all registered downloads. The current registry builds
   three Fall and four Spring PDF/DOCX pairs, or 14 unique files, including distinct BIOL 301-20A
   and BIOL 301-20B filenames. For the Spring migration and review, see
   [spring_2027_rollover.md](active_plans/active/spring_2027_rollover.md).

## Edit content

- Edit course-specific details and assignment instructions in that course's folder.
- Edit a shared policy once under `shared/policies/`; do not copy it into course folders.
- Edit shared instructor facts in `shared/fragments/INSTRUCTOR_CONTACT_DETAILS.md`. Edit the
  student-services route list in `shared/STUDENT_RESOURCES.md` and service details in the matching
  `shared/student_services/` topic page.
- Edit assessment choices, discussion mode and lab status in each course's `syllabus.yml`.
- Until Spring course worksheets are configured, edit confirmed grading and preliminary schedules
  in course Markdown. Once configured, edit assignment names and scores in the points sheet and
  dates and topics in the schedule. Keep student data in Blackboard.

## Maintain the Schaumburg guide

Edit the [Schaumburg campus guide](../site_docs/spring_2027/shared/SCHAUMBURG.md) as one shared web
page. Keep it linked from the website and outside the PDF and DOCX manifests. When rooms change,
update the paths, labels and `<desc>` in
[schaumburg_routes.svg](../site_docs/assets/images/schaumburg_routes.svg) alongside the page's map
alt text and written directions. Verify routes from the public circular-drive entrance and end
the office route at the suite entrance. The instructor identified offices A, C, D and E and
the red chemistry, green biology and yellow A&P labs. Confirm other offices before adding them.
Before updating a path, compare intermediate rooms, corridor lengths, current signs, and doors.
The plan gives no distance scale. See the open campus checks in
[TODO.md](TODO.md).

The guide serves [schaumburg_entrance.jpg](../site_docs/assets/images/schaumburg_entrance.jpg)
locally so the photo loads even when Roosevelt's site is unavailable. Keep the credit in the
caption. The 1440 x 900 JPEG matches [Roosevelt's original entrance photo](https://www.roosevelt.edu/sites/default/files/2023-06/Schaumburg-campus-at-sunset-edit.jpg).

Each term, recheck links, names, roles, office locations, phone numbers and research summaries
against the linked Roosevelt pages or public faculty lab profiles. Describe main desk sightings
as the instructor's personal observations.

The self-contained SVG layers editable route labels and paths over an unrotated, uniform-scale
1120 x 1160 detail of the 2017 first-floor plan. The top edge is SVG y = -40. North is down and the
main entrance is at the bottom. Keep the complete 2017 plan unchanged. Record provenance and
orientation when a newer plan is available.
Give any replacement plan a filename that includes its source year and update the
guide's link. When maps change for a later term, publish revised maps at new paths so frozen terms
keep their original assets. See the current asset and its source in
[CODE_ARCHITECTURE.md](CODE_ARCHITECTURE.md#source-authority).

To reproduce the first-floor image locally, place the instructor-supplied PDF at the example
path under ignored `raw/` if available. Run these commands from the repository root. Both images
go to ignored `output/` for review.

```bash
mkdir -p output/schaumburg &&
pdftoppm -f 1 -l 1 -singlefile -r 300 -png raw/Campus_SCHaumburg_map-2017.pdf \
  output/schaumburg/schaumburg_first_floor_2017 &&
cwebp -lossless -z 9 output/schaumburg/schaumburg_first_floor_2017.png \
  -o output/schaumburg/schaumburg_first_floor_2017.webp
```

Use the same full-page raster for the route map so the pixels line up with the full plan.

```bash
cwebp -lossless -z 9 -crop 390 650 1120 1160 output/schaumburg/schaumburg_first_floor_2017.png \
  -o output/schaumburg/detail.webp &&
/usr/bin/base64 -b 128 -i output/schaumburg/detail.webp > output/schaumburg/detail.txt
```

Replace only the base64 lines in the SVG's `image#floor-plan` with the contents of
`output/schaumburg/detail.txt`. The embedded image works both on its own and in the guide.

Preview the guide at a phone width and check that both the map and directions fit. Tab to the
enlarge-map link, check visible focus and press Enter to open the SVG.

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
