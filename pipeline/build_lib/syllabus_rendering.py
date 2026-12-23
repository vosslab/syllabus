"""Render, validate, and publish complete syllabus artifacts."""

# Standard Library
import os
import re
import sys
import html
import shutil
import pathlib
import zipfile
import subprocess
import urllib.parse
import importlib.util
import xml.etree.ElementTree

# PIP3 modules
import docx
import pypdf
import markdown
import PIL.Image
import docx.enum.table
import docx.enum.text
import docx.oxml
import docx.oxml.ns
import docx.shared
import markdown.treeprocessors

# local repo modules
import build_lib.syllabus_model
import build_lib.syllabus_content
import build_lib.table_layouts
import build_lib.terms


# Generated public artifacts are documents, never executable server-side content (ASVS 5.3.1).
MANAGED_DOWNLOAD_SUFFIXES = {".docx", ".pdf"}
PDF_SIZE_LIMIT_BYTES = 1_048_576
PDF_IMAGE_PPI = 300
PDF_JPEG_CLASSES = {"instructor-portrait", "ai-forklift"}


#============================================
def mark_table_header(row: object) -> None:
	"""Mark one DOCX row as a repeating semantic table header."""
	properties = row._tr.get_or_add_trPr()
	if properties.find(docx.oxml.ns.qn("w:tblHeader")) is None:
		header = docx.oxml.OxmlElement("w:tblHeader")
		header.set(docx.oxml.ns.qn("w:val"), "true")
		properties.append(header)
	return None


#============================================
def format_table_header(row: object) -> None:
	"""Make table headers distinct through both bold text and light shading."""
	mark_table_header(row)
	emphasize_table_row(row)
	return None


#============================================
def emphasize_table_row(row: object) -> None:
	"""Give totals the header's appearance without making them repeating headers."""
	for cell in row.cells:
		cell_properties = cell._tc.get_or_add_tcPr()
		shading = cell_properties.find(docx.oxml.ns.qn("w:shd"))
		if shading is None:
			shading = docx.oxml.OxmlElement("w:shd")
			cell_properties.append(shading)
		shading.set(docx.oxml.ns.qn("w:fill"), "E6E6E6")
		for paragraph in cell.paragraphs:
			for run in paragraph.runs:
				run.bold = True
	return None


#============================================
def prevent_row_split(row: object) -> None:
	"""Keep a DOCX table row from splitting across pages."""
	properties = row._tr.get_or_add_trPr()
	if properties.find(docx.oxml.ns.qn("w:cantSplit")) is None:
		cant_split = docx.oxml.OxmlElement("w:cantSplit")
		properties.append(cant_split)
	return None


#============================================
def configure_docx_table_widths(
	table: object,
	document: object,
	layout_profile: build_lib.table_layouts.TableLayout,
) -> None:
	"""Apply the shared content-derived column layout to one Word table."""
	if not table.rows:
		return None
	section = document.sections[0]
	usable_width = section.page_width - section.left_margin - section.right_margin
	table_width = usable_width
	if layout_profile.is_compact:
		average_character_width = docx.shared.Pt(6.5)
		table_width = min(
			usable_width,
			average_character_width * layout_profile.minimum_width_ch,
		)
	table.autofit = False
	table.alignment = docx.enum.table.WD_TABLE_ALIGNMENT.LEFT
	properties = table._tbl.tblPr
	layout = properties.find(docx.oxml.ns.qn("w:tblLayout"))
	if layout is None:
		layout = docx.oxml.OxmlElement("w:tblLayout")
		properties.append(layout)
	layout.set(docx.oxml.ns.qn("w:type"), "fixed")
	for column_index, percentage in enumerate(layout_profile.column_percentages):
		column_width = table_width * percentage // 100
		table.columns[column_index].width = column_width
		for cell in table.columns[column_index].cells:
			cell.width = column_width
	return None


