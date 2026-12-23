"""Focused offline tests for the Biostatistics Google Sheets importer."""

# PIP3 modules
import pytest

# local repo modules
import build_lib.biostats_schedule


SAMPLE_CSV = (
	"Wk,Date,Lecture,Assignments Due\n"
	'1,"Wed, Sep 02, 2026","Course Introduction & Format\n'
	'What is Biostatistics? Types of Data",\n'
	'2,"Wed, Sep 09, 2026","Descriptive statistics: Working with data",'
	'"Interesting Science Figure Assignment"\n'
	'\u2013,"Fri, Oct 30, 2026","Last day to drop for a ""W"" grade",\n'
	'\u2014,"Wed, Nov 25, 2026","Thanksgiving break starts on Tuesday; NO CLASS",\n'
	'15,"Wed, Dec 16, 2026","Finals week class does not meet;\nFinal project is due",\n'
)


#============================================
def test_parse_and_render_map_fields_multiline_and_special_dates() -> None:
	"""The four-column source maps completely, including dated notices and line breaks."""
	entries = build_lib.biostats_schedule.parse_csv(SAMPLE_CSV)
	markdown = build_lib.biostats_schedule.render_markdown(entries)
	assert len(entries) == 5
	assert entries[0].week == "1"
	assert entries[0].date.isoformat() == "2026-09-02"
	assert entries[0].details[0][1] == "Course Introduction & Format\nWhat is Biostatistics? Types of Data"
	assert entries[1].details[1][1] == "Interesting Science Figure Assignment"
	assert entries[2].week == "-"
	assert "| Week and date | Schedule details |" in markdown
	assert "| Week 1<br>Wed, Sep 2 |" in markdown
	assert (
		"**Lecture:** Course Introduction &amp; Format<br>"
		"What is Biostatistics? Types of Data" in markdown
	)
	assert "**Assignments Due:** Interesting Science Figure Assignment" in markdown
	assert (
		f"[Biostatistics schedule spreadsheet](https://docs.google.com/spreadsheets/d/"
		f"{build_lib.biostats_schedule.SPREADSHEET_ID}/edit)" in markdown
	)
	assert 'Last day to drop for a "W" grade' in markdown
	assert "| Fri, Oct 30 | **Lecture:** Last day to drop" in markdown
	assert "| Wed, Nov 25 | **Lecture:** Thanksgiving break" in markdown
	assert (
		"**Lecture:** Finals week class does not meet;<br>Final project is due"
		in markdown
	)
	assert "SYLLABUS_CHANGE_NOTICE.md" in markdown


#============================================
def test_render_escapes_markdown_and_html_from_spreadsheet_text() -> None:
	"""Remote cell content remains literal within its Markdown table cell."""
	entries = build_lib.biostats_schedule.parse_csv(SAMPLE_CSV)
	entries[0].details = [("<img> | *Heading*", "[link](javascript:alert(1)) | <script> *topic*")]
	markdown = build_lib.biostats_schedule.render_markdown(entries)
	assert "**&lt;img&gt; &#124; &#42;Heading&#42;:**" in markdown
	assert "[link]" not in markdown
	assert "&#91;link&#93;" in markdown
	assert "&#124; &lt;script&gt;" in markdown
	assert "&#42;topic&#42;" in markdown


#============================================
def test_detail_headers_are_editable_and_columns_can_move() -> None:
	"""Renaming, adding, removing, and reordering details preserves all supplied content."""
	csv_text = (
		"Format,Date,Week,Quiz,Topic,Tutorials Released,Assignments Due,Graduate / Group Milestones\n"
		'Zoom,"Wed, Sep 02, 2026",1,Q1,Introduction,Tutorial 1,Read chapter 1,Form groups\n'
	)
	markdown = build_lib.biostats_schedule.render_markdown(
		build_lib.biostats_schedule.parse_csv(csv_text)
	)
	assert "| Week 1<br>Wed, Sep 2 |" in markdown
	assert (
		"**Format:** Zoom<br>**Quiz:** Q1<br>**Topic:** Introduction<br>"
		"**Tutorials Released:** Tutorial 1<br>**Assignments Due:** Read chapter 1<br>"
		"**Graduate / Group Milestones:** Form groups" in markdown
	)


#============================================
@pytest.mark.parametrize("header", ("Topic,Date", "Wk,Topic", "Wk,Week,Date,Topic"))
def test_parse_csv_requires_unambiguous_structural_columns(header: str) -> None:
	"""Missing or ambiguous date/week fields must not silently misinterpret entries."""
	with pytest.raises(ValueError, match="exactly one Wk .* and one Date"):
		build_lib.biostats_schedule.parse_csv(header + "\n")


#============================================
@pytest.mark.parametrize(
	("csv_text", "message"),
	(
		(
			"Wk,Date,Lecture,Assignments Due\n"
			'1,"Wed, Sep 02, 2026",Only three columns\n',
			"wrong number of columns",
		),
		(
			"Wk,Date,Lecture,Assignments Due\n"
			'1,"Mon, Sep 02, 2026",Topic,\n',
			"wrong weekday",
		),
		(
			"Wk,Date,Lecture,Assignments Due\n"
			'1,"Wed, Sep 02, 2025",Topic,\n',
			"outside Fall 2026",
		),
		(
			"Wk,Date,Lecture,Assignments Due\n"
			'2,"Wed, Sep 09, 2026",Later,\n'
			'1,"Wed, Sep 02, 2026",Earlier,\n',
			"not in chronological order",
		),
	),
)
def test_parse_csv_rejects_malformed_rows_and_dates(csv_text: str, message: str) -> None:
	"""The schema, date, and source-order checks apply to each export."""
	with pytest.raises(ValueError, match=message):
		build_lib.biostats_schedule.parse_csv(csv_text)
