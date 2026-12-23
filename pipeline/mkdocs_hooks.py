"""Validate website metadata and expand includes through shared build libraries."""

# Standard Library
import pathlib
import collections.abc

# local repo modules
import build_lib.external_links
import build_lib.syllabus_model
import build_lib.syllabus_content
import build_lib.markdown_includes
import build_lib.syllabus_numbering


SITE_SECTION_NUMBERS: dict[pathlib.Path, str] = {}


#============================================
def on_config(config: dict[str, object]) -> dict[str, object]:
	"""Enable website-only link and table behavior."""
	SITE_SECTION_NUMBERS.clear()
	docs_root = pathlib.Path(config["docs_dir"])
	for manifest in build_lib.syllabus_model.load_registered_manifests(docs_root):
		for path, number in build_lib.syllabus_numbering.section_numbers(manifest).items():
			if SITE_SECTION_NUMBERS.setdefault(path, number) != number:
				raise ValueError(f"{path}: shared section number differs between syllabi")
	config["mdx_configs"].setdefault("pipeline.build_lib.table_layouts", {})["responsive"] = True
	site_url = config["site_url"]
	markdown_extensions = config["markdown_extensions"]
	if not isinstance(site_url, str):
		raise ValueError("MkDocs site_url must be a string")
	if not isinstance(markdown_extensions, list):
		raise ValueError("MkDocs markdown_extensions must be a list")
	if not any(
		isinstance(extension, build_lib.external_links.ExternalLinksExtension)
		for extension in markdown_extensions
	):
		markdown_extensions.append(
			build_lib.external_links.ExternalLinksExtension(site_url)
		)
	return config


#============================================
def on_page_markdown(
	markdown: str,
	page: object,
	config: collections.abc.Mapping[str, str],
	files: object,
) -> str:
	"""Validate course colors and expand authorized fragments before page rendering."""
	docs_root = pathlib.Path(config["docs_dir"])
	source_path = pathlib.Path(page.file.abs_src_path)
	page_metadata = getattr(page, "meta", {})
	if any(key in page_metadata for key in ("course_color", "course_color_dark")):
		course_color, course_color_dark = build_lib.syllabus_model.validate_course_theme(
			page_metadata,
			source_path.parent / ".meta.yml",
		)
		# ASVS 1.1.2 and 1.2.1: templates receive only normalized, allowlisted CSS tokens.
		page_metadata["course_color"] = course_color
		page_metadata["course_color_dark"] = course_color_dark
	manifest = None
	if build_lib.syllabus_content.ASSESSMENT_FRAGMENT_MARKER in markdown:
		manifest = build_lib.syllabus_model.load_manifest(
			source_path.parent / "syllabus.yml",
			docs_root,
		)
		markdown = build_lib.syllabus_content.apply_assessment_fragments(
			markdown,
			source_path,
			manifest,
		)
	if build_lib.syllabus_content.COURSE_POINT_PLAN_MARKER in markdown:
		if manifest is None:
			manifest = build_lib.syllabus_model.load_manifest(
				source_path.parent / "syllabus.yml",
				docs_root,
			)
		markdown = build_lib.syllabus_content.apply_course_point_plan(
			markdown,
			source_path,
			manifest,
		)
	if build_lib.syllabus_content.DISCUSSION_FRAGMENT_MARKER in markdown:
		if manifest is None:
			manifest = build_lib.syllabus_model.load_manifest(
				source_path.parent / "syllabus.yml",
				docs_root,
			)
		markdown = build_lib.syllabus_content.apply_discussion_fragments(
			markdown,
			source_path,
			manifest,
		)
	if build_lib.syllabus_content.LAB_FRAGMENT_MARKER in markdown:
		if manifest is None:
			manifest = build_lib.syllabus_model.load_manifest(
				source_path.parent / "syllabus.yml",
				docs_root,
			)
		markdown = build_lib.syllabus_content.apply_lab_fragments(
			markdown,
			source_path,
			manifest,
		)
	expanded = build_lib.markdown_includes.expand_includes(
		markdown,
		source_path,
		docs_root,
	)
	if build_lib.syllabus_content.ASSESSMENT_EXAMPLES_MARKER in expanded:
		if manifest is None:
			manifest = build_lib.syllabus_model.load_manifest(
				source_path.parent / "syllabus.yml",
				docs_root,
			)
		expanded = build_lib.syllabus_content.apply_assessment_examples_link(expanded, manifest)
	if source_path in SITE_SECTION_NUMBERS:
		expanded = build_lib.syllabus_numbering.number_navigation(
			expanded, source_path, SITE_SECTION_NUMBERS,
		)
		number = SITE_SECTION_NUMBERS[source_path]
		if number:
			expanded = build_lib.syllabus_numbering.number_headings(
				expanded, 1, (number,), build_lib.syllabus_numbering.parent_numbers(SITE_SECTION_NUMBERS),
			)
	return expanded
