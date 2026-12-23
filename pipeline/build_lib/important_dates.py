"""Parse and render registered university important-dates worksheets."""

# Standard Library
import io
import re
import csv
import datetime
import dataclasses

# local repo modules
import build_lib.google_sheets
import build_lib.markdown_text


SPREADSHEET_ID = "1YuK02ObBJgxFlQSLx0xtKdaLNBfuOgM466Hh6MRQczE"
USER_AGENT = "vosslab-syllabus-calendar-sync/1.0"
MAX_ROWS = 1_000
EXPECTED_HEADERS = ("date", "confirmed", "wk", "x", "event", "notes")
# Only adjust these exact Fall entries. A change to either the date or the title
# in Sheets supersedes the corresponding display correction.
FALL_EVENT_LABELS = {
	("2026-08-31", "First Day of Classes for Fall 2025"): "First day of fall classes",
	# Banner 202710 session 1 gives a full refund only BEFORE September 9.
	("2026-09-09", "Last Day to Drop a Class for Full Refund"): "First day of the 50% refund period",
	("2026-09-15", "Federal Attendence Reporting Due"): "Federal attendance reporting due",
	("2026-10-16", "Spring 2026 Schedule Goes Live"): "Spring schedule goes live",
	("2026-11-01", "Priority Registration Begins for Spring 2026 and Summer 2026"): (
		"Check priority registration dates for spring and summer (dates vary by student)"
	),
	("2026-11-14", "Spring 2026 Book orders are due"): "Spring book orders are due",
}
DATE_PATTERN = re.compile(
	r"^(Mon|Tue|Wed|Thu|Fri|Sat|Sun), "
	r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec) "
	r"([0-9]{2}), ([0-9]{4})$"
)
MONTH_NUMBERS = {
	"Jan": 1,
	"Feb": 2,
	"Mar": 3,
	"Apr": 4,
	"May": 5,
	"Jun": 6,
	"Jul": 7,
	"Aug": 8,
	"Sep": 9,
	"Oct": 10,
	"Nov": 11,
	"Dec": 12,
}
MONTH_ABBREVIATIONS = (
	"",
	"Jan",
	"Feb",
	"Mar",
	"Apr",
	"May",
	"Jun",
	"Jul",
	"Aug",
	"Sep",
	"Oct",
	"Nov",
	"Dec",
)
MONTH_NAMES = (
	"",
	"January",
	"February",
	"March",
	"April",
	"May",
	"June",
	"July",
	"August",
	"September",
	"October",
	"November",
	"December",
)
WEEKDAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
CATEGORY_RULES = (
	(
		"Holidays and closures",
		("holiday", "no classes", "closing", "intersession break", "martin luther"),
	),
	(
		"Registration and withdrawal",
		(
			"registration",
			"register",
			"add a class",
			"drop a class",
			"drop class",
			"refund",
			"schedule goes live",
		),
	),
	(
		"Graduation",
		("graduation", "commencement", "degree conferral", "degrees posted", "thesis"),
	),
	(
		"Grades and evaluations",
		(
			"progress report",
			"attendance reporting",
			"reporting due",
			"grades due",
			"grades available",
			"course evaluations",
			"evaluation results",
			"mid-term grades",
		),
	),
	(
		"Classes and exams",
		("first day of", "classes end", "final exam period"),
	),
	(
		"Faculty and department",
		(
			"faculty conference",
			"grant proposal",
			"book orders",
			"poster presentations",
			"conference",
		),
	),
	("Student support", ("student support", "esl support")),
	("University event", ("convocation",)),
)


@dataclasses.dataclass(frozen=True)
class UniversityWorksheet:
	"""Pinned tab and allowed dates, including related events after the term."""

	gid: int
	first_date: datetime.date
	last_term_date: datetime.date
	last_calendar_date: datetime.date


