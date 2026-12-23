# Troubleshooting

Use this guide to diagnose local builds, exports, link checks, browser checks, and Pages
publication. Run commands from the repository root with the configured Python environment.

## Find the failing lane

`all_test.sh` stops at its first failed phase. Read that phase banner, then rerun only the
corresponding command so the original error remains visible:

```bash
source source_me.sh && python3 -m pytest tests/
source source_me.sh && python3 tests/e2e/e2e_include_parity.py
source source_me.sh && python3 pipeline/build_site.py
npm run test:playwright
```

The fast pytest lane is offline. The export E2E and production build refresh configured
Spring sources, currently only the university calendar. All seven registered course manifests
produce seven PDF/DOCX pairs, or 14 unique downloads. Playwright needs the generated static site. See
[TESTS_README.md](../tests/TESTS_README.md) and [GITHUB_PAGES_BUILD.md](GITHUB_PAGES_BUILD.md) for
the test-tier and build-boundary details.

## Repair build prerequisites

If document generation reports a missing `pandoc`, `pdfinfo`, or `pdftotext`, install the
repository's Homebrew requirements and retry the build:

```bash
brew bundle
source source_me.sh && python3 -m pip install -r pip_requirements.txt -r pip_requirements-dev.txt
```

If it reports a missing PDF renderer, install the Python requirements with the second command.
If it reports a missing `pipeline/syllabus_reference.docx`, regenerate that tracked renderer asset:

```bash
source source_me.sh && python3 pipeline/create_syllabus_reference_docx.py
```

See [INSTALL.md](INSTALL.md) for the supported maintainer environment and
[USAGE.md](USAGE.md) for the export workflow.

## Refresh important dates

The production builder fails closed when it cannot retrieve or validate the fixed university
Google Sheets CSV export. Run the unified calendar command in university-only mode to expose its
specific message:

```bash
source source_me.sh && python3 launchers/sync_calendars.py --calendar university
```

Check the active Spring 2027 tab (`gid=1090334076`) for a schema, date, weekday or checkbox error.
The first worksheet may already belong to another term. The importer sorts the university dates
after validation. If Google cannot serve the CSV export, restore access and retry the refresh.
The active fragment is `site_docs/generated/SPRING_2027_IMPORTANT_DATES.md`.

## Check course points and schedules

Spring course points and schedule worksheets are not configured yet. Until they are confirmed,
edit the preliminary Markdown under `site_docs/spring_2027/`; Spring `--calendar points` and
course selectors correctly report an error. Points govern graded work when they differ from
schedule material.

To compare archived Fall worksheets with frozen content, explicitly select the term:

```bash
source source_me.sh && python3 launchers/sync_calendars.py --term fall_2026 --calendar points
```

