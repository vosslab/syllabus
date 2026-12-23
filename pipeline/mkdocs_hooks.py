"""Validate website metadata and expand includes through shared build libraries."""

# Standard Library
import pathlib
import collections.abc

# local repo modules
import build_lib.course_urls
import build_lib.external_links
import build_lib.syllabus_model
import build_lib.syllabus_content
import build_lib.markdown_includes
import build_lib.syllabus_numbering
import build_lib.terms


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
	config: collections.abc.Mapping[str, object],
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
	if 'class="term-course-link"' in expanded:
		expanded = build_lib.course_urls.shorten_course_links(
			expanded, source_path.relative_to(docs_root), config["extra"]["course_paths"],
		)
	return expanded


#============================================
def on_files(files: object, config: dict[str, object]) -> None:
	"""Set published destinations before MkDocs builds navigation, links and search."""
	if not config["use_directory_urls"]:
		raise ValueError("Course links require directory URLs")
	routes = build_lib.course_urls
	courses, redirects = routes.public_paths(
		build_lib.terms.TERM_COURSES, pathlib.Path(config["docs_dir"]),
	)
	config["extra"]["course_paths"] = courses
	occupied = {file.dest_uri for file in files}
	for alias in redirects:
		if alias + "index.html" in occupied:
			raise ValueError(f"Duplicate shared destination: {alias}")
		occupied.add(alias + "index.html")
	for course, short in courses.items():
		for name, segment in (routes.PAGE_PATHS | routes.OPTIONAL_PAGES).items():
			file = files.get_file_from_path(f"{course}/{name}")
			if file is None:
				if name in routes.OPTIONAL_PAGES:
					continue
				raise ValueError(f"Missing course page: {course}/{name}")
			url = f"{short}/{segment}"
			if url + "index.html" in occupied:
				raise ValueError(f"Duplicate course destination: {url}")
			occupied.add(url + "index.html")
			redirects[file.url] = url
			file.dest_uri = url + "index.html"
			file.url = url
	config["extra"]["syllabus_redirects"] = redirects
	return None


#============================================
def on_post_build(config: dict[str, object]) -> None:
	"""Publish static redirects outside the search index."""
	for old, new in config["extra"]["syllabus_redirects"].items():
		build_lib.course_urls.write_redirect(pathlib.Path(config["site_dir"]), old, new)
	return None
