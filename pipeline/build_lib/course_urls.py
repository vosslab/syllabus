"""Keep slide-friendly public URLs independent of syllabus source names."""

# Standard Library
import os
import pathlib
import re

COURSE_NAMES = {
	"biol_301_lecture": "301",
	"biol_301_lab": "301lab",
	"bchm_355_lecture": "biochem",
	"bchm_356_lab": "bchm_lab",
	"biostats": "biostats",
	"genetics": "genetics",
	"biotech": "480",
}
PAGE_PATHS = {
	"index.md": "",
	"COURSE_DETAILS.md": "info/",
	"COURSE_LEARNING_FRAMEWORK.md": "goals/",
	"ASSIGNMENTS_AND_GRADING.md": "grades/",
	"SCHEDULE.md": "schedule/",
}
OPTIONAL_PAGES = {
	"PROJECTS.md": "projects/",
	"TALKING_POINTS.md": "talking-points/",
}
SHARED_PATHS = {
	"": "",
	"dates/": "shared/IMPORTANT_DATES/",
	"instructor/": "shared/INSTRUCTOR_INFORMATION/",
	"policies/": "shared/policies/",
	"help/": "shared/STUDENT_RESOURCES/",
}


#============================================
def public_paths(
	terms: dict[str, tuple[str, ...]],
	docs_root: pathlib.Path,
) -> tuple[dict[str, str], dict[str, str]]:
	"""Keep each semester's slide links stable when the active term changes."""
	courses = {}
	shared = {}
	for term, directories in terms.items():
		if term == "fall_2026":
			# This archive predates short paths. Its original URLs remain canonical.
			continue
		if not re.fullmatch(r"(spring|fall)_20[0-9]{2}", term):
			raise ValueError(f"Define a short URL prefix for {term} in course_urls.py")
		prefix = term[:2] + term[-2:]
		for directory in directories:
			if directory not in COURSE_NAMES:
				raise ValueError(f"Add a public course name for {directory} in course_urls.py")
			courses[f"{term}/{directory}"] = f"{prefix}/{COURSE_NAMES[directory]}"
		for alias, target in SHARED_PATHS.items():
			shared[f"{prefix}/{alias}"] = f"{term}/{target}"
		if (docs_root / term / "shared/SCHAUMBURG.md").is_file():
			shared[f"{prefix}/campus/"] = f"{term}/shared/SCHAUMBURG/"
	return courses, shared


#============================================
def shorten_course_links(markdown: str, source: pathlib.Path, courses: dict[str, str]) -> str:
	"""Rebase the raw HTML course cards that bypass Markdown link processing."""
	for original, short in courses.items():
		old_href = os.path.relpath(original, source.parent)
		new_href = os.path.relpath(short, source.parent)
		markdown = markdown.replace(f'href="{old_href}/"', f'href="{new_href}/"')
	return markdown


#============================================
def write_redirect(site: pathlib.Path, old: str, new: str) -> None:
	"""Keep bookmarks working under both the Pages project path and local preview."""
	destination = site / new / "index.html"
	if not destination.is_file():
		raise ValueError(f"Missing redirect target: {new}")
	page = site / old / "index.html"
	page.parent.mkdir(parents=True, exist_ok=True)
	# Only fixed local routes supply the target. Keep slide anchors and query parameters.
	target = os.path.relpath(destination.parent, page.parent) + "/"
	page.write_text(
		'<!doctype html><html lang="en"><meta charset="utf-8"><title>Course syllabus</title>\n'
		f'<link rel="canonical" href="{target}">\n'
		f'<script>location.replace("{target}" + location.search + location.hash)</script>\n'
		f'<noscript><meta http-equiv="refresh" content="0;url={target}"></noscript>\n'
		f'<body><a href="{target}">Continue to the syllabus</a></body></html>\n',
		encoding="utf-8",
	)
	return None
