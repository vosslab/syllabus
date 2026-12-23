"""Offline checks for the public Google Sheets grading tables."""

# PIP3 modules
import pytest

# local repo modules
import build_lib.course_points


#============================================
def test_section_points_are_separate_and_personal_fields_stay_private() -> None:
	"""Cross-listed sections must have independent denominators and blank student columns."""
	sheet = (
		"BIOL 318/418 \u2022 Fall 2026,Points,318 %,418 %,Your Points,Grading Status\n"
		"Quiz,10,100%,40%,9,Private comment\n"
		"Graduate tutorial,15,,60%,,Pending\n"
		"Extra credit,2,20%,8%,,\n"
		"BIOL 318 \u2022 working total,10,100%,,,\n"
		"BIOL 418 \u2022 working total,25,,100%,,\n"
	)
	rows = build_lib.course_points.read_rows("biostats", sheet)
	entries, totals = build_lib.course_points.parse_rows("biostats", rows)
	assert totals == (10, 25)
	table = build_lib.course_points.render_markdown(entries, totals)
	assert "| Quiz | 10 | 100% | 40% | |" in table
	assert "| Graduate tutorial | 15 |  | 60% | |" in table
	assert "Private comment" not in table and "Pending" not in table


#============================================
def test_project_subtotal_is_checked_and_counted_once() -> None:
	"""A valid course sum alone cannot detect a stale project subtotal."""
	sheet = (
		",Item Name,Possible Points,% of Total,Your Points,Grading Status\n"
		"Company Project:,,8,80%,,\n"
		",Presentation,5,50%,,\n"
		",Peer grade,3,30%,,\n"
		"Form,,2,20%,,\n"
		"Total,,10,100%,,\n"
	)
	rows = build_lib.course_points.read_rows("biotech", sheet)
	entries, totals = build_lib.course_points.parse_rows("biotech", rows)
	assert totals == (10,) and entries[0].subtotal
	rows[0][2] = "9"
	with pytest.raises(ValueError, match="subtotal"):
		build_lib.course_points.parse_rows("biotech", rows)


#============================================
def test_inconsistent_course_total_stops_export() -> None:
	"""A changed assessment must not publish a stale denominator."""
	sheet = (
		"Item,Possible Points,% of Total,Your Points,Grading Status\n"
		"Exam,25,100%,,\n"
		"TOTAL,30,100%,,\n"
	)
	rows = build_lib.course_points.read_rows("genetics", sheet)
	with pytest.raises(ValueError, match="sheet total"):
		build_lib.course_points.parse_rows("genetics", rows)
