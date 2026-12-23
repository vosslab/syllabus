// Selector contract:
// - Material theme markup, navigation labels, and routes come from mkdocs.yml.
// - The course lists and term downloads come from each term's shared/fragments/TERM_COURSES.md.
//   Blackboard context comes from site_docs/index.md.
// - Each term's shared/IMPORTANT_DATES.md includes its calendar tables.
// - The linked route map and room directions come from Spring's shared/SCHAUMBURG.md.
// - Main headings, prose, tables, course-contents links, and download links come from the three
//   current and archived course landing pages.
// - Typography, course-contents cards, and focus-visible behavior come from
//   site_docs/assets/stylesheets/site.css.
// - Static off-site link behavior and accessible new-tab announcements come from
//   pipeline/build_lib/external_links.py through pipeline/mkdocs_hooks.py.
// - System-aware palette toggles come from mkdocs.yml:18.
// - The protein favicon exercised here comes from mkdocs.yml:15 and
//   site_docs/assets/images/favicon.svg:1.

import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

import AxeBuilder from "@axe-core/playwright";
import { chromium } from "playwright";

import { REPO_ROOT } from "./repo_root.mjs";
import { startStaticServer } from "./helper_server.mjs";

const SPRING_COURSES = new Map([
	["/sp27/301/", "BIOL 301-20A"],
	["/sp27/301lab/", "BIOL 301-20B"],
	["/sp27/biochem/", "BCHM 355/455"],
	["/sp27/bchm_lab/", "BCHM 356/456"],
]);
const FALL_COURSES = new Map([
	["/fall_2026/biostats/", "BIOL 318/418"],
	["/fall_2026/genetics/", "BIOL 351/451"],
	["/fall_2026/biotech/", "BIOL 480"],
]);
const COURSES = new Map([...SPRING_COURSES, ...FALL_COURSES]);
const COURSE_ROUTES = [...COURSES.keys()];
function coursePages(spring, fall) {
	return COURSE_ROUTES.map((route) => `${route}${SPRING_COURSES.has(route) ? spring : fall}/`);
}
const COURSE_INFORMATION_ROUTES = coursePages("info", "COURSE_DETAILS");
const COURSE_GRADING_ROUTES = coursePages("grades", "ASSIGNMENTS_AND_GRADING");
const COURSE_SCHEDULE_ROUTES = coursePages("schedule", "SCHEDULE");
const FALL_POSSIBLE_POINTS = new Map([
	["/fall_2026/biostats/ASSIGNMENTS_AND_GRADING/", [2, 3, 10, 24, 20, 5, 5, 5, 35, 25, 12, 109, 134]],
	["/fall_2026/genetics/ASSIGNMENTS_AND_GRADING/", [100, 100, 90, 116, 2, 3, 3, 0, 12, 414]],
	["/fall_2026/biotech/ASSIGNMENTS_AND_GRADING/", [
		88, 2, 10, 2, 25, 2, 20, 2, 25, 86, 2, 20, 2, 25, 2, 25, 10, 50, 50, 0, 72, 2, 3, 3, 3, 12, 307,
	]],
]);

const STUDENT_SERVICE_ROUTES = [
	"/fall_2026/shared/student_services/ACADEMIC_ADVISING/",
	"/fall_2026/shared/student_services/LEARNING_SUPPORT/",
	"/fall_2026/shared/student_services/PROGRAMS_AND_CAREER/",
	"/fall_2026/shared/student_services/TECHNOLOGY_AND_CAMPUS/",
	"/fall_2026/shared/student_services/MONEY_AND_ESSENTIAL_NEEDS/",
	"/fall_2026/shared/student_services/HEALTH_IDENTITY_AND_SAFETY/",
];

