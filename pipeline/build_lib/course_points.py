"""Read configured public points sheets and render their student tables."""

# Standard Library
import io
import re
import csv
import dataclasses

# local repo modules
import build_lib.google_sheets
import build_lib.markdown_text
import build_lib.syllabus_content


USER_AGENT = "vosslab-syllabus-points-sync/1.0"
POINTS_SHEETS = {
	"fall_2026": {
		"biostats": ("1QnkZUQOxF_icSCom_2DSb6THRvEtwMzA9vwaFCmpD6s", 1077616832),
		"genetics": ("1rzb04rzq0gjBIh_rl2rxcES9AWGwTDyYkY7vFwWhhJY", 1325012934),
		"biotech": ("15gkJ04gYsoFzWyv3PVHS8lkEFh92vMpVFZ_gSakXegU", 1077616832),
	},
}
EXPECTED_HEADERS = {
	"biostats": (
		"biol 318/418 \u2022 fall 2026", "points", "318 %", "418 %", "your points", "grading status",
	),
	"genetics": ("item", "possible points", "% of total", "your points", "grading status"),
	"biotech": ("", "item name", "possible points", "% of total", "your points", "grading status"),
}
MAX_ROWS = 200


@dataclasses.dataclass(frozen=True)
class PointRow:
	"""One public assessment, category subtotal, or extra-credit allowance."""

	label: str
	points: int
	applies: tuple[bool, ...]
	subtotal: bool = False


#============================================
def read_rows(course: str, csv_text: str) -> list[list[str]]:
	"""Recognize the course template and discard both non-public columns at input."""
	reader = csv.reader(io.StringIO(csv_text, newline=""))
	normalize = build_lib.markdown_text.normalize_spreadsheet_cell
	header = tuple(normalize(value).lower() for value in next(reader, []))
	# ASVS 2.1.1: a gradebook or a worksheet with added student columns is not a points table.
	if header != EXPECTED_HEADERS[course]:
		raise ValueError(f"{course}: unexpected points sheet columns")
	rows = []
	for line, cells in enumerate(reader, start=2):
		if not any(cell.strip() for cell in cells):
			continue
		if len(cells) != len(header) or len(rows) >= MAX_ROWS:
			raise ValueError(f"{course}: unexpected points sheet dimensions at row {line}")
		# Never publish the contents of Your points or the instructor's grading status.
		row = [normalize(cell) for cell in cells[:-2]]
		point_column = 2 if course == "biotech" else 1
		if not re.fullmatch(r"[0-9]{1,6}", row[point_column]):
			raise ValueError(f"{course}: expected whole points at row {line}")
		rows.append(row)
	if not rows:
		raise ValueError(f"{course}: empty points sheet")
	return rows


#============================================
def category_subtotals(rows: list[list[str]]) -> set[int]:
	"""Check each BIOL 480 category against its following indented assessments."""
	subtotals = set()
	parent = None
	sum_points = 0
	for index, (category, item, points, _share) in enumerate(rows):
		if bool(category) == bool(item):
			raise ValueError("biotech: expected one category or item name per row")
		if category:
			parent = index
			sum_points = 0
			continue
		if parent is None:
			raise ValueError("biotech: item without a parent category")
		subtotals.add(parent)
		sum_points += int(points)
		if index + 1 == len(rows) or rows[index + 1][0]:
			if sum_points != int(rows[parent][2]):
				raise ValueError(f"biotech: check the subtotal for {rows[parent][0]}")
	return subtotals


#============================================
def parse_rows(course: str, rows: list[list[str]]) -> tuple[list[PointRow], tuple[int, ...]]:
	"""Reconcile the published totals with individual items and section eligibility."""
	sections = ("BIOL 318", "BIOL 418") if course == "biostats" else ("Total",)
	totals = [0] * len(sections)
	declared = {}
	entries = []
	subtotals = category_subtotals(rows) if course == "biotech" else set()
	for index, row in enumerate(rows):
		subtotal = index in subtotals
		if course == "biotech":
			category, item, points, share = row
			label = category or item
			shares = [share]
		else:
			label, points, *shares = row
		if not label or len(label) > 180:
			raise ValueError(f"{course}: missing or oversized assessment name")
		value = int(points)
		total_name = label.split("\u2022")[0].strip()
		if label.lower() == "total" or (
			total_name in sections and label.lower().endswith("total")
		):
			key = "Total" if label.lower() == "total" else total_name
			if key in declared:
				raise ValueError(f"{course}: duplicate total for {key}")
			declared[key] = value
			continue
		# A blank BIOL 318 percentage excludes the graduate-only assessment.
		applies = tuple(bool(share) for share in shares)
		if not any(applies) or any(
			share and not re.fullmatch(r"[0-9]+(?:\.[0-9]+)?%", share) for share in shares
		):
			raise ValueError(f"{course}: check the percentage cells for {label}")
		if label.lower().startswith("extra credit"):
			# The worksheet's asterisk refers to a footnote outside the student table.
			label = "Extra credit (outside the total)"
		elif not subtotal:
			for column, included in enumerate(applies):
				if included:
					totals[column] += value
		entries.append(PointRow(label, value, applies, subtotal))
	for index, section in enumerate(sections):
		if not totals[index] or declared.get(section) != totals[index]:
			raise ValueError(
				f"{course}: {section} items add to {totals[index]}, sheet total is "
				f"{declared.get(section)}. Check the source before publishing."
			)
	return entries, tuple(totals)


#============================================
def render_markdown(entries: list[PointRow], totals: tuple[int, ...]) -> str:
	"""Keep a blank column for students and display the share of each applicable total."""
	separate = len(totals) == 2
	share_headers = ("318 %", "418 %") if separate else ("Approximate share",)
	headers = ("Assessment", "Possible points", *share_headers, "Your points")
	lines = [
		"<!-- Generated by launchers/sync_calendars.py. Do not edit directly. -->",
		"",
		f"| {' | '.join(headers)} |",
		"| --- |" + " ---: |" * (len(headers) - 1),
	]
	for entry in entries:
		# ASVS 1.2.1: only the label is remote text. Markup and numeric cells are local.
		label = entry.label.replace("\u2022", "-").replace("\u00d7", "x").rstrip(":")
		label = build_lib.markdown_text.escape_markdown_cell(label)
		shares = [
			build_lib.syllabus_content.format_approximate_share(entry.points, total) if applies else ""
			for applies, total in zip(entry.applies, totals, strict=True)
		]
		cells = [label, str(entry.points), *shares]
		if entry.subtotal:
			cells = [f"**{cell}**" for cell in cells]
		lines.append(f"| {' | '.join(cells)} | |")
	if separate:
		lines.append(f"| **BIOL 318 total** | **{totals[0]}** | **100%** | | |")
		lines.append(f"| **BIOL 418 total** | **{totals[1]}** | | **100%** | |")
	else:
		lines.append(f"| **Total** | **{totals[0]}** | **100%** | |")
	return "\n".join(lines) + "\n"


#============================================
def prepare_output(term_directory: str, course: str) -> tuple[str, int]:
	"""Download one course's public points, without modifying the working tree."""
	try:
		sheet_id, gid = POINTS_SHEETS[term_directory][course]
	except KeyError:
		raise ValueError(f"No points worksheet is configured for {term_directory}/{course}") from None
	csv_text = build_lib.google_sheets.fetch_csv_text(sheet_id, USER_AGENT, gid=gid)
	entries, totals = parse_rows(course, read_rows(course, csv_text))
	return render_markdown(entries, totals), len(entries)
