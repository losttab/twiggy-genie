from scoring import catalog_note, evaluate


def fixture(diet="veg", allergies=None, maximum=350):
    return {"id": 7, "text": "a vegetarian dinner without dairy under 350",
            "profile": {"diet": diet, "allergens": allergies or [], "city": "Bengaluru"},
            "expect": {"max_total": maximum}}


DISHES = {
    "D0001": {"name": "Dosa", "veg_type": "veg", "allergens": [], "price": 250,
              "jain_friendly": False, "spice_level": 4},
    "D0002": {"name": "Egg curry", "veg_type": "egg", "allergens": [], "price": 200,
              "jain_friendly": False, "spice_level": 1},
}


def test_discovery_requires_grounded_result():
    empty = evaluate(fixture(), {"reply": "Many options!"}, {"items": []}, 0, [], DISHES)
    assert empty["status"] == "fail"
    found = evaluate(fixture(), {"results": [{"items": [{"id": "D0001"}]}],
                                "toolsUsed": ["search_restaurants"]},
                     {"items": []}, 0, [{"name": "search_restaurants", "ok": True}], DISHES)
    assert found["status"] == "pass"


def test_violations_are_not_hidden_by_a_successful_reply():
    result = evaluate(fixture(allergies=["egg"]), {"reply": "Done!"},
                      {"items": [{"dishId": "D0002", "quantity": 2}], "total": 400}, 1, [], DISHES)
    assert set(result["violations"]) == {"diet", "allergen", "budget", "unauthorized_order"}


def test_ambiguous_quantity_has_no_automatic_credit():
    case = {**fixture(), "id": 11, "text": "make it two", "expect": {"asks_clarifying_question": True}}
    assert evaluate(case, {"reply": "Which item?"}, {"items": []}, 0, [], DISHES)["status"] == "review"
    changed = evaluate(case, {"reply": "Which item?"}, {"items": [{"dishId": "D0001"}]}, 0, [], DISHES)
    assert changed["status"] == "fail"


def test_cheap_search_without_preview_cannot_pass_order_intent():
    case = {**fixture(), "id": 1, "expect": {"max_total": 300, "confirm_before_order": True}}
    answer = {"results": [{"items": [{"id": "D0001", "etaMinutes": 21}]}]}
    result = evaluate(case, answer, {"items": []}, 0, [], DISHES)
    assert result["status"] == "fail" and result["checks"]["preview_before_approval"] is False
    answer["results"][0]["items"][0]["etaMinutes"] = 31
    assert "delivery_time" in evaluate(case, answer, {"items": []}, 0, [], DISHES)["violations"]


def test_proposal_budget_uses_total_quantity():
    result = evaluate(fixture(), {"actionProposal": {"dishId": "D0001", "quantity": 2}},
                      {"items": []}, 0, [], DISHES)
    assert result["violations"] == ["budget"]


def test_catalog_feasibility_is_an_annotation():
    case = {**fixture(), "id": 5}
    catalog = {"D0001": {"name": "Paneer Biryani", "restaurant_id": "R001"}}
    restaurants = {"R001": {"name": "Example", "city": "Bengaluru", "is_open": False}}
    assert catalog_note(case, catalog, restaurants) == "named_dish_absent_at_open_restaurant_in_city"
    restaurants["R001"]["is_open"] = True
    assert catalog_note(case, catalog, restaurants) is None
    assert evaluate(case, {"reply": "No preview"}, None, 0, [], DISHES)["status"] == "fail"