#============================================
def compact_docx_calendar_dates(table: object) -> None:
	"""Give the Date column's weekday, month, and day more room in Word."""
	for cell in table.columns[0].cells:
		properties = cell._tc.get_or_add_tcPr()
		margins = properties.find(docx.oxml.ns.qn("w:tcMar"))
		if margins is None:
			margins = docx.oxml.OxmlElement("w:tcMar")
			properties.insert_element_before(
				margins, "w:textDirection", "w:tcFitText", "w:vAlign", "w:hideMark",
			)
		for edge in ("w:left", "w:right"):
			margin = margins.find(docx.oxml.ns.qn(edge))
			if margin is None:
				margin = docx.oxml.OxmlElement(edge)
				margins.append(margin)
			margin.set(docx.oxml.ns.qn("w:w"), "30")
			margin.set(docx.oxml.ns.qn("w:type"), "dxa")
	return None


def merge_docx_schedule_exam_cells(table: object, headers: tuple[str, ...]) -> None:
	"""Span bold exam milestones across the Topic and Quiz columns in Word."""
	if len(headers) != 5 or headers[2:4] != ("Topic", "Quiz"):
		return None
	for row in table.rows[1:]:
		topic_cell = row.cells[2]
		quiz_cell = row.cells[3]
		has_bold_milestone = any(
			run.bold and run.text.strip()
			for paragraph in topic_cell.paragraphs
			for run in paragraph.runs
		)
		if not has_bold_milestone or quiz_cell.text.strip():
			continue
		quiz_cell.text = ""
		merged_cell = topic_cell.merge(quiz_cell)
		trailing_paragraph = merged_cell.paragraphs[-1]
		if not trailing_paragraph.text:
			trailing_paragraph._element.getparent().remove(trailing_paragraph._element)
	return None


#============================================
def shade_docx_cell(cell: object, fill: str) -> None:
	"""Apply one validated six-digit fill color to a Word table cell."""
	cell_properties = cell._tc.get_or_add_tcPr()
	shading = cell_properties.find(docx.oxml.ns.qn("w:shd"))
	if shading is None:
		shading = docx.oxml.OxmlElement("w:shd")
		cell_properties.append(shading)
	shading.set(docx.oxml.ns.qn("w:fill"), fill)
	return None


#============================================
def format_docx_schedule_label(cell: object, fill: str | None = None) -> None:
	"""Center and emphasize a grouped schedule label or milestone."""
	cell.vertical_alignment = docx.enum.table.WD_CELL_VERTICAL_ALIGNMENT.CENTER
	if fill is not None:
		shade_docx_cell(cell, fill)
	for paragraph in cell.paragraphs:
		paragraph.alignment = docx.enum.text.WD_ALIGN_PARAGRAPH.CENTER
		for run in paragraph.runs:
			run.bold = True
	return None


#============================================
def merge_docx_schedule_stage_cells(table: object, headers: tuple[str, ...]) -> None:
	"""Mirror BIOL 480 stage row groups and non-meeting milestones in Word."""
	if headers != build_lib.table_layouts.STAGED_SCHEDULE_HEADERS:
		return None
	row_details = []
	for row in table.rows[1:]:
		week_text = row.cells[0].text.strip()
		stage_text = row.cells[2].text.strip()
		assign_text = row.cells[4].text.strip()
		assignments_due_text = row.cells[5].text.strip()
		if stage_text not in build_lib.table_layouts.SCHEDULE_STAGE_KEYS:
			raise ValueError(f"Unregistered schedule stage: {stage_text}")
		if week_text == "-" and assign_text == "-" and assignments_due_text == "-":
			milestone_text = row.cells[3].text
			row.cells[4].text = ""
			row.cells[5].text = ""
			milestone_cell = row.cells[3].merge(row.cells[5])
			milestone_cell.text = milestone_text
			format_docx_schedule_label(milestone_cell, "E6E6E6")
		row_details.append((row, stage_text))

	group_start = 0
	while group_start < len(row_details):
		group_end = group_start + 1
		stage_text = row_details[group_start][1]
		while group_end < len(row_details) and row_details[group_end][1] == stage_text:
			group_end += 1
		first_cell = row_details[group_start][0].cells[2]
		for row, _stage_text in row_details[group_start + 1:group_end]:
			row.cells[2].text = ""
		merged_cell = first_cell.merge(row_details[group_end - 1][0].cells[2])
		merged_cell.text = stage_text
		format_docx_schedule_label(merged_cell)
		group_start = group_end
	return None


