"""Test the public term and download contracts for complete syllabi."""

# Standard Library
import pathlib

# PIP3 modules
import pytest

# local repo modules
import build_lib.terms
import build_lib.syllabus_model
import build_lib.syllabus_content


#============================================
def write_manifest(course_root: pathlib.Path, term: str, course_code: str) -> pathlib.Path:
	"""Create one minimal registered course and the sources its manifest names."""
	course_root.mkdir(parents=True)
	shared = course_root.parent / "shared"
	fragments = shared / "fragments" / "assessments"
	fragments.mkdir(parents=True, exist_ok=True)
	(fragments / "OVERVIEW.md").write_text(
		"## Assessment types\n\n<!-- assessment examples from syllabus.yml -->\n",
		encoding="utf-8",
	)
	(shared / "IMPORTANT_DATES.md").write_text("# Important dates\n", encoding="utf-8")
	(course_root / ".meta.yml").write_text(
		'course_color: "#007849"\ncourse_color_dark: "#88ffbb"\n', encoding="utf-8"
	)
	(course_root / "index.md").write_text(
		'# Course title\n\n!!! warning "Preliminary syllabus"\n\n    Dates pending.\n',
		encoding="utf-8",
	)
	(course_root / "ASSIGNMENTS_AND_GRADING.md").write_text(
		"# Coursework and grades\n\nCourse-authored assessment details.\n\n"
		"<!-- assessments from syllabus.yml -->\n",
		encoding="utf-8",
	)
	manifest_path = course_root / "syllabus.yml"
	manifest_path.write_text(
		"title: Course title\nshort_name: Course\n"
		f"course_code: {course_code}\nterm: {term}\n"
		"author: Neil R. Voss\nlanguage: en-US\n"
		"sections: [index.md, ASSIGNMENTS_AND_GRADING.md]\n"
		"shared_sections: [../shared/IMPORTANT_DATES.md]\n"
		"assessment_examples_url: https://biologyproblems.org/biochemistry/\n"
		"assessments: [course_specific]\ndiscussion: no_discussion\nlab_status: no_lab\n",
		encoding="utf-8",
	)
	return manifest_path


#============================================
def test_registered_downloads_use_exact_course_paths(
	tmp_path: pathlib.Path,
	monkeypatch: pytest.MonkeyPatch,
) -> None:
	"""Current and archived downloads come from the explicit registry alone."""
	monkeypatch.setattr(
		build_lib.terms,
		"TERM_COURSES",
		{"spring_2027": ("lecture", "lab"), "fall_2026": ("genetics",)},
	)
	spring_root = tmp_path / "spring_2027"
	write_manifest(spring_root / "lecture", "Spring 2027", "BIOL 301-20A")
	write_manifest(spring_root / "lab", "Spring 2027", "BIOL 301-20B")
	write_manifest(tmp_path / "fall_2026" / "genetics", "Fall 2026", "BIOL 351/451")
	(spring_root / "draft").mkdir()
	(spring_root / "draft" / "syllabus.yml").write_text("unregistered", encoding="utf-8")
	manifests = build_lib.syllabus_model.load_registered_manifests(tmp_path)
	assert tuple(manifest.download_basename for manifest in manifests) == (
		"Voss-BIOL_301-20A-Spring_2027-Syllabus",
		"Voss-BIOL_301-20B-Spring_2027-Syllabus",
		"Voss-BIOL_351_451-Fall_2026-Syllabus",
	)


#============================================
@pytest.mark.parametrize(
	("lab_term", "lab_code", "exception", "message"),
	[
		(None, "BIOL 301-20B", FileNotFoundError, "Missing registered syllabus manifest"),
		("Fall 2026", "BIOL 301-20B", ValueError, "must match directory 'spring_2027'"),
		("Spring 2027", "BIOL 301-20A", ValueError, "download name.*also used"),
	],
)
def test_registered_build_rejects_inconsistent_manifest_set(
	tmp_path: pathlib.Path,
	monkeypatch: pytest.MonkeyPatch,
	lab_term: str | None,
	lab_code: str,
	exception: type[Exception],
	message: str,
) -> None:
	"""Missing, misfiled, or colliding courses cannot silently alter published downloads."""
	monkeypatch.setattr(build_lib.terms, "TERM_COURSES", {"spring_2027": ("lecture", "lab")})
	spring_root = tmp_path / "spring_2027"
	write_manifest(spring_root / "lecture", "Spring 2027", "BIOL 301-20A")
	if lab_term is not None:
		write_manifest(spring_root / "lab", lab_term, lab_code)
	with pytest.raises(exception, match=message):
		build_lib.syllabus_model.load_registered_manifests(tmp_path)


#============================================
@pytest.mark.parametrize("course_code", ["BIOL 301-20a", "BIOL 301-2A", "BIOL 301/401-20A"])
def test_course_code_rejects_invalid_section_suffixes(course_code: str) -> None:
	"""Only single courses support the validated section suffix."""
	with pytest.raises(ValueError, match="course_code"):
		build_lib.syllabus_model.format_course_document_basename(course_code, "Spring 2027", "Syllabus")


#============================================
def test_course_specific_assessment_composes_overview_and_authored_details(
	tmp_path: pathlib.Path,
) -> None:
	"""A preliminary syllabus uses the overview and makes no assumptions about assessments."""
	course_root = tmp_path / "spring_2027" / "lecture"
	manifest_path = write_manifest(course_root, "Spring 2027", "BIOL 301-20A")
	manifest = build_lib.syllabus_model.load_manifest(manifest_path, tmp_path)
	combined = build_lib.syllabus_content.compose_markdown(manifest)
	assert combined.count("### 1.1 Assessment types {#assessment-types}") == 1
	assert "- [1 Assignments and Grading](#assignments-and-grading)" in combined
	assert "## 1 Coursework and grades {#assignments-and-grading}" in combined
	assert "https://biologyproblems.org/biochemistry/" in combined
	assert "Course-authored assessment details." in combined
	assert "Preliminary syllabus" in combined
	assert "Dates pending." in combined
	assert len(manifest.assessment_sections) == 1
	assert manifest.assessment_sections[0].topic_fragments == ()
	with pytest.raises(ValueError, match="course_specific assessment must be selected alone"):
		build_lib.syllabus_model.resolve_assessment_sections(
			{"assessments": ["course_specific", "assignments"]}, manifest_path, tmp_path
		)
