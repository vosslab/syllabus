"""Focused tests for the Google Sheets important-dates importer."""

# Standard Library
import csv

# PIP3 modules
import pytest

# local repo modules
import build_lib.google_sheets
import build_lib.important_dates


SAMPLE_CSV = (
	'Date,"confirmed\nfor 2026",Wk,X,Event,Notes\n'
	'"Tue, Aug 18, 2026",\u2714\ufe0e,\u2013,\u2714\ufe0e,'
	"8th Annual Faculty Conference,\n"
	'"Tue, Sep 01, 2026",,1,-,Fall Convocation,"Events calendar"\n'
)


#============================================
def test_render_markdown_groups_months_and_escapes_remote_markup() -> None:
	"""Month headings group tables without rules and remote text remains literal."""
	entries = build_lib.important_dates.parse_csv(SAMPLE_CSV, "fall_2026")
	entries[1].event = "[Click](javascript:alert(1)) | <script>"
	markdown = build_lib.important_dates.render_markdown(entries)
	assert (
		"August 2026" in markdown
		and "September 2026" in markdown
		and "\n---\n" not in markdown
	)
	assert (
		"[Click]" not in markdown
		and "&#91;Click&#93;" in markdown
		and "&#124; &lt;script&gt;" in markdown
	)


#============================================
def test_render_markdown_omits_maintainer_metadata() -> None:
	"""Personal confirmation, formula, and source-note cells stay out of the page."""
	entries = build_lib.important_dates.parse_csv(SAMPLE_CSV, "fall_2026")
	markdown = build_lib.important_dates.render_markdown(entries)
	assert "| Date | Event | Type |" in markdown
	assert "Confirmed" not in markdown and "Events calendar" not in markdown


#============================================
def test_parse_csv_rejects_an_unknown_schema() -> None:
	"""A changed worksheet schema fails before a page can be replaced."""
	wrong_schema = "Date,Event\nTue,Example\n"
	with pytest.raises(ValueError, match="unsupported header schema"):
		build_lib.important_dates.parse_csv(wrong_schema, "spring_2027")


#============================================
def test_spring_worksheet_rejects_the_fall_tab_and_out_of_term_dates() -> None:
	"""A tab for the wrong year or a row outside the selected range cannot publish."""
	with pytest.raises(ValueError, match="unsupported header schema"):
		build_lib.important_dates.parse_csv(SAMPLE_CSV, "spring_2027")
	# Even if the confirmation heading is changed, validate each row's date.
	with pytest.raises(ValueError, match="outside the spring_2027 calendar"):
		build_lib.important_dates.parse_csv(SAMPLE_CSV.replace("for 2026", "for 2027"), "spring_2027")


#============================================
def test_parse_csv_rejects_an_unterminated_field() -> None:
	"""A truncated export with the expected number of columns still fails validation."""
	truncated = 'Date,Confirmed,Wk,X,Event,Notes\n"Tue, Jan 19, 2027",yes,1,-,First Day of Classes,"unfinished'
	with pytest.raises(csv.Error):
		build_lib.important_dates.parse_csv(truncated, "spring_2027")


#============================================
def test_parse_date_rejects_a_mismatched_weekday() -> None:
	"""The displayed weekday must agree with the calendar date."""
	with pytest.raises(ValueError, match="wrong weekday"):
		build_lib.important_dates.parse_date("Mon, Aug 18, 2026")


#============================================
@pytest.mark.parametrize(
	("event", "expected"),
	(
		("Last Day to Drop a Class for Full Refund", "Registration and withdrawal"),
		("Labor Day Holiday - NO CLASSES", "Holidays and closures"),
		("Degree Conferral Date", "Graduation"),
	),
)
def test_categorize_event_uses_student_scanning_types(event: str, expected: str) -> None:
	"""Representative event language maps to the intended visible type."""
	category = build_lib.important_dates.categorize_event(event)
	assert category == expected


#============================================
def test_validate_google_url_rejects_non_google_redirects() -> None:
	"""The fixed export cannot be redirected to an arbitrary remote host."""
	with pytest.raises(ValueError, match="unsupported location"):
		build_lib.google_sheets.validate_google_url("https://example.com/export.csv")


#============================================
def test_validate_google_url_accepts_google_export_hosts() -> None:
	"""The initial and redirected Google export hosts remain available."""
	build_lib.google_sheets.validate_google_url(
		"https://docs.google.com/spreadsheets/export?format=csv"
	)
	build_lib.google_sheets.validate_google_url(
		"https://doc-example.googleusercontent.com/export/file.csv"
	)
