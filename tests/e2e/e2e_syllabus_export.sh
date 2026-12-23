#!/usr/bin/env bash

set -euo pipefail

cd "$(git rev-parse --show-toplevel)"
source source_me.sh

mkdir -p site_docs/downloads
stale_docx="site_docs/downloads/STALE_SYLLABUS.docx"
stale_pdf="site_docs/downloads/STALE_SYLLABUS.pdf"
printf '%s\n' 'obsolete generated artifact' > "$stale_docx"
printf '%s\n' 'obsolete generated artifact' > "$stale_pdf"

python3 launchers/sync_calendars.py
python3 pipeline/build_syllabi.py "$@"

if [[ -e "$stale_docx" || -e "$stale_pdf" ]]; then
	echo "ERROR: stale generated downloads survived the rebuild" >&2
	exit 1
fi

expected_basenames=(
	Voss-BIOL_318_418-Fall_2026-Syllabus
	Voss-BIOL_351_451-Fall_2026-Syllabus
	Voss-BIOL_480-Fall_2026-Syllabus
	Voss-BIOL_301-20A-Spring_2027-Syllabus
	Voss-BIOL_301-20B-Spring_2027-Syllabus
	Voss-BCHM_355_455-Spring_2027-Syllabus
	Voss-BCHM_356_456-Spring_2027-Syllabus
)
for basename in "${expected_basenames[@]}"; do
	for extension in pdf docx; do
		if [[ ! -s "site_docs/downloads/$basename.$extension" ]]; then
			printf 'ERROR: expected syllabus download is missing or empty: %s.%s\n' "$basename" "$extension" >&2
			exit 1
		fi
	done
done
shopt -s nullglob
actual_downloads=(site_docs/downloads/*.pdf site_docs/downloads/*.docx)
if (( ${#actual_downloads[@]} != 2 * ${#expected_basenames[@]} )); then
	echo "ERROR: unexpected files in generated syllabus downloads" >&2
	exit 1
fi

python3 -m mkdocs build --strict

if [[ -n "$(find site -type f -name syllabus.yml -print -quit)" ]]; then
	echo "ERROR: course manifests were published; check mkdocs.yml exclude_docs" >&2
	exit 1
fi

pdf_text_dir="$(mktemp -d)"
trap 'rm -rf "$pdf_text_dir"' EXIT

for syllabus_pdf in site_docs/downloads/*.pdf; do
	if ! pdfinfo "$syllabus_pdf" | rg '^Tagged:[[:space:]]+yes$' >/dev/null; then
		printf 'Accessibility advisory: PDF is not tagged: %s\n' "$syllabus_pdf" >&2
	fi
	pdf_text_path="$pdf_text_dir/$(basename "$syllabus_pdf").txt"
	pdftotext -layout "$syllabus_pdf" "$pdf_text_path"
	if rg -n '^[[:space:]]*\|.*\|[[:space:]]*$' "$pdf_text_path"; then
		printf 'ERROR: unrendered Markdown table found in PDF: %s\n' "$syllabus_pdf" >&2
		exit 1
	fi
done

if rg -n -i \
	--glob '*.html' \
	--glob 'search_index.json' \
	'zoom\.us/j/|\bpwd=|\b(passcode|password)[[:space:]]*[:=]|discord\.(gg|com/invite)/' \
	site; then
	echo "ERROR: prohibited credential pattern found in built site" >&2
	exit 1
fi

if rg -n -i \
	--glob '*.html' \
	--glob 'search_index.json' \
	'content review required|draft schedule|to be confirmed|not approved for distribution' \
	site; then
	echo "ERROR: unfinished editorial marker found in built site" >&2
	exit 1
fi

echo "PASS: complete syllabus export and strict site build"