const SCHAUMBURG_ROUTE = "/spring_2027/shared/SCHAUMBURG/";
const ROUTES = [
	"/",
	"/spring_2027/",
	"/spring_2027/shared/IMPORTANT_DATES/",
	"/spring_2027/shared/INSTRUCTOR_INFORMATION/",
	"/spring_2027/shared/policies/",
	"/spring_2027/shared/policies/ASSESSMENT/",
	"/spring_2027/shared/STUDENT_RESOURCES/",
	SCHAUMBURG_ROUTE,
	"/fall_2026/",
	"/fall_2026/shared/IMPORTANT_DATES/",
	...COURSE_ROUTES,
	...COURSE_INFORMATION_ROUTES,
	...COURSE_GRADING_ROUTES,
	...COURSE_SCHEDULE_ROUTES,
	"/fall_2026/shared/policies/",
	"/fall_2026/shared/INSTRUCTOR_INFORMATION/",
	"/fall_2026/shared/policies/COURSE_DELIVERY/",
	"/fall_2026/shared/policies/ASSESSMENT/",
	"/fall_2026/shared/policies/EXTRA_CREDIT/",
	"/EXTRA_CREDIT_MOVIES/",
	"/fall_2026/shared/policies/ATTENDANCE_AND_ACCOMMODATIONS/",
	"/fall_2026/shared/policies/ACADEMIC_INTEGRITY/",
	"/fall_2026/shared/policies/COURSE_EXPECTATIONS/",
	"/fall_2026/shared/policies/INCLUSION_AND_SAFETY/",
	"/fall_2026/shared/policies/COURSE_ENROLLMENT/",
	"/fall_2026/shared/STUDENT_RESOURCES/",
	...STUDENT_SERVICE_ROUTES,
];

const VIEWPORTS = [
	{ name: "desktop", width: 1280, height: 900 },
	{ name: "mobile", width: 390, height: 844 },
];

const COLOR_SCHEMES = [
	{
		name: "light",
		materialScheme: "default",
		toggleName: "Switch to dark mode",
	},
	{
		name: "dark",
		materialScheme: "slate",
		toggleName: "Switch to light mode",
	},
];

const PUBLIC_SITE_URL = "https://vosslab.github.io/syllabus/";

async function getCourseTypography(page) {
	return page.evaluate(async () => {
		const fontSize = (selector) => {
			const element = document.querySelector(selector);
			if (!element) {
				throw new Error(`Missing typography test element: ${selector}`);
			}
			return Number.parseFloat(window.getComputedStyle(element).fontSize);
		};
		const body = document.querySelector("main p");
		if (!body) {
			throw new Error("Missing course body text for typography test");
		}
		const normalFaces = await document.fonts.load(
			'400 1em "Atkinson Hyperlegible Next"',
			"Il1O0",
		);
		const boldFaces = await document.fonts.load(
			'700 1em "Atkinson Hyperlegible Next"',
			"Il1O0",
		);
		const italicFaces = await document.fonts.load(
			'italic 400 1em "Atkinson Hyperlegible Next"',
			"Il1O0",
		);
		return {
			boldFaces: boldFaces.length,
			body: fontSize("main p"),
			bodyFamily: window.getComputedStyle(body).fontFamily,
			italicFaces: italicFaces.length,
			normalFaces: normalFaces.length,
			table: fontSize("main table td"),
		};
	});
}

function checkCourseTypography(typography, viewportName) {
	assert.ok(typography.bodyFamily.includes("Atkinson Hyperlegible Next"));
	assert.ok(typography.normalFaces > 0, `${viewportName} regular font did not load`);
	assert.ok(typography.boldFaces > 0, `${viewportName} bold font did not load`);
	assert.ok(typography.italicFaces > 0, `${viewportName} italic font did not load`);
	assert.ok(
		typography.table >= typography.body,
		`${viewportName} table text ${typography.table}px is smaller than course text ${typography.body}px`,
	);
}

async function checkExternalLinkBehavior(page, siteOrigin, route) {
	const linkState = await page.evaluate(({ localOrigin, publicSiteUrl }) => {
		const publicSite = new URL(publicSiteUrl);
		const publicSitePath = publicSite.pathname.replace(/\/$/, "");
		const externalLinks = [...document.querySelectorAll("a[href]")].filter((link) => {
			const isWebLink = link.protocol === "http:" || link.protocol === "https:";
			if (!isWebLink || link.origin === localOrigin) {
				return false;
			}
			const isWithinPublicSite =
				link.hostname === publicSite.hostname &&
				link.port === publicSite.port &&
				(link.pathname === publicSitePath ||
					link.pathname.startsWith(`${publicSitePath}/`));
			return !isWithinPublicSite;
		});
		const violations = externalLinks.flatMap((link) => {
			const describedBy = new Set(
				(link.getAttribute("aria-describedby") || "").split(/\s+/).filter(Boolean),
			);
			const relTokens = new Set(link.rel.split(/\s+/).filter(Boolean));
			const hasNewTabDescription = [...describedBy].some((descriptionId) => {
				const description = document.getElementById(descriptionId);
				const style = description && window.getComputedStyle(description);
				const bounds = description?.getBoundingClientRect();
				return (
					description?.classList.contains("md-visually-hidden") &&
					description.textContent.trim() === "Opens in a new tab." &&
					style.visibility === "visible" &&
					style.display !== "none" &&
					bounds.width > 0 && bounds.width <= 1 &&
					bounds.height > 0 && bounds.height <= 1 &&
					description.getAttribute("aria-hidden") !== "true"
				);
			});
			if (
				link.target === "_blank" &&
				relTokens.has("noopener") &&
				hasNewTabDescription
			) {
				return [];
			}
			return [{
				href: link.href,
				ariaDescribedBy: link.getAttribute("aria-describedby"),
				rel: link.rel,
				target: link.target,
			}];
		});
		return { count: externalLinks.length, violations };
	}, { localOrigin: siteOrigin, publicSiteUrl: PUBLIC_SITE_URL });
	assert.ok(linkState.count > 0, `${route} has no external links to exercise`);
	assert.deepEqual(
		linkState.violations,
		[],
		`${route} has external links without safe, accessible new-tab behavior`,
	);
}