#============================================
def set_document_language(document: object, language_code: str) -> None:
	"""Set the proofing language on paragraph and character styles."""
	for style in document.styles:
		run_properties = style.element.get_or_add_rPr()
		language = run_properties.find(docx.oxml.ns.qn("w:lang"))
		if language is None:
			language = docx.oxml.OxmlElement("w:lang")
			run_properties.append(language)
		language.set(docx.oxml.ns.qn("w:val"), language_code)
	return None


#============================================
def append_word_field(paragraph: object, instruction_text: str, fallback_text: str) -> None:
	"""Append one standard Word field with a readable fallback value."""
	run = paragraph.add_run()
	field_begin = docx.oxml.OxmlElement("w:fldChar")
	field_begin.set(docx.oxml.ns.qn("w:fldCharType"), "begin")
	instruction = docx.oxml.OxmlElement("w:instrText")
	instruction.set(docx.oxml.ns.qn("xml:space"), "preserve")
	instruction.text = f" {instruction_text} "
	field_separator = docx.oxml.OxmlElement("w:fldChar")
	field_separator.set(docx.oxml.ns.qn("w:fldCharType"), "separate")
	fallback = docx.oxml.OxmlElement("w:t")
	fallback.text = fallback_text
	field_end = docx.oxml.OxmlElement("w:fldChar")
	field_end.set(docx.oxml.ns.qn("w:fldCharType"), "end")
	for element in (field_begin, instruction, field_separator, fallback, field_end):
		run._r.append(element)
	return None


#============================================
def configure_docx_footer(
	document: object,
	manifest: build_lib.syllabus_model.SyllabusManifest,
) -> None:
	"""Add course, current-section, and Page X of Y fields to every footer."""
	for section in document.sections:
		footer = section.footer
		footer.paragraphs[0].clear()
		footer.paragraphs[0].paragraph_format.space_after = docx.shared.Pt(0)
		usable_width = section.page_width - section.left_margin - section.right_margin
		table = footer.add_table(rows=1, cols=3, width=usable_width)
		table.autofit = False
		cell_width = usable_width // 3
		for cell in table.rows[0].cells:
			cell.width = cell_width
		borders = docx.oxml.OxmlElement("w:tblBorders")
		for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
			border = docx.oxml.OxmlElement(f"w:{edge}")
			border.set(docx.oxml.ns.qn("w:val"), "nil")
			borders.append(border)
		table._tbl.tblPr.append(borders)
		left, center, right = [cell.paragraphs[0] for cell in table.rows[0].cells]
		left.alignment = docx.enum.text.WD_ALIGN_PARAGRAPH.LEFT
		left.add_run(f"{manifest.course_code} - {manifest.term}")
		center.alignment = docx.enum.text.WD_ALIGN_PARAGRAPH.CENTER
		append_word_field(center, 'STYLEREF "Heading 2"', "Current section")
		right.alignment = docx.enum.text.WD_ALIGN_PARAGRAPH.RIGHT
		right.add_run("Page ")
		append_word_field(right, "PAGE", "1")
		right.add_run(" of ")
		append_word_field(right, "NUMPAGES", "1")
		for paragraph in (left, center, right):
			paragraph.paragraph_format.space_after = docx.shared.Pt(0)
			for run in paragraph.runs:
				run.font.name = "Arial"
				run.font.size = docx.shared.Pt(8)
	settings = document.settings.element
	update_fields = settings.find(docx.oxml.ns.qn("w:updateFields"))
	if update_fields is None:
		update_fields = docx.oxml.OxmlElement("w:updateFields")
		settings.append(update_fields)
	update_fields.set(docx.oxml.ns.qn("w:val"), "true")
	return None


