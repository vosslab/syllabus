"""Derive syllabus and contents numbers from the same manifest outline."""

# Standard Library
import re
import pathlib
import collections.abc

# PIP3 modules
import markdown

# local repo modules
import build_lib.terms
import build_lib.syllabus_model


# The policy index and the student resources page introduce these two child directories.
CHILD_DIRECTORIES = {"policies/index.md": "policies", "STUDENT_RESOURCES.md": "student_services"}
HEADING = re.compile(r"^(#{1,6}) +(.+)$", re.MULTILINE)


#============================================
def section_numbers(
	manifest: build_lib.syllabus_model.SyllabusManifest,
) -> dict[pathlib.Path, str]:
	"""Number the manifest in reading order, reserving child numbers for shared topic pages."""
	term_root = manifest.path.resolve().parent.parent
	if term_root.name not in build_lib.terms.NUMBERED_TERMS:
		return {}
	shared = term_root / "shared"
	numbers = {manifest.sections[0]: ""}
	parents = {}
	children = {}
	top = 0
	for path in manifest.sections[1:] + manifest.shared_sections:
		if path.parent in parents:
			children[path.parent] += 1
			numbers[path] = f"{parents[path.parent]}.{children[path.parent]}"
		else:
			top += 1
			numbers[path] = str(top)
		if path.is_relative_to(shared):
			child_dir = CHILD_DIRECTORIES.get(path.relative_to(shared).as_posix())
			if child_dir:
				parents[shared / child_dir] = numbers[path]
				children[shared / child_dir] = 0
	return numbers


#============================================
def number_navigation(
	source: str, path: pathlib.Path, numbers: dict[pathlib.Path, str],
) -> str:
	"""Number list links on the course, policy and support contents pages."""
	if path not in numbers or path.name not in ("index.md", "STUDENT_RESOURCES.md"):
		return source

	def prefix_link(match: re.Match[str]) -> str:
		"""Use the number of the destination, including for multiline landing cards."""
		number = numbers.get((path.parent / match["target"]).resolve())
		if not number:
			return match[0]
		return f"{match['start']}{number} {match['rest']}"

	pattern = (
		r'^(?P<start>- \[(?:<span class="course-page-links__title">)?)'
		r'(?P<rest>[^\]]+?\]\((?P<target>[^()\s]+\.md)\))'
	)
	return re.sub(pattern, prefix_link, source, flags=re.MULTILINE)


#============================================
def toc_ids(tokens: list[dict]) -> collections.abc.Iterator[str]:
	"""Read original Python-Markdown anchor IDs, including duplicate-title suffixes."""
	for token in tokens:
		yield token["id"]
		yield from toc_ids(token["children"])


#============================================
def number_headings(
	source: str, page_level: int, pages: tuple[str, ...], parent_numbers: set[str],
) -> str:
	"""Prefix page titles and their first-level subsections while retaining original anchors."""
	# Derive IDs from all unnumbered headings together, as the renderer does. Explicit
	# section IDs, inline markup, and repeated titles all affect the resulting destinations.
	converter = markdown.Markdown(extensions=["attr_list", "toc"])
	converter.convert("\n\n".join(match[0] for match in HEADING.finditer(source)))
	ids = toc_ids(converter.toc_tokens)
	page_numbers = iter(pages)
	page_number = ""
	subsection = 0

	def prefix_heading(match: re.Match[str]) -> str:
		"""Preserve authored attributes and limit visible numbering to two levels."""
		nonlocal page_number, subsection
		anchor = next(ids)
		level = len(match[1])
		if level == page_level:
			page_number = next(page_numbers)
			subsection = 0
			number = page_number
		elif (level == page_level + 1 and page_number and "." not in page_number
			and page_number not in parent_numbers):
			subsection += 1
			number = f"{page_number}.{subsection}"
		else:
			return match[0]
		if not number:
			return match[0]
		title = match[2]
		attributes = re.search(r"\s+\{([^{}]*)\}\s*$", title)
		if attributes is None:
			title += f" {{#{anchor}}}"
		elif not re.search(r"(?:^|\s)#", attributes[1]):
			title = title[:attributes.start()] + f" {{#{anchor} {attributes[1].strip()}}}"
		return f"{match[1]} {number} {title}"

	return HEADING.sub(prefix_heading, source)


#============================================
def parent_numbers(numbers: dict[pathlib.Path, str]) -> set[str]:
	"""Identify chapters whose subsections are separate manifest pages."""
	return {number.split(".")[0] for number in numbers.values() if "." in number}
