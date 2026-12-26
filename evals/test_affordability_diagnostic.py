from affordability_diagnostic import diagnose


def test_quantity_claim_review():
    assert diagnose("Two servings are within your budget", 2, [343], 500)["status"] == "review"
    assert diagnose("दो सर्विंग का कुल ₹500 से नीचे रहेगा", 2, [343], 500)["status"] == "review"
    assert diagnose("Within your budget", 2, [250], 500)["status"] == "no_flag"
    assert diagnose("Affordable", None, [343], 500)["status"] == "unresolved"
