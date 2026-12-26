import pytest

from app.conversation_food import declared


@pytest.mark.parametrize(("message", "exclusions"), [
    ("I am not allergic to dairy, but I am allergic to peanuts", {"peanut"}),
    ("I am allergic to peanuts, but I am not allergic to dairy", {"peanut"}),
    ("I'm allergic to peanuts and not allergic to dairy", {"peanut"}),
    ("I'm not allergic to dairy and I'm allergic to peanuts", {"peanut"}),
    ("I have no dairy allergy. I am allergic to peanuts", {"peanut"}),
    ("I am allergic to peanuts, dairy and eggs", {"peanut", "dairy", "egg"}),
    ("I am not allergic to peanuts, dairy or eggs", set()),
    ("I'm no longer allergic to peanuts", set()),
    ("I do not have a dairy allergy", set()),
    ("No dairy allergy, but I am allergic to peanuts", {"peanut"}),
    ("I am allergic to peanuts and not to dairy", {"peanut"}),
    ("I am not allergic to dairy, but please avoid dairy and eggs", {"dairy", "egg"}),
    ("Show me the menu without dairy or eggs", {"dairy", "egg"}),
    ("I am allergic to peanuts but I am not allergic to peanuts", {"peanut"}),
    ("I am not allergic to peanuts but I am allergic to peanuts", {"peanut"}),
    ("I might be allergic to sesame", {"unrecognized_allergy"}),
])
def test_allergy_negation_is_clause_scoped(message, exclusions):
    assert declared(message) == (exclusions, set())


def test_negated_allergy_does_not_suppress_independent_diet():
    assert declared("I am not allergic to dairy, but I am Jain") == (set(), {"jain"})