UNIVERSITY_WORKSHEETS = {
	"spring_2027": UniversityWorksheet(
		1090334076, datetime.date(2027, 1, 1), datetime.date(2027, 5, 31), datetime.date(2027, 6, 30),
	),
	"fall_2026": UniversityWorksheet(
		910731999, datetime.date(2026, 8, 1), datetime.date(2026, 12, 31), datetime.date(2027, 5, 31),
	),
}


class CalendarEntry:
	"""One validated row from the important-dates worksheet."""

	def __init__(
		self,
		date: datetime.date,
		event: str,
		category: str,
	) -> None:
		self.date = date
		self.event = event
		self.category = category


#============================================
def get_worksheet(term_directory: str) -> UniversityWorksheet:
	"""Resolve a term's configured worksheet before making any network request."""
	try:
		return UNIVERSITY_WORKSHEETS[term_directory]
	except KeyError:
		raise ValueError(f"No university dates worksheet is configured for {term_directory}") from None


#============================================
def normalize_cell(value: str) -> str:
	"""Normalize safe spreadsheet typography and whitespace for ASCII Markdown."""
	return build_lib.markdown_text.normalize_spreadsheet_cell(value)


#============================================
def normalize_header(value: str, year: int) -> str:
	"""Convert a confirmation heading for the selected year to its canonical name."""
	header = normalize_cell(value).lower()
	if header == f"confirmed for {year}":
		header = "confirmed"
	return header


#============================================
def parse_date(value: str) -> datetime.date:
	"""Parse and cross-check the worksheet's fixed English date format."""
	match = DATE_PATTERN.fullmatch(value)
	if match is None:
		raise ValueError("Google Sheets export contains a date in an unsupported format")
	weekday_text, month_text, day_text, year_text = match.groups()
	parsed_date = datetime.date(int(year_text), MONTH_NUMBERS[month_text], int(day_text))
	if WEEKDAY_NAMES[parsed_date.weekday()] != weekday_text:
		raise ValueError("Google Sheets export contains a date with the wrong weekday")
	return parsed_date


#============================================
def normalize_marker(value: str, blank_value: str) -> str:
	"""Convert a checkbox-like worksheet cell to a readable ASCII marker."""
	marker = value.strip().replace("\ufe0e", "").replace("\ufe0f", "")
	if marker.lower() in ("x", "yes", "true") or marker in ("\u2713", "\u2714"):
		return "Yes"
	if marker.lower() in ("", "-", "\u2013", "no", "false"):
		return blank_value
	raise ValueError("Google Sheets export contains an unsupported checkbox marker")


#============================================
def normalize_week(value: str) -> str:
	"""Validate a semester week number or an explicit non-week marker."""
	week = normalize_cell(value)
	if week in build_lib.markdown_text.WEEK_DASH_MARKERS:
		return "-"
	if not week.isdigit() or not 1 <= int(week) <= 20:
		raise ValueError("Google Sheets export contains an unsupported week value")
	return week


#============================================
def categorize_event(event: str) -> str:
	"""Infer a stable scanning category from the event wording."""
	event_lower = event.lower()
	for category, phrases in CATEGORY_RULES:
		if any(phrase in event_lower for phrase in phrases):
			return category
	return "Other"


#============================================
def parse_entry(raw_row: list[str], event_labels: dict[tuple[str, str], str]) -> CalendarEntry:
	"""Validate and convert one rectangular worksheet row."""
	if len(raw_row) != len(EXPECTED_HEADERS):
		raise ValueError("Google Sheets export contains a row with the wrong number of columns")
	date_text, confirmed_text, week_text, x_text, event_text, notes_text = raw_row
	event = normalize_cell(event_text)
	if event == "":
		raise ValueError("Google Sheets export contains an event without a name")
	date = parse_date(normalize_cell(date_text))
	event = event_labels.get((date.isoformat(), event), event)
	# Confirmation, week, X, and notes are maintainer metadata rather than page content.
	normalize_marker(confirmed_text, "No")
	normalize_week(week_text)
	normalize_marker(x_text, "-")
	normalize_cell(notes_text)
	entry = CalendarEntry(
		date=date,
		event=event,
		category=categorize_event(event),
	)
	return entry


