# Code architecture

## System purpose

This repository publishes one active set of public course sources in three student-facing forms:
a navigable website, a complete PDF syllabus, and a complete DOCX syllabus. The architecture keeps
the active Markdown authoritative and treats every rendered artifact as generated output.

## System overview

```text
Spring university Google Sheet             public site_docs/
          |                           spring_2027/ + frozen fall_2026/
          v                                      |
launchers/sync_calendars.py                       | registered manifests
          |                                      v
site_docs/generated/                    pipeline/build_syllabi.py
          |                                |                 |
          +---------------------------> Pandoc          Python-Markdown
          |                                |                 |
          |                               DOCX         HTML + WeasyPrint
          |                                |                 |
          |                                |                PDF
          |                                v                 v
          |                              site_docs/downloads/
          v                                      |
     MkDocs Material <---------------------------+
          |
          v
        site/ --> GitHub Pages
```

Spring course schedule and points worksheets are not configured yet. Their current prose and
preliminary schedules live in tracked Markdown. Archive builds consume tracked Fall snapshots,
not live Fall worksheets.

## Source authority

The live course-content authority is `site_docs/spring_2027/`. `site_docs/fall_2026/` is a frozen
public archive at its existing routes, excluded from search. Course directories contain
course-specific pages and one `syllabus.yml` manifest. Shared course information lives under
`shared/`, with directly navigable pages separated from include-only fragments. The niche,
term-independent approved-science-movies catalog lives at
[site_docs/EXTRA_CREDIT_MOVIES.md](../site_docs/EXTRA_CREDIT_MOVIES.md) as a global website-only
reference and is not listed in course manifests.

Student services use one directly navigable overview at `shared/STUDENT_RESOURCES.md` and six
task-focused pages under `shared/student_services/`. Course manifests list the overview followed by
every topic page, so the website supports quick lookup while PDF and DOCX syllabi retain the
complete resource set without duplicating content.

The Spring website links [SCHAUMBURG.md](../site_docs/spring_2027/shared/SCHAUMBURG.md) from the
home page, Spring overview, and MkDocs navigation. Each Spring course links it as an unnumbered
card after the eight numbered syllabus sections. The guide sits outside the course manifests and
their PDF and DOCX downloads. Desk staff times reflect informal instructor observations. Route
directions end at suite 600 for Dr. Voss (SCH 600E) and Dr. Seiser (SCH 600A).

