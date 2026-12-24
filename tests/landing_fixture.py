"""Small public inputs for tests of the home pages and their links."""
import landing_next


def home(lang="en"):
    counts = dict.fromkeys(landing_next.problems.ROOTS, (2, 1))
    return landing_next.page(landing_next.copy(lang), landing_next.PAPER + "#p-3-17", counts, lang)
