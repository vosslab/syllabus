"""Build syllabus outputs and verify shared content and document links."""

# Standard Library
import pathlib
import zipfile
import subprocess
import html.parser
import urllib.parse

# PIP3 modules
import docx
import pypdf
import docx.opc.constants


INCLUDE_MARKER = "--8<--"


class HTMLTextParser(html.parser.HTMLParser):
	"""Collect text nodes from built HTML."""

	def __init__(self) -> None:
		super().__init__()
		self.parts: list[str] = []

	def handle_data(self, data: str) -> None:
		"""Collect one HTML text node."""
		self.parts.append(data)
		return None

	def get_text(self) -> str:
		"""Return normalized text from every collected node."""
		html_text = normalize_text(" ".join(self.parts))
		return html_text


#============================================
def get_repo_root() -> pathlib.Path:
	"""Return the repository root reported by Git."""
	completed = subprocess.run(
		["git", "rev-parse", "--show-toplevel"],
		check=True,
		capture_output=True,
		text=True,
	)
	repo_root = pathlib.Path(completed.stdout.strip())
	return repo_root


#============================================
def normalize_text(text_value: str) -> str:
	"""Collapse renderer-specific whitespace for cross-format comparisons."""
	normalized = " ".join(text_value.split())
	return normalized


#============================================
def read_site_text(html_path: pathlib.Path) -> str:
	"""Extract normalized text nodes from one built HTML page."""
	parser = HTMLTextParser()
	parser.feed(html_path.read_text(encoding="utf-8"))
	return parser.get_text()


#============================================
def read_docx_text(docx_path: pathlib.Path) -> str:
	"""Extract normalized paragraph and table text from one DOCX."""
	document = docx.Document(docx_path)
	parts = [paragraph.text for paragraph in document.paragraphs]
	for table in document.tables:
		for row in table.rows:
			for cell in row.cells:
				parts.extend(paragraph.text for paragraph in cell.paragraphs)
	combined = normalize_text(" ".join(parts))
	return combined


#============================================
def read_pdf_text(pdf_path: pathlib.Path) -> str:
	"""Extract normalized selectable text from one PDF through Poppler."""
	completed = subprocess.run(
		["pdftotext", str(pdf_path), "-"],
		check=True,
		capture_output=True,
		text=True,
	)
	text_content = normalize_text(completed.stdout)
	return text_content


#============================================
def read_docx_link_targets(docx_path: pathlib.Path) -> set[str]:
	"""Read outbound hyperlink relationships from one DOCX."""
	document = docx.Document(docx_path)
	targets = {
		relationship.target_ref
		for relationship in document.part.rels.values()
		if relationship.is_external
		and relationship.reltype == docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK
	}
	return targets


#============================================
def read_pdf_link_targets(pdf_path: pathlib.Path) -> set[str]:
	"""Read outbound URI actions from one PDF's hyperlink annotations."""
	reader = pypdf.PdfReader(pdf_path)
	targets = set()
	for page in reader.pages:
		for reference in page.annotations or []:
			annotation = reference.get_object()
			if annotation["/Subtype"] != "/Link" or "/A" not in annotation:
				continue
			action = annotation["/A"]
			if action["/S"] == "/URI":
				targets.add(str(action["/URI"]))
	return targets


#============================================
def verify_portable_links(artifact: pathlib.Path, targets: set[str]) -> None:
	"""Reject outbound links that depend on the repository filesystem."""
	for target in sorted(targets):
		url = urllib.parse.urlsplit(target)
		is_relative_link = not url.scheme and not url.netloc and bool(url.path)
		assert url.scheme != "file" and not is_relative_link, (
			f"{artifact}: local hyperlink {target!r}. Use a published URL or a document anchor."
		)
	return None


#============================================
def find_marker_files(root_path: pathlib.Path) -> list[str]:
	"""Return files whose built bytes still contain an include marker."""
	marker = INCLUDE_MARKER.encode("ascii")
	matches = []
	for candidate in sorted(root_path.rglob("*")):
		if candidate.is_file() and marker in candidate.read_bytes():
			matches.append(candidate.relative_to(root_path).as_posix())
	return matches