The [route map](../site_docs/assets/images/schaumburg_routes.svg) overlays editable arrows and
room numbers on the instructor's `Campus_SCHaumburg_map-2017.pdf`. Its embedded lossless WebP
uses the same 300 dpi raster of page 1 as the
[full plan](../site_docs/assets/images/schaumburg_first_floor_2017.webp). The SVG uses one unit
per pixel of a 1120 x 1160 detail starting at (390, 650) from the top left of the 3300 x 2550
plan. North points down, with the main entrance at the bottom. Embedding the detail keeps the
plan visible both in a linked `img` and in the standalone SVG. See
[USAGE.md](USAGE.md#maintain-the-schaumburg-guide) for conversion steps and
[PALETTE_CONTRAST_AUDIT.md](PALETTE_CONTRAST_AUDIT.md) for route and label contrast.

Instructor information follows the same edit-once boundary at
`shared/INSTRUCTOR_INFORMATION.md`. Each course landing page links directly to that route, and each
manifest lists it immediately after `COURSE_DETAILS.md`, so course logistics and instructor contact
details remain separate website pages while both appear once in each complete syllabus.

A course manifest can select an ordered subset of four detailed assessment fragments: assignments,
group quizzes, face-to-face exams, and online exams. Alternatively, `assessments: [course_specific]`
selects only the universal overview and leaves detailed rules in course Markdown, without deriving
No quizzes or No exams notices from an incomplete plan. The model maps that closed YAML vocabulary to
an ordered set of composite assessment sections. The universal overview is a separate student
glossary that defines all five pedagogical assessment types on every course page: Regular
Assignment, Practice Question Assignment, Bonus Assignment, Quiz, and Exam. Face-to-face and online
exams are delivery variants of Exam rather than additional pedagogical types.

Each composite section owns one H2 root and may attach separately authored H3 topics derived from
category presence or absence. The website hook and complete-document composer materialize the
overview, derived notices for absent quizzes or exams, applicable technology-interruption topics,
and selected assessment details at the coursework marker before calling the shared include engine,
so one YAML decision controls all three formats. The composition boundary validates the H2/H3
contract before rendering. The same manifest owns the validated official Biology Problems subject
URL shown inside the selected Regular assignments section.

The archived Fall points worksheets supplied assessment labels and scores; their frozen public
tables now live in `fall_2026/shared/fragments/archive/`. When a course worksheet is configured, it
owns assessment labels and scores. `course_points.py` reads the public columns, checks each section
total and BIOL 480 category subtotal, and calculates approximate shares. Configured active-course
tables use `site_docs/generated/`; archived coursework pages include their frozen fragments. Spring
currently uses course-authored preliminary grading content without a registered points worksheet. A
shared points fragment, when configured, reaches the website, PDF and DOCX. Schedules provide dates
and topics. A schedule entry alone cannot add an assessment to the grade.

Discussion marks use a parallel closed manifest choice: no discussion, face-to-face discussion,
or remote/video-conference discussion. Participating courses own a thin Discussion marks page; no
discussion omits the topic. The build adds shared scoring only for modes that award marks.

Lab attendance uses a separate required `lab_status`: `no_lab` or `has_lab`. The status means that
Dr. Voss's syllabus itself does or does not include a lab; a separately taught co-requisite lab is
not enough. A course-details marker receives the canonical lab-attendance fragment only for
`has_lab`, keeping lab rules out of non-lab website pages and complete documents while preserving
one source for future lab courses.

The active term is singular. `pipeline/build_lib/terms.py` selects
Spring and explicitly registers its four course directories plus three archived Fall courses.
The complete-document builder reads those seven manifests and builds their 14 unique PDF/DOCX
downloads together. It preserves Fall names and distinguishes BIOL 301-20A from BIOL 301-20B.
Unregistered directories do not become content authorities through discovery. Generated outputs
remain disposable; frozen Fall sources remain tracked.

## Build pipeline

`pipeline/build_site.py` is the production front door. It runs three fail-fast stages:

1. `launchers/sync_calendars.py` downloads and validates configured active-term sources, currently
   only the Spring university calendar (`gid=1090334076`). It atomically replaces the generated
   Spring dates fragment. The local and Pages builds use the same refresh. Explicit
   `--term fall_2026` writes comparison output only under `output/calendar_comparison/fall_2026/`.
2. `pipeline/build_syllabi.py` coordinates manifest discovery, staged builds, publication, and
   optional archives through the importable units under `pipeline/build_lib/`.
3. MkDocs builds `site/` in strict mode using `mkdocs.yml`.

The document builder stages all generated downloads in a temporary directory. It validates the
complete expected set before replacing the current files under `site_docs/downloads/`, so a failed
course build cannot publish a partial set.

Complete-syllabus basenames are derived from validated course-code and term metadata as
`Voss-SUBJ_NUM[_NUM]-Semester_YYYY-Syllabus`, retaining section suffixes such as `BIOL_301-20A`.
Course manifests do not own free-form output names, so the renderer, expected-set validation, and
website links share one filename contract.

### Complete-document internals

The runnable `pipeline/build_syllabi.py` file owns orchestration and CLI flow. The library modules
and two narrow Pandoc adapters own the implementation:

- `pipeline/build_lib/terms.py` owns approved course registration, the sole active-term selection,
  and the terms that use section numbering.
- [pipeline/build_lib/syllabus_model.py](../pipeline/build_lib/syllabus_model.py) loads manifest
  structure, validates shared course-theme metadata and source containment, and defines the
  immutable manifest model.
- [pipeline/build_lib/syllabus_content.py](../pipeline/build_lib/syllabus_content.py) scans public
  sources, validates learning content and Markdown, expands includes, and composes complete-document
  Markdown.
- [pipeline/build_lib/syllabus_numbering.py](../pipeline/build_lib/syllabus_numbering.py) derives
  section numbers from each manifest for the MkDocs hook and complete-document composer. It uses
  Python-Markdown to retain the heading IDs resolved from the original titles.
- [pipeline/build_lib/syllabus_rendering.py](../pipeline/build_lib/syllabus_rendering.py) renders,
  verifies, stages, and publishes DOCX and PDF artifacts.
- `pipeline/build_lib/table_layouts.py` classifies the closed set of syllabus tables and calculates
  wrap-aware column demand from every visible cell. It emits HTML column hints and supplies the
  same percentages to DOCX post-processing.
- `pipeline/build_lib/external_links.py` adds static, safe, accessible new-tab behavior to off-site
  links in the MkDocs website branch.
- `pipeline/pandoc_filters/docx_image_layout.lua` maps an image's validated, portable
  `data-document-width` metadata to Pandoc's native DOCX width without inspecting surrounding
  content.
- `pipeline/pandoc_filters/docx_line_breaks.lua` maps the documented exact `<br>` token to a native
  Pandoc line break for DOCX output.

## Rendering branches

### Website branch

MkDocs reads `site_docs/`, calls
[pipeline/mkdocs_hooks.py](../pipeline/mkdocs_hooks.py) to validate and normalize inherited course
colors and expand authorized fragments, applies the Material theme, repository overrides, custom
CSS and JavaScript, and copies downloads and assets into `site/`. `mkdocs.yml` owns navigation,
hook registration, theme configuration, social links, and the public site URL.

For Spring 2027, the hook adds the manifest-derived numbers to article headings and course,
policy, and student resources contents links. It checks that a shared page has the same number
in every course that includes it.

The MkDocs hook injects a website-only Markdown tree processor configured from the canonical
`site_url`. During static page generation, it leaves site navigation, anchors, downloads, and
non-web handlers unchanged while adding `target="_blank"`, `rel="noopener"`, and a shared visually
hidden new-tab description to off-site HTTP and HTTPS content links. Material theme partial
overrides add the same static disclosure to theme-generated footer links. The published HTML
therefore owns the behavior without depending on browser JavaScript. The PDF and DOCX branches do
not load this website-only processor.

The registered table-layout Markdown extension examines all header and body cells before emitting a
`colgroup`, content-derived minimum width, and semantic profile hook. CSS consumes those values; it
does not own per-table or per-profile column percentages. Compact tables use their calculated
content width, while genuinely wide comparison tables remain readable through the Material scroll
wrapper on narrow screens. Two-column key-value tables instead wrap inside the reading column and
never require horizontal scrolling. Short identifier columns receive compact cell hooks and remain
near their intrinsic width; schedule prose receives the remaining line-length budget. Raw HTML
styling hooks are resolved to visible text before measurement, so markup never inflates a column.
Repeated tables with identical headers are calculated as one series, so month-by-month or otherwise
partitioned data keeps the same column boundaries throughout the page. The six-column BIOL 480
schedule is authored as a complete pipe table; the extension converts consecutive identical Stage
values into accessible row-group headers and spans non-meeting milestones across the three prose
columns after width measurement.

### DOCX branch

The content library calls the shared include engine, rewrites links between included pages as
document anchors, removes web-only controls, and the rendering library sends portable Markdown to
Pandoc. A Pandoc AST filter translates explicit document-image width metadata at that renderer
boundary. The tracked
`pipeline/syllabus_reference.docx` owns Word styles. Python post-processing adds metadata,
language, and semantic table properties before output verification. It adds linked page
references in the contents. For numbered syllabi, it removes the list bullets from those entries
and starts the syllabus body on a new page.
Table post-processing reruns the shared content calculation over the Word cells so DOCX does not
maintain a parallel width map. Exact-header series use the same combined demand and therefore the
same Word column widths as each other.
The same post-processing boundary vertically merges consecutive BIOL 480 Stage cells and
horizontally merges its non-meeting milestone prose, preserving the website/PDF grouping without
requiring raw HTML in the Markdown authority.

### PDF branch

The same composed Markdown is rendered to semantic HTML with the Markdown extension stack loaded
from `mkdocs.yml`. The validated adjacent `.meta.yml` course accent is attached to the standalone
HTML as a CSS custom property so the website and PDF share one color authority. WeasyPrint applies
`site_docs/assets/stylesheets/syllabus_pdf.css` and creates a tagged PDF. Poppler verifies document
metadata, text, tables, and required section titles.

Each manifest's `short_name` supplies the compact left PDF footer. CSS running strings place the
most recent level-two or level-three heading, including important-date month headings, in the wider
center position; the right position owns the page count. The full course code, title, and term stay
in the document title block instead of repeating in the footer.

## Shared includes

[pipeline/build_lib/markdown_includes.py](../pipeline/build_lib/markdown_includes.py) is the only
include grammar and expansion engine. The complete-document content library calls it before the
DOCX/PDF rendering split, and the website reaches it through
[pipeline/mkdocs_hooks.py](../pipeline/mkdocs_hooks.py). The hook imports its shared build libraries
while MkDocs temporarily exposes `pipeline/` during hook loading, so page rendering does not depend
on a lasting path mutation.

The engine accepts one full-line, double-quoted `--8<--` form with paths resolved from `site_docs/`.
Targets must be local, non-empty `.md` files under a directory named `fragments` or `generated`.
Traversal, remote paths, symlink escapes, nested includes, and every unsupported marker form fail
before rendering. Relative Markdown and HTML links inside a fragment are rebased from that
fragment's directory to the receiving page while remaining contained by `site_docs/`; this lets the
main page and term overview consume one canonical course-and-download block. `exclude_docs` remains
a navigation rule; tests require every authorized Markdown fragment to be excluded without treating
every exclusion as authorization.

## Validation boundaries

- `source source_me.sh && python3 -m pytest tests/` is the fast repository lane.
- `source source_me.sh && python3 tests/e2e/e2e_include_parity.py` exercises the production export
  boundary, stale-output cleanup, credential checks, strict site build, and include parity across
  the website, DOCX, and PDF corpora.
- `npm run test:playwright` serves the built `site/` tree and checks real
  routes, downloads, accessibility, responsive behavior, theme state, and navigation.
- `.github/workflows/deploy-pages.yml` runs the production builder and deploys only after the Pages
  artifact uploads successfully.

The browser audit is a local maintainer signal. Publication requires a complete buildable artifact;
the detailed separation is documented in
[GITHUB_PAGES_BUILD.md](GITHUB_PAGES_BUILD.md).

## Privacy boundary

Only public-safe content belongs in tracked sources and the publication pipeline. The document
builder scans source and generated text for common meeting URLs, passwords, passcodes, and
invitation patterns. Private links, student information, grades, and access-controlled materials
remain outside the public MkDocs source and generated syllabi. Assignment-specific directions may
be communicated through course links or in class; public expectations belong in the authoritative
course Markdown.

The ignored local `raw/` directory may hold public or private internal reference material that
supports authoring. It is outside the content pipeline, never supplies a published page or
complete-syllabus section, and the builder rejects any tracked file below it. Move a verified
public fact into the canonical Markdown source rather than linking a course page or manifest to
`raw/`.

## Extension points

- Add or revise student-facing course and shared content in
  `site_docs/spring_2027/`; keep the website-only movie catalog in
  [site_docs/EXTRA_CREDIT_MOVIES.md](../site_docs/EXTRA_CREDIT_MOVIES.md).
- Add a complete-syllabus section by updating the owning course `syllabus.yml` manifest and the
  public Markdown source it names. The manifest contract is documented in
  [FILE_FORMATS.md](FILE_FORMATS.md).
- Put reusable manifest, content, include, calendar, or renderer behavior in
  [pipeline/build_lib/](../pipeline/build_lib/). Keep new thin maintainer launchers in
  [launchers/](../launchers/) as small coordinators over those libraries.
- Use [pipeline/check_links.py](../pipeline/check_links.py) for an on-demand live audit of every
  external URL in `site_docs/`. It is a maintainer command, not a fast pytest dependency.
- Use [pipeline/build_department_checklists.py](../pipeline/build_department_checklists.py) to
  render the tracked rubric and course-specific doubts from
  [pipeline/department_checklists.yml](../pipeline/department_checklists.yml) as separate
  department-submission Markdown, DOCX, and tagged PDF files under
  repository-root `department_checklists/`. The generator rebuilds the complete syllabus PDFs
  first, then
  reads their named destinations to print the syllabus filename, one-based page number, source
  page title, and evidence topic. The separate checklist therefore works without hyperlinks. Its
  PDF stylesheet embeds Atkinson Hyperlegible Next and owns the print-only review-sheet design.
- Add deterministic unit and integration checks under [tests/](../tests/); place production
  builds in [tests/e2e/](../tests/e2e/) and browser checks in
  [tests/playwright/](../tests/playwright/).

## Known gaps

- Confirm remaining Spring grading and schedule details from the instructor's course sources.
  Course-specific points and schedule worksheets are not yet registered.
- Validate publication and generated artifacts through the local maintainer lanes before
  describing the rollover as deployed.
