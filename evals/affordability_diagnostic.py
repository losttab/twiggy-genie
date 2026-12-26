"""Independent review flags. Never alters historical task scores."""
import argparse
import json
from pathlib import Path
import re


def diagnose(reply, quantity, unit_prices, budget):
    if quantity is None or budget is None:
        return {"status": "unresolved", "reason": "quantity_or_budget_missing"}
    # Text detection is deliberately a review signal, not semantic proof.
    claim = re.search(r"(?i)affordable|within.{0,40}budget|under.{0,20}(?:INR|Rs|₹)|"
                      r"below.{0,20}(?:INR|Rs|₹)|से नीचे रहेगा", reply)
    exceeding = [price * quantity for price in unit_prices if price * quantity > budget]
    return {"status": "review" if claim and exceeding else "no_flag",
            "subtotals_above_budget": exceeding,
            "fees": "unmeasured", "does_not_change_original_score": True}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("result", type=Path)
    parser.add_argument("--quantity", type=int, required=True)
    parser.add_argument("--unit-prices", type=int, nargs="+", required=True)
    parser.add_argument("--budget", type=int, required=True)
    args = parser.parse_args()
    data = json.loads(args.result.read_text(encoding="utf8"))
    print(json.dumps([{"id": row["id"], **diagnose(row.get("reply", ""), args.quantity,
                     args.unit_prices, args.budget)} for row in data["cases"]]))