#============================================
def find_docx_marker_files(downloads_root: pathlib.Path) -> list[str]:
	"""Return DOCX packages whose XML text still contains an include marker."""
	marker = INCLUDE_MARKER.encode("ascii")
	matches = []
	for docx_path in sorted(downloads_root.glob("*.docx")):
		with zipfile.ZipFile(docx_path) as archive:
			contains_marker = any(
				member_name.endswith(".xml") and marker in archive.read(member_name)
				for member_name in archive.namelist()
			)
		if contains_marker:
			matches.append(docx_path.name)
	return matches


#============================================
def select_contact_sentence(fragment_path: pathlib.Path) -> str:
	"""Select one source sentence that should reach every output corpus."""
	fragment_text = fragment_path.read_text(encoding="utf-8")
	paragraph = fragment_text.split("## How to contact me", 1)[1].strip().split("\n\n", 1)[0]
	sentence = normalize_text(paragraph).split(". ", 1)[0] + "."
	return sentence


#============================================
def select_calendar_event(fragment_path: pathlib.Path) -> tuple[str, str]:
	"""Select a date and event from the term's calendar source."""
	for line in fragment_path.read_text(encoding="utf-8").splitlines():
		if not line.startswith("|") or line.startswith(("| Date |", "| --- |")):
			continue
		date, event, _category = (cell.strip() for cell in line.strip("|").split("|"))
		return normalize_text(date), normalize_text(event)
	raise ValueError(f"{fragment_path}: calendar contains no event rows")


#============================================
def verify_term_includes(repo_root: pathlib.Path, term: str, calendar_source: pathlib.Path) -> None:
	"""Verify shared content across formats and portable links in every syllabus."""
	docs_root = repo_root / "site_docs"
	shared_site = repo_root / "site" / term.lower() / "shared"
	calendar_evidence = select_calendar_event(calendar_source)
	contact_sentence = select_contact_sentence(
		docs_root / term.lower() / "shared" / "fragments" / "INSTRUCTOR_CONTACT_DETAILS.md"
	)
	contact_page = shared_site / "INSTRUCTOR_INFORMATION" / "index.html"
	assert contact_sentence in read_site_text(contact_page), f"Missing instructor content in {contact_page}"
	calendar_page = shared_site / "IMPORTANT_DATES" / "index.html"
	calendar_text = read_site_text(calendar_page)
	for evidence in calendar_evidence:
		assert evidence in calendar_text, f"Missing calendar content {evidence!r} in {calendar_page}"

	for suffix, extract_text, extract_links in (
		("docx", read_docx_text, read_docx_link_targets),
		("pdf", read_pdf_text, read_pdf_link_targets),
	):
		artifacts = sorted((docs_root / "downloads").glob(f"*-{term}-Syllabus.{suffix}"))
		assert artifacts, f"Missing {term} syllabus {suffix.upper()} files"
		for artifact in artifacts:
			artifact_text = extract_text(artifact)
			verify_portable_links(artifact, extract_links(artifact))
			assert INCLUDE_MARKER not in artifact_text, f"Unexpanded include in {artifact}"
			for evidence in (contact_sentence, *calendar_evidence):
				assert evidence in artifact_text, f"Missing shared content {evidence!r} in {artifact}"
	return None


#============================================
def main() -> None:
	"""Run the production export E2E and verify cross-format include evidence."""
	repo_root = get_repo_root()
	print("\n=== Build complete export and strict site ===")
	subprocess.run(
		["bash", "tests/e2e/e2e_syllabus_export.sh"],
		cwd=repo_root,
		check=True,
	)

	print("\n=== Inspect shared content and document links ===")
	docs_root = repo_root / "site_docs"
	site_marker_files = find_marker_files(repo_root / "site")
	docx_marker_files = find_docx_marker_files(docs_root / "downloads")
	assert not site_marker_files, f"Unexpanded site includes: {site_marker_files}"
	assert not docx_marker_files, f"Unexpanded DOCX includes: {docx_marker_files}"

	verify_term_includes(
		repo_root,
		"Spring_2027",
		docs_root / "generated" / "SPRING_2027_IMPORTANT_DATES.md",
	)
	verify_term_includes(
		repo_root,
		"Fall_2026",
		docs_root / "fall_2026" / "shared" / "fragments" / "archive" / "FALL_2026_IMPORTANT_DATES.md",
	)
	print("PASS: shared content is consistent across formats and document links are portable")
	return None


if __name__ == "__main__":
	main()