async function checkCourseInformationTable(page, viewportName) {
	const table = page.locator("table.table-layout--key-value").first();
	await table.waitFor({ state: "visible" });
	assert.deepEqual(await table.getByRole("columnheader").allTextContents(), [
		"Field",
		"Information",
	]);
	const metrics = await table.evaluate((element) => {
		const container = element.closest(".md-typeset__table");
		if (!container) {
			throw new Error("Course-information table is missing its width owner");
		}
		return {
			clientWidth: container.clientWidth,
			scrollWidth: container.scrollWidth,
		};
	});
	assert.ok(
		metrics.scrollWidth <= metrics.clientWidth + 1,
		`Course-information table scrolls horizontally at ${viewportName}: ` +
			`${metrics.scrollWidth}px inside ${metrics.clientWidth}px`,
	);
}

function downloadPaths(codes, term) {
	return [...codes].flatMap((code) => {
		const fileCode = code.replace(/[ /]/g, "_");
		return ["pdf", "docx"].map((format) => `/downloads/Voss-${fileCode}-${term}-Syllabus.${format}`);
	});
}

async function checkSyllabusDownloads(page, links, expectedPaths, checkFocus = false) {
	const actualDownloadPaths = [];
	for (const downloadLink of await links.all()) {
		const downloadUrl = new URL(await downloadLink.getAttribute("href"), page.url());
		actualDownloadPaths.push(downloadUrl.pathname);
		assert.equal(downloadUrl.origin, new URL(page.url()).origin);
		const downloadResponse = await page.request.get(downloadUrl.href);
		assert.equal(downloadResponse.status(), 200, `${downloadUrl.pathname} did not load`);
		if (checkFocus) {
			await downloadLink.focus();
			assert.equal(await downloadLink.evaluate((element) => element.matches(":focus-visible")), true);
		}
	}
	assert.deepEqual(actualDownloadPaths.sort(), expectedPaths.sort(), `${page.url()} syllabus links`);
}

async function checkTermCourseList(page, courses, term, syllabusLabel) {
	const article = page.getByRole("article");
	const links = await article.locator(".term-course-link").evaluateAll((courseLinks) => (
		courseLinks.map((link) => new URL(link.href).pathname).sort()
	));
	assert.deepEqual(links, [...courses.keys()].sort(), `${page.url()} course links`);
	const downloads = article.getByRole("link", {
		name: new RegExp(`^(BIOL|BCHM) .+ ${syllabusLabel} \\((PDF|DOCX)\\)$`),
	});
	assert.equal(await downloads.count(), await article.locator(".term-download-link").count());
	await checkSyllabusDownloads(page, downloads, downloadPaths(courses.values(), term));
}