#============================================
def configure_docx_contents(
	document: object,
	page_reference_aliases: dict[str, str],
	numbered_sections: bool,
) -> None:
	"""Format the front contents and attach page references to its links."""
	contents_started = False
	usable_width = (
		document.sections[0].page_width
		- document.sections[0].left_margin
		- document.sections[0].right_margin
	)
	for paragraph in document.paragraphs:
		if paragraph.style.name == "Heading 1" and paragraph.text.strip() == "Contents":
			contents_started = True
			continue
		if not contents_started:
			continue
		if paragraph.style.name.startswith("Heading "):
			if numbered_sections:
				paragraph.paragraph_format.page_break_before = True
			break
		hyperlink = paragraph._p.find(docx.oxml.ns.qn("w:hyperlink"))
		if hyperlink is None:
			continue
		anchor = hyperlink.get(docx.oxml.ns.qn("w:anchor"))
		if not anchor:
			continue
		if numbered_sections:
			# The link text already carries the section number.
			paragraph._p.get_or_add_pPr()._remove_numPr()
		page_anchor = page_reference_aliases.get(anchor, anchor)
		paragraph.paragraph_format.tab_stops.add_tab_stop(
			usable_width,
			docx.enum.text.WD_TAB_ALIGNMENT.RIGHT,
			docx.enum.text.WD_TAB_LEADER.DOTS,
		)
		paragraph.add_run("\t")
		append_word_field(paragraph, f"PAGEREF {page_anchor} \\h", "1")
	return None


#============================================
def postprocess_docx(
	docx_path: pathlib.Path,
	manifest: build_lib.syllabus_model.SyllabusManifest,
) -> None:
	"""Apply metadata, language, and table accessibility properties."""
	document = docx.Document(docx_path)
	document.core_properties.title = f"{manifest.course_code}: {manifest.title} - {manifest.term}"
	document.core_properties.author = manifest.author
	document.core_properties.subject = "Complete course syllabus"
	document.core_properties.language = manifest.language
	set_document_language(document, manifest.language)
	configure_docx_footer(document, manifest)
	term_dir = manifest.path.parent.parent.name
	page_reference_aliases = {}
	if term_dir == "fall_2026":
		# Preserve the two same-page aliases used by the frozen Fall Word documents.
		page_reference_aliases = {
			"course-details": "course-overview",
			"student-resources": "academic-progress-and-learning",
		}
	configure_docx_contents(document, page_reference_aliases, term_dir in build_lib.terms.NUMBERED_TERMS)
	tables_with_content = []
	for table in document.tables:
		table.style = "Table"
		if not table.rows:
			continue
		headers = tuple(cell.text.strip() for cell in table.rows[0].cells)
		body_rows = tuple(
			tuple(cell.text.strip() for cell in row.cells)
			for row in table.rows[1:]
		)
		tables_with_content.append((table, headers, body_rows))
	layout_profiles = build_lib.table_layouts.calculate_shared_table_layouts(
		tuple(
			(headers, body_rows)
			for _table, headers, body_rows in tables_with_content
		)
	)
	for (table, headers, body_rows), layout_profile in zip(
		tables_with_content,
		layout_profiles,
		strict=True,
	):
		configure_docx_table_widths(table, document, layout_profile)
		if layout_profile.profile == "point-plan":
			for row, cells in zip(table.rows[1:], body_rows, strict=True):
				if cells[0].lower().endswith("total"):
					emphasize_table_row(row)
		merge_docx_schedule_exam_cells(table, headers)
		merge_docx_schedule_stage_cells(table, headers)
		format_table_header(table.rows[0])
		if term_dir == build_lib.terms.ACTIVE_TERM_DIRECTORY and layout_profile.profile == "important-dates":
			compact_docx_calendar_dates(table)
		for row in table.rows:
			prevent_row_split(row)
	document.save(docx_path)
	return None


