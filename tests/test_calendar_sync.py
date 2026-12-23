"""Verify active refresh and isolated archived worksheet comparisons."""

# Standard Library
import sys
import pathlib

# PIP3 modules
import pytest

# local repo modules
import build_lib.calendar_sync
import build_lib.course_points
import build_lib.google_sheets
import build_lib.important_dates


#============================================
def test_default_refresh_downloads_only_the_spring_tab(
	tmp_path: pathlib.Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	"""Production uses the pinned Spring tab and preserves the frozen Fall sources."""
	fall_schedule = tmp_path / "site_docs/fall_2026/biostats/SCHEDULE.md"
	fall_schedule.parent.mkdir(parents=True)
	fall_schedule.write_text("frozen Fall schedule\n", encoding="utf-8")
	requests = []

	def fetch_csv_text(sheet_id: str, _user_agent: str, *, gid: int | None = None) -> str:
		requests.append((sheet_id, gid))
		return (
			'Date,"confirmed\nfor 2027",Wk,X,Event,Notes\n'
			'"Tue, Jan 19, 2027",yes,1,-,First Day of Classes,\n'
		)

	monkeypatch.setattr(build_lib.calendar_sync, "get_repo_root", lambda: tmp_path)
	monkeypatch.setattr(sys, "argv", ["sync_calendars.py"])
	monkeypatch.setattr(build_lib.google_sheets, "fetch_csv_text", fetch_csv_text)
	build_lib.calendar_sync.main()
	assert requests == [(build_lib.important_dates.SPREADSHEET_ID, 1090334076)]
	spring_output = tmp_path / "site_docs/generated/SPRING_2027_IMPORTANT_DATES.md"
	assert "| Tue, Jan 19 | First Day of Classes |" in spring_output.read_text(encoding="utf-8")
	assert fall_schedule.read_text(encoding="utf-8") == "frozen Fall schedule\n"


#============================================
def test_points_refresh_requires_configured_active_sheets(
	monkeypatch: pytest.MonkeyPatch,
	capsys: pytest.CaptureFixture[str],
) -> None:
	"""An explicit points request reports the missing Spring configuration."""
	monkeypatch.setattr(sys, "argv", ["sync_calendars.py", "--calendar", "points"])
	with pytest.raises(SystemExit) as error:
		build_lib.calendar_sync.main()
	assert error.value.code == 2
	assert "No course points worksheets are configured for spring_2027" in capsys.readouterr().err


#============================================
@pytest.mark.parametrize("invalid_points", (False, True))
def test_archived_sheet_comparison_writes_only_validated_local_artifacts(
	tmp_path: pathlib.Path,
	monkeypatch: pytest.MonkeyPatch,
	invalid_points: bool,
) -> None:
	"""Fall comparisons leave public sources intact and stage all sheets before writing."""
	fall_archive = tmp_path / "site_docs/fall_2026/shared/fragments/archive"
	fall_archive.mkdir(parents=True)
	archive_dates = fall_archive / "FALL_2026_IMPORTANT_DATES.md"
	archive_dates.write_text("frozen Fall dates\n", encoding="utf-8")
	comparison = tmp_path / "output/calendar_comparison/fall_2026"

	def prepare_points(term_directory: str, course: str) -> tuple[str, int]:
		assert term_directory == "fall_2026"
		if invalid_points and course == "biotech":
			raise ValueError("invalid BIOL 480 total")
		return "points\n", 1

	monkeypatch.setattr(build_lib.calendar_sync, "get_repo_root", lambda: tmp_path)
	monkeypatch.setattr(build_lib.calendar_sync, "fix_markdown_ascii_compliance", lambda text: text)
	monkeypatch.setattr(sys, "argv", ["sync_calendars.py", "--term", "fall_2026"])
	monkeypatch.setattr(build_lib.important_dates, "prepare_output", lambda _term: ("university\n", 1))
	for schedule in build_lib.calendar_sync.COURSE_SCHEDULES["fall_2026"].values():
		monkeypatch.setattr(schedule, "prepare_output", lambda: ("schedule\n", 1))
	monkeypatch.setattr(build_lib.course_points, "prepare_output", prepare_points)
	if invalid_points:
		with pytest.raises(ValueError, match="invalid BIOL 480 total"):
			build_lib.calendar_sync.main()
		assert not comparison.exists()
	else:
		build_lib.calendar_sync.main()
		assert (comparison / "FALL_2026_IMPORTANT_DATES.md").read_text(encoding="utf-8") == "university\n"
		for course in ("biostats", "genetics", "biotech"):
			assert (comparison / course / "SCHEDULE.md").read_text(encoding="utf-8") == "schedule\n"
			points_path = comparison / f"FALL_2026_{course.upper()}_POINTS.md"
			assert points_path.read_text(encoding="utf-8") == "points\n"
	assert not (tmp_path / "site_docs/generated").exists()
	assert archive_dates.read_text(encoding="utf-8") == "frozen Fall dates\n"