async function checkCourseContentsNavigation(page, siteOrigin, courseRoute) {
	const contentsNavigation = page.getByRole("navigation", {
		name: "Find what you need",
	});
	await contentsNavigation.waitFor({ state: "visible" });
	const contentsLinks = await contentsNavigation.getByRole("link").all();
	assert.ok(contentsLinks.length > 0, "Course contents navigation has no links");
	const spring = SPRING_COURSES.has(courseRoute);
	const instructorLink = contentsNavigation.getByRole("link", {
		name: "Instructor information",
	});
	assert.equal(
		await instructorLink.count(),
		1,
		"Course contents must link to one instructor-information page",
	);
	const instructorDestination = new URL(
		await instructorLink.getAttribute("href"),
		page.url(),
	);
	const termRoute = spring ? "/spring_2027/" : "/fall_2026/";
	assert.equal(instructorDestination.pathname, `${termRoute}shared/INSTRUCTOR_INFORMATION/`);
	const requiredPaths = [
		...(spring ? ["info", "goals", "grades", "schedule"] : [
			"COURSE_DETAILS", "COURSE_LEARNING_FRAMEWORK", "ASSIGNMENTS_AND_GRADING", "SCHEDULE",
		]).map((segment) => `${courseRoute}${segment}/`),
		`${termRoute}shared/policies/`,
		`${termRoute}shared/STUDENT_RESOURCES/`,
		...(spring ? [SCHAUMBURG_ROUTE] : []),
	];
	const destinations = [];
	const sectionNumbers = [];
	for (const contentsLink of contentsLinks) {
		const title = (await contentsLink.locator(".course-page-links__title").textContent()).trim();
		const description = contentsLink.locator(".course-page-links__description");
		assert.ok(title, "Course contents link has no title");
		const sectionNumber = title.match(/^\d+/)?.[0];
		if (spring) {
			sectionNumbers.push(sectionNumber);
		}
		assert.ok(
			(await description.textContent()).trim(),
			"Course contents link has no description",
		);
		const linkBox = await contentsLink.boundingBox();
		assert.ok(linkBox, "Course contents link is not rendered");
		assert.ok(linkBox.height >= 44, `Course contents link is only ${linkBox.height}px tall`);
		const destination = new URL(await contentsLink.getAttribute("href"), page.url());
		destinations.push(destination.pathname);
		assert.equal(destination.origin, siteOrigin);
		const destinationResponse = await page.request.get(destination.href);
		assert.equal(destinationResponse.status(), 200, `${destination.pathname} did not load`);
		if (spring && sectionNumber) {
			const heading = await page.evaluate((html) => {
				const destinationDocument = new DOMParser().parseFromString(html, "text/html");
				return destinationDocument.querySelector("article h1")?.textContent;
			}, await destinationResponse.text());
			assert.equal(
				heading?.trim().match(/^\d+/)?.[0],
				sectionNumber,
				`${destination.pathname} heading number must match its contents card`,
			);
		}
		await contentsLink.focus();
		assert.equal(
			await contentsLink.evaluate((element) => element.matches(":focus-visible")),
			true,
		);
	}
	if (spring) {
		assert.equal(destinations[6], `${termRoute}shared/IMPORTANT_DATES/`, `${courseRoute} must link University dates as section 7`);
	}
	for (const requiredPath of requiredPaths) {
		assert.ok(destinations.includes(requiredPath), `${courseRoute} lacks a link to ${requiredPath}`);
	}
	if (spring) {
		assert.deepEqual(
			sectionNumbers.slice(0, 8),
			["1", "2", "3", "4", "5", "6", "7", "8"],
			`${courseRoute} must number the first eight contents cards in order`,
		);
		assert.ok(
			sectionNumbers.slice(8).every((number) => number === undefined),
			`${courseRoute} must leave cards after section 8 unnumbered`,
		);
	}
	const firstLink = contentsLinks[0];
	const firstDestination = new URL(await firstLink.getAttribute("href"), page.url());
	await firstLink.click();
	await page.waitForURL(firstDestination.href);
}

async function checkMobileTableFit(table) {
	await table.waitFor({ state: "visible" });
	const fits = await table.evaluate((element) => {
		const wrapper = element.closest(".md-typeset__scrollwrap");
		return wrapper && wrapper.scrollWidth <= wrapper.clientWidth + 1;
	});
	assert.ok(fits, "Responsive table requires horizontal scrolling");
}

async function checkMobilePointPlan(page, expectedPoints) {
	const table = page.locator("main table.table-layout--point-plan");
	await checkMobileTableFit(table);
	assert.equal(await table.getByRole("columnheader", { name: "Your points" }).count(), 1);
	const possiblePoints = await table.locator("tbody tr > td:first-of-type").all();
	const displayedPoints = [];
	for (const cell of possiblePoints) {
		assert.ok(await cell.isVisible(), "Possible points are hidden on mobile");
		displayedPoints.push((await cell.textContent()).trim());
	}
	assert.deepEqual(displayedPoints, expectedPoints.map(String), `${page.url()} possible points`);
	const pointCells = await table.locator("tbody tr > td:last-child").all();
	assert.equal(pointCells.length, expectedPoints.length, "Expected a Your points cell for each assessment");
	for (const cell of pointCells) {
		assert.equal((await cell.textContent()).trim(), "", "Your points must remain blank");
		const label = cell.locator('.table-cell-label[data-label="Your points"][aria-hidden="true"]');
		assert.ok(await label.isVisible(), "Mobile Your points label is missing");
	}
}