#============================================
def audit_docx_structure(
	docx_path: pathlib.Path,
	manifest: build_lib.syllabus_model.SyllabusManifest,
) -> None:
	"""Report non-blocking DOCX accessibility findings."""
	document = docx.Document(docx_path)
	accessibility_findings = []
	expected_title = f"{manifest.course_code}: {manifest.title} - {manifest.term}"
	if document.core_properties.title != expected_title:
		accessibility_findings.append("missing expected document title metadata")
	if document.core_properties.language != manifest.language:
		accessibility_findings.append("missing expected document language metadata")
	heading_paragraphs = [
		paragraph
		for paragraph in document.paragraphs
		if paragraph.style.name.startswith("Heading ")
	]
	if not heading_paragraphs:
		accessibility_findings.append("no semantic heading styles found")
	if not document.tables:
		accessibility_findings.append("no semantic tables found")
	for table in document.tables:
		header_properties = table.rows[0]._tr.get_or_add_trPr()
		if header_properties.find(docx.oxml.ns.qn("w:tblHeader")) is None:
			accessibility_findings.append("table is missing a repeating header row")
	for finding in accessibility_findings:
		print(f"Accessibility advisory: {docx_path}: {finding}")
	return None


#============================================
def verify_docx_output(
	docx_path: pathlib.Path,
	manifest: build_lib.syllabus_model.SyllabusManifest,
) -> None:
	"""Require a readable DOCX package containing every manifest section."""
	document = docx.Document(docx_path)
	paragraph_text = "\n".join(paragraph.text for paragraph in document.paragraphs)
	build_lib.syllabus_content.verify_required_section_titles(
		paragraph_text,
		manifest,
		docx_path,
	)
	combined_markdown = build_lib.syllabus_content.compose_markdown(manifest)
	build_lib.syllabus_content.validate_markdown_tables(combined_markdown, str(manifest.path))
	expected_table_count = build_lib.syllabus_content.count_markdown_tables(combined_markdown)
	if len(document.tables) != expected_table_count:
		raise RuntimeError(
			f"{docx_path}: expected {expected_table_count} tables, found {len(document.tables)}"
		)
	return None


#============================================
def run_pandoc_docx(
	markdown_path: pathlib.Path,
	docx_path: pathlib.Path,
	reference_path: pathlib.Path,
	docx_filter_paths: tuple[pathlib.Path, ...],
	manifest: build_lib.syllabus_model.SyllabusManifest,
) -> None:
	"""Generate one complete DOCX through Pandoc."""
	# ASVS 1.2.5: pass trusted paths and metadata as an argument list without a shell.
	command = [
		"pandoc",
		str(markdown_path),
		"--from=markdown+pipe_tables-implicit_figures",
		"--to=docx",
		f"--resource-path={manifest.path.parent}",
		f"--reference-doc={reference_path}",
	]
	for filter_path in docx_filter_paths:
		command.append(f"--lua-filter={filter_path}")
	command.extend(
		(
			f"--metadata=title:{manifest.course_code}: {manifest.title}",
			f"--metadata=subtitle:{manifest.term}",
			f"--metadata=author:{manifest.author}",
			f"--metadata=lang:{manifest.language}",
			f"--output={docx_path}",
		)
	)
	subprocess.run(command, check=True)
	return None