For a rejected total, check the worksheet formulas, the BIOL 318 and 418 percentage columns,
and the BIOL 480 project subtotals. Exclude extra credit from the denominator. The importer
checks each selected export before replacing any snapshots. An unexpected header usually
means the layout changed or the spreadsheet link points to a different tab. Check
[FILE_FORMATS.md](FILE_FORMATS.md#synchronized-points-and-dates) and correct the source.

With `--term fall_2026`, use `--calendar biostats`, `--calendar genetics` or `--calendar biotech`
to compare one course's schedule and points together. Use `--calendar university` to compare the
Fall calendar (`gid=910731999`). All archive comparisons write only under ignored
`output/calendar_comparison/fall_2026/`; they never update frozen Fall sources or public generated
fragments. Normal builds do not read Fall worksheets. Biostatistics accepts `Wk` or `Week`, `Date`
and editable detail columns. Check course dates and stages in worksheet order.

## Correct source validation errors

Spring 2027 is the sole active authority under `site_docs/spring_2027/`. Fall 2026 remains a frozen
public archive under `site_docs/fall_2026/`, including tracked schedules and historical snapshots
in `shared/fragments/archive/`. The global movie catalog is a website-only exception, omitted from
complete-document manifests. A build error about tracked `raw/` content means a local reference
file was added to Git; remove it from version control while retaining the ignored local reference
if needed.
The builder selects complete-document manifests from the explicit registry in
`pipeline/build_lib/terms.py`. Register new courses there; creating a directory alone does not
register a course. Confirm distinct BIOL 301-20A and BIOL 301-20B download filenames and preserve
existing Fall names.

For an include, table, manifest, or required-learning-section error, correct the named source file
instead of editing generated DOCX, PDF, download, or site output. The allowed include form, table
rules, and manifest contract are documented in [FILE_FORMATS.md](FILE_FORMATS.md); authoring
locations are listed in [USAGE.md](USAGE.md).

## Fix incorrect section numbers

For wrong, duplicate, or missing section numbers, check the order of `sections` and
`shared_sections` in each course's `syllabus.yml`. The first page is the unnumbered course
overview. Numbering is enabled per term in `NUMBERED_TERMS` in `pipeline/build_lib/terms.py`.
Within a numbered term, each shared page must have the same number in every syllabus that
includes it. If MkDocs reports a mismatch, compare the page's position in those manifests.

Keep headings in the source Markdown unnumbered and remove any manually added prefixes there.
The build supplies the visible numbers and preserves the original heading anchors. After
rebuilding, compare the website's course contents and section headings with the PDF and DOCX
contents and their destinations. See [FILE_FORMATS.md](FILE_FORMATS.md#generated-documents) for
the numbering rules.

## Reduce oversized syllabus PDFs

Every complete syllabus PDF must be strictly below 1 MiB (1,048,576 bytes). For a failed build,
use the byte count in the error. Downloads are published only after all exports succeed, so an
existing PDF in `site_docs/downloads/` can serve as a baseline from an earlier build.

Use Poppler's `pdfimages -list` to inspect the embedded images and their pixel sizes in an
existing complete download.

```bash
pdfimages -list site_docs/downloads/Voss-BIOL_301-20A-Spring_2027-Syllabus.pdf
```

CSS scaling changes how large an image looks on the page. The embedded image can still take
up substantial space. For the portrait and forklift, check the `.instructor-portrait` or
`.ai-forklift` class and the `data-document-width` on the source Markdown image. The PDF
renderer uses these attributes to prepare smaller JPEGs. The website and DOCX use the original
images. After correcting the source or PDF image settings, rebuild and check the size of the
newly generated complete PDF.

## Diagnose link failures

Check public HTTP(S) links without adding network work to pytest:

```bash
source source_me.sh && python3 pipeline/check_links.py
```

The report identifies every failing URL and source line. Replace or correct failed destinations in
the tracked Markdown source, then rerun the checker. `AUTH 401` means the destination requires
authentication; it is reported separately and does not by itself mark the link as failed. The
checker follows redirects and also detects common error pages that return HTTP 200. See
[USAGE.md](USAGE.md) for scope and command options.

## Run browser checks

If Playwright reports that `npm` is missing, install Node.js. If its dependencies or Chromium are
missing, prepare them once:

```bash
npm ci
./devel/setup_playwright.sh
```

Run `source source_me.sh && python3 pipeline/build_site.py` and then `npm run test:playwright`.
Review accessibility findings and confirm any corrections with the same browser command.

If macOS denies Chromium's test-server port while this runner starts, rerun the browser lane outside
the restricted sandbox. This is an execution-environment failure, not evidence of a syllabus-site
failure; the same full local gate has passed outside that boundary.

## Investigate Pages publication

For a failed or stale public deployment, first inspect the newest **Build and deploy syllabus
site** run in GitHub Actions and compare it with the last successful run. A failed `build` job
should be reproduced locally using its first failed command. A failed `deploy` job after a
successful build points to Pages permissions, environment state, or artifact handling. A successful
run with an old site requires checking the deployed commit SHA, Pages settings, deployment URL, and
browser cache. The detailed decision path is in
[GITHUB_PAGES_BUILD.md](GITHUB_PAGES_BUILD.md).
