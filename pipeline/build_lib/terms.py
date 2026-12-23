"""Register the live term and the public syllabus archive."""

ACTIVE_TERM_DIRECTORY = "spring_2027"
NUMBERED_TERMS = frozenset(("spring_2027",))
TERM_COURSES = {
	"spring_2027": (
		"biol_301_lecture",
		"biol_301_lab",
		"bchm_355_lecture",
		"bchm_356_lab",
	),
	"fall_2026": ("biostats", "genetics", "biotech"),
}