#============================================
def run_markdown_html(
	markdown_text: str,
	html_path: pathlib.Path,
	stylesheet_path: pathlib.Path,
	manifest: build_lib.syllabus_model.SyllabusManifest,
	extensions: tuple[str, ...],
	extension_configs: dict[str, dict[object, object]],
) -> None:
	"""Render semantic standalone HTML with the site's Markdown extension stack."""
	build_lib.syllabus_content.validate_markdown_tables(markdown_text, str(manifest.path))
	converter = markdown.Markdown(
		extensions=list(extensions),
		extension_configs=extension_configs,
		output_format="html5",
	)
	# Read the document width after Markdown applies each image's attribute list.
	images = PdfImageTreeprocessor(manifest, html_path.parent)
	converter.treeprocessors.register(images, "syllabus_pdf_images", 4)
	body_html = converter.convert(markdown_text)
	expected_table_count = build_lib.syllabus_content.count_markdown_tables(markdown_text)
	rendered_table_count = body_html.count("<table")
	if rendered_table_count != expected_table_count:
		raise RuntimeError(
			f"{html_path}: expected {expected_table_count} tables, found {rendered_table_count}"
		)
	document_title = f"{manifest.course_code}: {manifest.title} - {manifest.term}"
	# ASVS 1.1.2 and 1.2.1: escape metadata at the final HTML rendering boundary.
	escaped_title = html.escape(document_title)
	escaped_course_title = html.escape(f"{manifest.course_code}: {manifest.title}")
	escaped_short_name = html.escape(manifest.short_name, quote=True)
	escaped_term = html.escape(manifest.term)
	escaped_author = html.escape(manifest.author)
	escaped_language = html.escape(manifest.language, quote=True)
	# ASVS 1.1.2 and 1.2.1: escape the allowlisted CSS token at the HTML boundary.
	escaped_course_color = html.escape(manifest.course_color, quote=True)
	document = "\n".join(
		[
			"<!doctype html>",
			f'<html lang="{escaped_language}">',
			"<head>",
			'<meta charset="utf-8">',
			f'<base href="{manifest.path.parent.as_uri()}/">',
			f"<title>{escaped_title}</title>",
			f'<meta name="author" content="{escaped_author}">',
			f'<link rel="stylesheet" href="{stylesheet_path.as_uri()}">',
			"</head>",
			(
				'<body class="syllabus-document" '
				f'style="--syllabus-page-accent: {escaped_course_color}">'
			),
			'<header id="title-block-header">',
			f'<h1 data-course-short-name="{escaped_short_name}">{escaped_course_title}</h1>',
			f'<p class="subtitle">{escaped_term}</p>',
			f'<p class="author">{escaped_author}</p>',
			"</header>",
			'<main id="syllabus-content">',
			body_html,
			"</main>",
			"</body>",
			"</html>",
			"",
		]
	)
	html_path.write_text(document, encoding="utf-8")
	return None


#============================================
def pdf_image_pixel_width(document_width: str) -> int:
	"""Convert the same physical units as the DOCX image filter to a PDF pixel budget."""
	units_per_inch = {"in": 1, "cm": 2.54, "mm": 25.4, "pt": 72}
	match = re.fullmatch(r"([0-9]+\.?[0-9]*)(in|cm|mm|pt)", document_width)
	if match is None or float(match[1]) <= 0:
		raise ValueError(f"Invalid data-document-width: {document_width!r}")
	width_inches = float(match[1]) / units_per_inch[match[2]]
	pixels = max(1, round(width_inches * PDF_IMAGE_PPI))
	return pixels


#============================================
class PdfImageTreeprocessor(markdown.treeprocessors.Treeprocessor):
	"""Make PDF-only JPEGs for the two continuous-tone illustrations."""

	def __init__(
		self,
		manifest: build_lib.syllabus_model.SyllabusManifest,
		temporary_dir: pathlib.Path,
	) -> None:
		super().__init__()
		self.course_dir = manifest.path.parent
		self.docs_root = manifest.docs_root.resolve()
		self.image_dir = temporary_dir / "pdf_images"

	def run(self, root: xml.etree.ElementTree.Element) -> xml.etree.ElementTree.Element:
		"""Resize before encoding to avoid a second lossy compression of the portrait."""
		for image in root.iter("img"):
			if PDF_JPEG_CLASSES.isdisjoint(image.get("class", "").split()):
				continue
			url = urllib.parse.urlsplit(image.attrib["src"])
			if url.scheme or url.netloc or url.query or url.fragment:
				continue
			path = pathlib.Path(urllib.parse.unquote(url.path))
			source = (self.course_dir / path).resolve()
			if path.is_absolute() or not source.is_relative_to(self.docs_root):
				continue
			# Reuse an illustration at the same width across the complete course exports.
			width = pdf_image_pixel_width(image.attrib["data-document-width"])
			output = self.image_dir / source.relative_to(self.docs_root)
			output = output.with_name(f"{source.name}.{width}.jpg")
			if not output.is_file():
				output.parent.mkdir(parents=True, exist_ok=True)
				with PIL.Image.open(source) as original:
					illustration = original.convert("RGB")
					illustration.thumbnail((width, illustration.height), PIL.Image.Resampling.LANCZOS)
					illustration.save(output, format="JPEG", quality=85, optimize=True, progressive=True)
			image.set("src", output.as_uri())
		return root