#============================================
def parse_csv(csv_text: str, term_directory: str) -> list[CalendarEntry]:
	"""Validate a worksheet's schema and term dates and put entries in calendar order."""
	worksheet = get_worksheet(term_directory)
	reader = csv.reader(io.StringIO(csv_text, newline=""), strict=True)
	raw_header = next(reader, None)
	if raw_header is None:
		raise ValueError("Google Sheets export is empty")
	# ASVS 2.1.1, 2.2.1: accept only the documented six-column worksheet schema.
	header = tuple(normalize_header(value, worksheet.first_date.year) for value in raw_header)
	if header != EXPECTED_HEADERS:
		raise ValueError("Google Sheets export has an unsupported header schema")
	entries: list[CalendarEntry] = []
	event_labels = FALL_EVENT_LABELS if term_directory == "fall_2026" else {}
	for raw_row in reader:
		if not any(value.strip() for value in raw_row):
			continue
		if len(entries) >= MAX_ROWS:
			raise ValueError("Google Sheets export contains too many rows")
		entry = parse_entry(raw_row, event_labels)
		if not worksheet.first_date <= entry.date <= worksheet.last_calendar_date:
			raise ValueError(f"University worksheet date {entry.date} is outside the {term_directory} calendar")
		entries.append(entry)
	if not entries:
		raise ValueError("Google Sheets export contains no calendar entries")
	# Editing one event can move it past another. Keep same-day events in sheet order.
	entries.sort(key=lambda entry: entry.date)
	if entries[0].date > worksheet.last_term_date:
		raise ValueError(f"University worksheet contains no dates within {term_directory}")
	return entries


#============================================
def escape_markdown_cell(value: str) -> str:
	"""Encode remote text for safe literal rendering in a Markdown table cell."""
	return build_lib.markdown_text.escape_markdown_cell(value)


#============================================
def render_table_row(entry: CalendarEntry) -> str:
	"""Render one validated calendar entry as a Markdown table row."""
	date_text = (
		f"{WEEKDAY_NAMES[entry.date.weekday()]}, "
		f"{MONTH_ABBREVIATIONS[entry.date.month]} {entry.date.day:02d}"
	)
	values = (
		date_text,
		entry.event,
		entry.category,
	)
	escaped_values = [escape_markdown_cell(value) for value in values]
	row = f"| {' | '.join(escaped_values)} |"
	return row


#============================================
def render_markdown(entries: list[CalendarEntry]) -> str:
	"""Render entries as month tables for the page wrapper."""
	lines = [
		"<!-- Generated by launchers/sync_calendars.py. Do not edit directly. -->",
	]
	current_month: tuple[int, int] | None = None
	for entry in entries:
		entry_month = (entry.date.year, entry.date.month)
		if entry_month != current_month:
			month_title = f"{MONTH_NAMES[entry.date.month]} {entry.date.year}"
			# ASVS 1.2.1: the styling hook is code-owned, not spreadsheet content.
			month_class = f"important-dates-month-{entry.date.month:02d}"
			lines.extend(
				(
					"",
					f"### {month_title} {{ .important-dates-month .{month_class} }}",
					"",
					"| Date | Event | Type |",
					"| --- | --- | --- |",
				)
			)
			current_month = entry_month
		lines.append(render_table_row(entry))
	markdown = "\n".join(lines) + "\n"
	return markdown


#============================================
def prepare_output(term_directory: str) -> tuple[str, int]:
	"""Fetch, validate, and render the university calendar without writing it."""
	worksheet = get_worksheet(term_directory)
	csv_text = build_lib.google_sheets.fetch_csv_text(SPREADSHEET_ID, USER_AGENT, gid=worksheet.gid)
	entries = parse_csv(csv_text, term_directory)
	markdown = render_markdown(entries)
	return markdown, len(entries)
