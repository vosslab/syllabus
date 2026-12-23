"""Refresh public schedules, university dates and course points from Google Sheets."""

# Standard Library
import os
import sys
import argparse
import pathlib
import subprocess
import tempfile

# local repo modules
import build_lib.biostats_schedule
import build_lib.biotech_schedule
import build_lib.course_points
import build_lib.genetics_schedule
import build_lib.important_dates
import build_lib.terms


COURSE_SCHEDULES = {
	"fall_2026": {
		"biostats": build_lib.biostats_schedule,
		"biotech": build_lib.biotech_schedule,
		"genetics": build_lib.genetics_schedule,
	},
}
CALENDAR_GROUPS = ("all", "university", "points")


#============================================
def parse_args() -> argparse.Namespace:
	"""Select all sources, one course, university dates or points only."""
	parser = argparse.ArgumentParser(description=__doc__)
	parser.add_argument(
		"--term",
		choices=build_lib.terms.TERM_COURSES,
		default=build_lib.terms.ACTIVE_TERM_DIRECTORY,
		help="select a term (archive comparisons are written under output/calendar_comparison/)",
	)
	course_choices = tuple(course for courses in build_lib.terms.TERM_COURSES.values() for course in courses)
	parser.add_argument(
		"-c",
		"--calendar",
		dest="calendar",
		choices=(*CALENDAR_GROUPS, *course_choices),
		default="all",
		help="refresh all sources, one course's schedule and points, university dates or points only",
	)
	args = parser.parse_args()
	courses = build_lib.terms.TERM_COURSES[args.term]
	schedules = COURSE_SCHEDULES.get(args.term, {})
	points = build_lib.course_points.POINTS_SHEETS.get(args.term, {})
	if args.calendar == "points" and not any(course in points for course in courses):
		parser.error(f"No course points worksheets are configured for {args.term}")
	if args.calendar not in CALENDAR_GROUPS:
		if args.calendar not in courses:
			parser.error(f"{args.calendar} is not a registered course for {args.term}")
		if args.calendar not in schedules and args.calendar not in points:
			parser.error(f"No schedule or points worksheets are configured for {args.term}/{args.calendar}")
	return args


#============================================
def get_repo_root() -> pathlib.Path:
	"""Return the repository root reported by Git."""
	completed = subprocess.run(
		["git", "rev-parse", "--show-toplevel"],
		check=True,
		capture_output=True,
		text=True,
	)
	return pathlib.Path(completed.stdout.strip())


#============================================
def write_text_atomically(output_path: pathlib.Path, text: str) -> None:
	"""Replace one fixed calendar snapshot after its staged file is complete."""
	output_path.parent.mkdir(parents=True, exist_ok=True)
	with tempfile.TemporaryDirectory(
		prefix=f".{output_path.name}.",
		dir=output_path.parent,
	) as temporary_directory:
		staged_path = pathlib.Path(temporary_directory) / output_path.name
		staged_path.write_text(text, encoding="utf-8")
		# ASVS 5.3.2: destination paths are fixed by code, never spreadsheet content.
		# ASVS 16.5.2, 16.5.3: preserve the old snapshot until validated text is ready.
		os.replace(staged_path, output_path)
	return None


#============================================
def fix_markdown_ascii_compliance(markdown: str) -> str:
	"""Apply the repository's canonical text fixer to one rendered snapshot."""
	fixer_path = pathlib.Path(__file__).resolve().parents[2] / "tests" / "fix_ascii_compliance.py"
	if not fixer_path.is_file():
		raise FileNotFoundError(f"Missing canonical text fixer: {fixer_path}")
	with tempfile.TemporaryDirectory(prefix="calendar-ascii-fix.") as temporary_directory:
		staged_path = pathlib.Path(temporary_directory) / "calendar.md"
		staged_path.write_text(markdown, encoding="utf-8")
		completed = subprocess.run(
			[sys.executable, str(fixer_path), "--input", str(staged_path)],
			capture_output=True,
			text=True,
			check=False,
		)
		if completed.returncode not in (0, 2):
			diagnostic = completed.stderr.strip()
			raise ValueError(
				diagnostic or "Calendar text could not be made ISO-8859-1 compliant"
			)
		return staged_path.read_text(encoding="utf-8")


#============================================
def main() -> None:
	"""Validate every selected sheet before publishing any Markdown snapshots."""
	args = parse_args()
	repo_root = get_repo_root()
	term_directory = args.term
	is_active = term_directory == build_lib.terms.ACTIVE_TERM_DIRECTORY
	comparison_dir = repo_root / "output" / "calendar_comparison" / term_directory
	generated_dir = repo_root / "site_docs" / "generated" if is_active else comparison_dir
	outputs: list[tuple[pathlib.Path, str, str, int]] = []
	if args.calendar in ("all", "university"):
		markdown, entry_count = build_lib.important_dates.prepare_output(term_directory)
		path = generated_dir / f"{term_directory.upper()}_IMPORTANT_DATES.md"
		outputs.append((
			path,
			fix_markdown_ascii_compliance(markdown),
			"university dates",
			entry_count,
		))
	schedules = COURSE_SCHEDULES.get(term_directory, {})
	points = build_lib.course_points.POINTS_SHEETS.get(term_directory, {})
	term_source_dir = repo_root / "site_docs" / term_directory if is_active else comparison_dir
	for course in build_lib.terms.TERM_COURSES[term_directory]:
		if args.calendar in ("all", course) and course in schedules:
			markdown, count = schedules[course].prepare_output()
			path = term_source_dir / course / "SCHEDULE.md"
			outputs.append((path, fix_markdown_ascii_compliance(markdown), "schedule entries", count))
		if args.calendar in ("all", "points", course) and course in points:
			markdown, count = build_lib.course_points.prepare_output(term_directory, course)
			path = generated_dir / f"{term_directory.upper()}_{course.upper()}_POINTS.md"
			outputs.append((path, fix_markdown_ascii_compliance(markdown), "point-plan entries", count))
	for output_path, markdown, label, entry_count in outputs:
		write_text_atomically(output_path, markdown)
		relative_path = output_path.relative_to(repo_root)
		print(f"Updated {relative_path} with {entry_count} {label}.")
	return None


if __name__ == "__main__":
	main()