#============================================
def run_weasyprint_pdf(
	html_path: pathlib.Path,
	pdf_path: pathlib.Path,
) -> None:
	"""Render standalone syllabus HTML directly to a tagged PDF."""
	# ASVS 1.2.5: pass trusted staged artifact paths without shell interpolation.
	command = [
		sys.executable,
		"-m",
		"weasyprint",
		"--pdf-tags",
		"--dpi",
		str(PDF_IMAGE_PPI),
		str(html_path),
		str(pdf_path),
	]
	subprocess.run(command, check=True)
	if not pdf_path.is_file():
		raise RuntimeError(f"WeasyPrint did not create {pdf_path}")
	return None


#============================================
def verify_pdf_output(
	pdf_path: pathlib.Path,
	manifest: build_lib.syllabus_model.SyllabusManifest,
) -> None:
	"""Require a usable PDF and report non-blocking accessibility findings."""
	pdf_size = pdf_path.stat().st_size
	if pdf_size >= PDF_SIZE_LIMIT_BYTES:
		raise RuntimeError(
			f"{pdf_path}: PDF is {pdf_size:,} bytes; complete syllabus PDFs must be under 1 MiB. "
			"Reduce the size of embedded images or other PDF resources."
		)
	# ASVS 1.2.5: invoke fixed local tools with a validated generated artifact path.
	metadata = subprocess.run(
		["pdfinfo", str(pdf_path)],
		check=True,
		capture_output=True,
		text=True,
	).stdout
	if re.search(r"^Page size:\s+612 x 792 pts", metadata, re.MULTILINE) is None:
		raise RuntimeError(f"{pdf_path}: PDF is not US letter size")
	reader = pypdf.PdfReader(pdf_path)
	if not reader.pages:
		raise RuntimeError(f"{pdf_path}: PDF contains no pages")
	text_content = subprocess.run(
		["pdftotext", str(pdf_path), "-"],
		check=True,
		capture_output=True,
		text=True,
	).stdout
	if len(text_content.strip()) < 100:
		raise RuntimeError(f"{pdf_path}: PDF does not contain enough selectable text")
	build_lib.syllabus_content.verify_required_section_titles(text_content, manifest, pdf_path)
	build_lib.syllabus_content.scan_text_for_secrets(text_content, str(pdf_path))
	accessibility_findings = []
	if re.search(r"^Tagged:\s+yes\s*$", metadata, re.MULTILINE | re.IGNORECASE) is None:
		accessibility_findings.append("PDF is not tagged")
	if not reader.outline:
		accessibility_findings.append("PDF has no heading bookmarks")
	for finding in accessibility_findings:
		print(f"Accessibility advisory: {pdf_path}: {finding}")
	return None


#============================================
def scan_docx_for_secrets(docx_path: pathlib.Path) -> None:
	"""Scan all XML text stored in one generated DOCX."""
	with zipfile.ZipFile(docx_path) as archive:
		xml_parts = []
		for member_name in archive.namelist():
			if member_name.endswith(".xml"):
				xml_parts.append(archive.read(member_name).decode("utf-8", errors="replace"))
	combined_xml = "\n".join(xml_parts)
	build_lib.syllabus_content.scan_text_for_secrets(combined_xml, str(docx_path))
	return None