async function checkMobileBiotechSchedule(page) {
	const table = page.locator("main table.table-layout--schedule");
	await checkMobileTableFit(table);
	const dates = await table.getByRole("rowheader").and(table.locator('th[scope="row"]')).all();
	assert.deepEqual(await Promise.all(dates.map(async (date) => (await date.textContent()).trim())), [
		"Thu, Sep 3", "Thu, Sep 10", "Thu, Sep 17", "Thu, Sep 24", "Thu, Oct 1", "Thu, Oct 8",
		"Thu, Oct 15", "Thu, Oct 22", "Thu, Oct 29", "Fri, Oct 30", "Thu, Nov 5", "Thu, Nov 12",
		"Thu, Nov 19", "Thu, Nov 26", "Thu, Dec 3", "Thu, Dec 10", "Thu, Dec 17", "Thu, Dec 24",
	]);
	for (const date of dates) {
		assert.ok(await date.isVisible(), `Missing mobile schedule date ${await date.textContent()}`);
	}
}

async function checkMobileSchaumburgGuide(page) {
	const article = page.getByRole("article");
	const entrance = article.locator('figure img[src$="/schaumburg_entrance.jpg"]');
	await entrance.waitFor({ state: "visible" });
	assert.ok((await entrance.getAttribute("alt"))?.trim(), "Entrance photo needs alternative text");
	await entrance.evaluate((image) => image.decode());
	const source = await entrance.evaluate((image) => image.currentSrc);
	assert.equal(new URL(source).origin, new URL(page.url()).origin, "Serve the entrance photo locally");
	const map = article.locator(".schaumburg-map a img");
	await map.waitFor({ state: "visible" });
	assert.ok((await map.getAttribute("alt"))?.trim(), "Route map needs alternative text");
	const mapMetrics = await map.evaluate(async (image) => {
		await image.decode();
		const imageBounds = image.getBoundingClientRect();
		const articleBounds = image.closest("article").getBoundingClientRect();
		return {
			source: image.currentSrc,
			destination: image.closest("a").href,
			fits: imageBounds.left >= articleBounds.left - 1 && imageBounds.right <= articleBounds.right + 1,
		};
	});
	assert.equal(mapMetrics.destination, mapMetrics.source, "Map link must open the route map");
	assert.ok(mapMetrics.fits, "Route map must fit inside the mobile reading column");
	const directions = await article.innerText();
	for (const room of ["612", "550", "552", "600E", "600A", "102", "140"]) {
		assert.match(directions, new RegExp(`\\bSCH\\s+${room}\\b`), `Missing room SCH ${room} in guide text`);
	}
	assert.ok(
		await article.locator('a[href$="/schaumburg_first_floor_2017.webp"]').isVisible(),
		"Guide must link to the full first-floor plan",
	);
}

async function getResponsiveReadingMetrics(page, baseUrl, width) {
	await page.setViewportSize({ width, height: 900 });
	const response = await page.goto(
		`${baseUrl}/fall_2026/shared/policies/ACADEMIC_INTEGRITY/`,
		{ waitUntil: "domcontentloaded" },
	);
	assert.equal(response?.status(), 200, `Responsive typography route failed at ${width}px`);
	await page.locator("main h1").waitFor({ state: "visible" });
	return page.evaluate(() => {
		const body = document.querySelector("main p");
		const header = document.querySelector(".md-header__topic");
		const navigation = document.querySelector(".md-sidebar--primary .md-nav");
		const readingColumn = document.querySelector("main h1");
		if (!body || !header || !navigation || !readingColumn) {
			throw new Error("Responsive typography elements are missing");
		}
		const bodyFontSize = Number.parseFloat(window.getComputedStyle(body).fontSize);
		return {
			bodyFontSize,
			headerFontSize: Number.parseFloat(window.getComputedStyle(header).fontSize),
			navigationFontSize: Number.parseFloat(
				window.getComputedStyle(navigation).fontSize,
			),
			readingMeasure: readingColumn.getBoundingClientRect().width / bodyFontSize,
		};
	});
}