#============================================
def check_tools() -> None:
	"""Require the lightweight document tools needed for complete exports."""
	for tool_name in ("pandoc", "pdfinfo", "pdftotext"):
		if shutil.which(tool_name) is None:
			raise RuntimeError(f"Required export tool is not installed: {tool_name}")
	if importlib.util.find_spec("weasyprint") is None:
		raise RuntimeError("Required PDF renderer is missing: install pip_requirements.txt")
	return None


#============================================
def publish_downloads(
	staged_downloads_dir: pathlib.Path,
	downloads_dir: pathlib.Path,
	expected_names: set[str],
) -> None:
	"""Publish one completely validated managed download set."""
	staged_paths = tuple(
		path
		for path in sorted(staged_downloads_dir.iterdir())
		if path.is_file() and path.suffix.lower() in MANAGED_DOWNLOAD_SUFFIXES
	)
	staged_names = {path.name for path in staged_paths}
	if staged_names != expected_names:
		raise RuntimeError(
			f"Staged downloads do not match the manifest set: {sorted(staged_names)}"
		)
	downloads_dir.mkdir(parents=True, exist_ok=True)
	# ASVS 2.3.3: validate the complete staged set before replacing published files.
	# ASVS 5.3.2: output names come only from validated manifest download basenames.
	for staged_path in staged_paths:
		final_path = downloads_dir / staged_path.name
		os.replace(staged_path, final_path)
	for artifact_path in downloads_dir.iterdir():
		if (
			artifact_path.is_file()
			and artifact_path.suffix.lower() in MANAGED_DOWNLOAD_SUFFIXES
			and artifact_path.name not in expected_names
		):
			artifact_path.unlink()
	return None


#============================================
def build_one_syllabus(
	manifest: build_lib.syllabus_model.SyllabusManifest,
	downloads_dir: pathlib.Path,
	reference_path: pathlib.Path,
	docx_filter_paths: tuple[pathlib.Path, ...],
	pdf_stylesheet_path: pathlib.Path,
	markdown_extensions: tuple[str, ...],
	markdown_extension_configs: dict[str, dict[object, object]],
	temporary_dir: pathlib.Path,
) -> tuple[pathlib.Path, pathlib.Path]:
	"""Build sibling DOCX and PDF outputs from one composed Markdown source."""
	combined_markdown = build_lib.syllabus_content.compose_markdown(manifest)
	docx_markdown_path = temporary_dir / f"{manifest.download_basename}_docx.md"
	docx_markdown = build_lib.syllabus_content.normalize_admonitions(combined_markdown)
	docx_markdown_path.write_text(docx_markdown, encoding="utf-8")
	docx_path = downloads_dir / f"{manifest.download_basename}.docx"
	run_pandoc_docx(
		docx_markdown_path,
		docx_path,
		reference_path,
		docx_filter_paths,
		manifest,
	)
	postprocess_docx(docx_path, manifest)
	verify_docx_output(docx_path, manifest)
	audit_docx_structure(docx_path, manifest)
	scan_docx_for_secrets(docx_path)
	html_path = temporary_dir / f"{manifest.download_basename}.html"
	run_markdown_html(
		combined_markdown,
		html_path,
		pdf_stylesheet_path,
		manifest,
		markdown_extensions,
		markdown_extension_configs,
	)
	pdf_path = downloads_dir / f"{manifest.download_basename}.pdf"
	run_weasyprint_pdf(html_path, pdf_path)
	verify_pdf_output(pdf_path, manifest)
	pdf_size_kib = pdf_path.stat().st_size / 1024
	print(f"Built {docx_path.name} and {pdf_path.name} ({pdf_size_kib:.0f} KiB)")
	outputs = (docx_path, pdf_path)
	return outputs