const siteRoot = path.join(REPO_ROOT, "site");
assert.ok(fs.existsSync(siteRoot), "site/ is missing; run python3 pipeline/build_site.py first");

const staticServer = await startStaticServer(siteRoot);
const siteOrigin = new URL(staticServer.baseUrl).origin;
const browser = await chromium.launch();

try {
	for (const colorScheme of COLOR_SCHEMES) {
		for (const viewport of VIEWPORTS) {
			const context = await browser.newContext({
				colorScheme: colorScheme.name,
				viewport: { width: viewport.width, height: viewport.height },
			});
			for (const route of ROUTES) {
				const page = await context.newPage();
				const externalFontRequests = [];
				const pageErrors = [];
				page.on("pageerror", (error) => pageErrors.push(error.message));
				page.on("request", (request) => {
					if (request.resourceType() !== "font") {
						return;
					}
					if (new URL(request.url()).origin !== siteOrigin) {
						externalFontRequests.push(request.url());
					}
				});
				const response = await page.goto(`${staticServer.baseUrl}${route}`, {
					waitUntil: "domcontentloaded",
				});
				assert.equal(
					response?.status(),
					200,
					`${route} did not load in ${viewport.name} ${colorScheme.name} mode`,
				);
				assert.equal(
					pageErrors.length,
					0,
					`${route} raised browser errors: ${pageErrors.join("; ")}`,
				);
				await page.locator("main h1").waitFor({ state: "visible" });
				await page.evaluate(() => document.fonts.ready);
				await checkExternalLinkBehavior(page, siteOrigin, route);
				assert.equal(
					await page.locator("body").getAttribute("data-md-color-scheme"),
					colorScheme.materialScheme,
				);
				if (route === "/") {
					await page
						.getByTitle(colorScheme.toggleName, { exact: true })
						.waitFor({ state: "visible" });
				}
				const results = await new AxeBuilder({ page })
					.withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
					.analyze();
				assert.deepEqual(
					results.violations,
					[],
					`${route} ${viewport.name} ${colorScheme.name} accessibility violations:\n${JSON.stringify(results.violations, null, 2)}`,
				);
				const horizontalOverflow = await page.evaluate(() => {
					return document.documentElement.scrollWidth > window.innerWidth + 1;
				});
				assert.equal(
					horizontalOverflow,
					false,
					`${route} overflows the ${viewport.name} ${colorScheme.name} viewport`,
				);
				if (COURSE_INFORMATION_ROUTES.includes(route)) {
					await checkCourseInformationTable(
						page,
						`${viewport.width}px ${colorScheme.name}`,
					);
					assert.equal(
						await page
							.getByRole("heading", { name: "Instructor information" })
							.count(),
						0,
						`${route} still embeds instructor information`,
					);
				}
				if (COURSE_ROUTES.includes(route)) {
					checkCourseTypography(
						await getCourseTypography(page),
						`${viewport.name} ${colorScheme.name}`,
					);
				}
				if (viewport.name === "mobile" && FALL_POSSIBLE_POINTS.has(route)) {
					await checkMobilePointPlan(page, FALL_POSSIBLE_POINTS.get(route));
				}
				if (viewport.name === "mobile" && route === "/fall_2026/biotech/SCHEDULE/") {
					await checkMobileBiotechSchedule(page);
				}
				if (viewport.name === "mobile" && route === SCHAUMBURG_ROUTE) {
					await checkMobileSchaumburgGuide(page);
				}
				assert.deepEqual(
					externalFontRequests,
					[],
					`${route} ${viewport.name} ${colorScheme.name} requested external fonts`,
				);
				await page.close();
			}
			await context.close();
		}
	}

	for (const width of [320, 480, 768, 1920]) {
		const context = await browser.newContext({ viewport: { width, height: 900 } });
		for (const route of COURSE_INFORMATION_ROUTES) {
			const page = await context.newPage();
			const response = await page.goto(`${staticServer.baseUrl}${route}`, {
				waitUntil: "domcontentloaded",
			});
			assert.equal(response?.status(), 200, `${route} did not load at ${width}px`);
			await checkCourseInformationTable(page, `${width}px`);
			await page.close();
		}
		await context.close();
	}

	for (const [courseRoute, courseCode] of COURSES) {
		const contentsPage = await browser.newPage();
		const contentsResponse = await contentsPage.goto(`${staticServer.baseUrl}${courseRoute}`);
		assert.equal(contentsResponse?.status(), 200, `${courseRoute} did not load`);
		const article = contentsPage.getByRole("article");
		assert.ok((await article.locator("h1").textContent()).startsWith(courseCode));
		const spring = SPRING_COURSES.has(courseRoute);
		if (spring) {
			const articleText = await article.innerText();
			assert.doesNotMatch(articleText, /\b(?:draft|preliminary|trial|pilot|preview)\b/i);
			if (courseRoute === "/sp27/301/") {
				assert.match(articleText, /\bSCH\s+612\b/, "BIOL 301 lecture must list its classroom");
				assert.match(articleText, /\bin[- ]person\b/i, "BIOL 301 lecture must meet in person");
				assert.doesNotMatch(articleText, /\b(?:Zoom|hybrid)\b/i, "BIOL 301 lecture offers in-person meetings only");
			}
		}
		const links = article.locator(".syllabus-downloads").getByRole("link", {
			name: spring ? /^Download the syllabus \((PDF|DOCX)\)$/i : /complete course syllabus \((PDF|DOCX)\)$/i,
		});
		const term = spring ? "Spring_2027" : "Fall_2026";
		await checkSyllabusDownloads(contentsPage, links, downloadPaths([courseCode], term), true);
		await checkCourseContentsNavigation(contentsPage, siteOrigin, courseRoute);
		await contentsPage.close();
	}

	const themeContext = await browser.newContext({ colorScheme: "light" });
	const homePage = await themeContext.newPage();
	await homePage.goto(`${staticServer.baseUrl}/`);
	const faviconLink = homePage.locator('link[rel="icon"]');
	const faviconUrl = new URL(await faviconLink.getAttribute("href"), homePage.url());
	assert.equal(faviconUrl.pathname, "/assets/images/favicon.svg");
	const faviconResponse = await homePage.request.get(faviconUrl.href);
	assert.equal(faviconResponse.status(), 200, "Protein favicon did not load");
	assert.match(faviconResponse.headers()["content-type"], /^image\/svg\+xml/);
	const homeMain = homePage.getByRole("article");
	await homeMain.getByRole("heading", { level: 1, name: "Spring 2027 course syllabi" }).waitFor();
	await checkTermCourseList(homePage, SPRING_COURSES, "Spring_2027", "syllabus");
	const archiveLink = homeMain.getByRole("link", { name: "Fall 2026 archive", exact: true });
	assert.equal(new URL(await archiveLink.getAttribute("href"), homePage.url()).pathname, "/fall_2026/");
	const blackboardLink = homeMain.getByRole("link", {
		name: "Roosevelt Blackboard",
	});
	const articleExternalIcon = await blackboardLink.evaluate((element) => {
		return getComputedStyle(element, "::after").content;
	});
	assert.notEqual(articleExternalIcon, "none");
	const footerSocialLink = homePage.locator(".md-footer .md-social__link").first();
	const footerExternalIcon = await footerSocialLink.evaluate((element) => {
		return getComputedStyle(element, "::after").content;
	});
	assert.equal(footerExternalIcon, "none");
	await homeMain
		.getByRole("heading", { name: "Blackboard and private course materials" })
		.waitFor();
	assert.equal(await homeMain.getByRole("heading", { name: "Archived terms" }).count(), 0);
	assert.equal(await homeMain.getByRole("heading", { name: "Secure course access" }).count(), 0);
	await homePage.getByTitle("Switch to dark mode", { exact: true }).click();
	await homePage.waitForFunction(() => document.body.dataset.mdColorScheme === "slate");
	await homePage.goto(`${staticServer.baseUrl}/fall_2026/genetics/`);
	assert.equal(await homePage.locator("body").getAttribute("data-md-color-scheme"), "slate");
	await homePage.getByTitle("Switch to light mode", { exact: true }).click();
	await homePage.waitForFunction(() => document.body.dataset.mdColorScheme === "default");
	await homePage.close();
	await themeContext.close();

	const accommodationPage = await browser.newPage();
	await accommodationPage.goto(
		`${staticServer.baseUrl}/fall_2026/shared/policies/ATTENDANCE_AND_ACCOMMODATIONS/`,
	);
	await accommodationPage.getByRole("heading", { name: "Attendance policy" }).waitFor();
	await accommodationPage.getByRole("heading", { name: "Disability accommodations" }).waitFor();
	assert.equal(
		await accommodationPage.getByRole("heading", {
			name: "Lab attendance and weekly preparation score",
		}).count(),
		0,
	);
	assert.equal(await accommodationPage.getByRole("table").count(), 0);
	await accommodationPage.close();

	const gradingPage = await browser.newPage();
	await gradingPage.goto(`${staticServer.baseUrl}/fall_2026/shared/policies/ASSESSMENT/`);
	const gradeTable = gradingPage.getByRole("table").first();
	await gradeTable.waitFor();
	assert.deepEqual(await gradeTable.getByRole("columnheader").allTextContents(), [
		"Percentage",
		"Grade",
	]);
	await gradingPage.close();

	const termPage = await browser.newPage();
	await termPage.goto(`${staticServer.baseUrl}/spring_2027/biol_301_lecture/SCHEDULE/?slide=1#unit-2`);
	await termPage.waitForURL(`${staticServer.baseUrl}/sp27/301/schedule/?slide=1#unit-2`);
	await termPage.locator("#unit-2").waitFor();
	await termPage.goto(`${staticServer.baseUrl}/spring_2027/`);
	await checkTermCourseList(termPage, SPRING_COURSES, "Spring_2027", "syllabus");
	await termPage.goto(`${staticServer.baseUrl}/fall_2026/`);
	await checkTermCourseList(termPage, FALL_COURSES, "Fall_2026", "complete syllabus");
	const searchResponse = await termPage.request.get(`${staticServer.baseUrl}/search/search_index.json`);
	assert.equal(searchResponse.status(), 200, "Search index did not load");
	const searchIndex = await searchResponse.json();
	const searchLocations = searchIndex.docs.map(({ location }) => `/${location}`);
	assert.ok(searchLocations.includes("/spring_2027/"), "Search index omits the current term");
	assert.ok(searchLocations.every((location) => !location.startsWith("/fall_2026/")), "Search index includes the archive");
	await termPage.close();

	const coursePage = await browser.newPage();
	await coursePage.goto(`${staticServer.baseUrl}/fall_2026/genetics/`);
	const courseMain = coursePage.getByRole("article");
	await courseMain.getByRole("link", { name: "Course information" }).waitFor();
	await courseMain.getByRole("link", { name: "Instructor information" }).waitFor();
	await courseMain
		.getByRole("link", { name: "Learning Objectives, Outcomes, and Goals" })
		.waitFor();
	await courseMain.getByRole("link", { name: "Dr. Voss course policies" }).waitFor();
	await courseMain.getByRole("link", { name: "Help and student services" }).waitFor();
	const layoutOrder = await coursePage.evaluate(() => {
		const pageLinks = document.querySelector(".course-page-links");
		const courseTable = document.querySelector("main table");
		const downloads = document.querySelector(".syllabus-downloads");
		if (!pageLinks || !courseTable || !downloads) {
			throw new Error("Course landing page is missing required content groups");
		}
		return {
			linksBeforeTable: Boolean(
				pageLinks.compareDocumentPosition(courseTable) & Node.DOCUMENT_POSITION_FOLLOWING,
			),
			tableBeforeDownloads: Boolean(
				courseTable.compareDocumentPosition(downloads) & Node.DOCUMENT_POSITION_FOLLOWING,
			),
		};
	});
	assert.equal(layoutOrder.linksBeforeTable, true, "Course-page links must precede the summary");
	assert.equal(
		layoutOrder.tableBeforeDownloads,
		true,
		"Complete-syllabus downloads must follow the summary",
	);
	await coursePage.close();

	const responsivePage = await browser.newPage();
	const desktopReading = await getResponsiveReadingMetrics(
		responsivePage,
		staticServer.baseUrl,
		1280,
	);
	const wideReading = await getResponsiveReadingMetrics(
		responsivePage,
		staticServer.baseUrl,
		2004,
	);
	assert.equal(
		wideReading.bodyFontSize,
		desktopReading.bodyFontSize,
		"Widening the browser must not enlarge body text",
	);
	assert.equal(
		wideReading.navigationFontSize,
		desktopReading.navigationFontSize,
		"Widening the browser must not enlarge navigation text",
	);
	assert.equal(
		wideReading.headerFontSize,
		desktopReading.headerFontSize,
		"Widening the browser must not enlarge header text",
	);
	assert.ok(
		wideReading.readingMeasure > desktopReading.readingMeasure,
		"Widening the browser must increase the reading measure",
	);
	await responsivePage.close();
} finally {
	await browser.close();
	await staticServer.close();
}

console.log("PASS: syllabus browser accessibility audit");
