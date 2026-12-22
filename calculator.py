from fractions import Fraction

def calculate_net_estate(assets: dict, liabilities: dict) -> dict:
    gross = sum(max(0.0, float(v)) for v in assets.values())
    funeral = max(0.0, float(liabilities.get("funeral", 0.0)))
    debts = max(0.0, float(liabilities.get("debts", 0.0)))
    after_funeral_and_debts = max(0.0, gross - funeral - debts)

    requested_will = max(0.0, float(liabilities.get("will", 0.0)))
    max_valid_will = after_funeral_and_debts / 3.0
    applied_will = min(requested_will, max_valid_will)
    will_capped = requested_will > max_valid_will

    net_estate = max(0.0, after_funeral_and_debts - applied_will)
    return {
        "gross": gross,
        "funeral": funeral,
        "debts": debts,
        "requested_will": requested_will,
        "applied_will": applied_will,
        "will_capped": will_capped,
        "max_valid_will": max_valid_will,
        "net_estate": net_estate
    }

def calculate_hanafi_shares(heirs: dict, gender_deceased: str) -> dict:
    husband = 1 if (gender_deceased == "Female" and heirs.get("husband", False)) else 0
    wives = int(heirs.get("wives", 0)) if gender_deceased == "Male" else 0
    father = 1 if heirs.get("father", False) else 0
    mother = 1 if heirs.get("mother", False) else 0
    sons = int(heirs.get("sons", 0))
    daughters = int(heirs.get("daughters", 0))
    full_brothers = int(heirs.get("full_brothers", 0))
    full_sisters = int(heirs.get("full_sisters", 0))

    has_children = (sons + daughters) > 0
    has_son = sons > 0
    total_siblings = full_brothers + full_sisters

    shares = {}
    notes = []

    if husband:
        shares["Husband"] = (Fraction(1, 4) if has_children else Fraction(1, 2), 1)
    if wives > 0:
        shares["Wife"] = (Fraction(1, 8) if has_children else Fraction(1, 4), wives)
    if mother:
        if has_children or total_siblings >= 2:
            shares["Mother"] = (Fraction(1, 6), 1)
        elif (husband or wives > 0) and father:
            spouse_share = Fraction(1, 2) if husband else Fraction(1, 4)
            shares["Mother"] = ((Fraction(1, 1) - spouse_share) * Fraction(1, 3), 1)
            notes.append("Applied Umariyyatayn rule: Mother receives 1/3 of the remainder after spouse's share.")
        else:
            shares["Mother"] = (Fraction(1, 3), 1)
    if father and (has_son or daughters > 0):
        shares["Father"] = (Fraction(1, 6), 1)
    if daughters > 0 and not has_son:
        shares["Daughter"] = (Fraction(1, 2) if daughters == 1 else Fraction(2, 3), daughters)

    assigned_total = sum(val[0] for val in shares.values())
    remainder = Fraction(1, 1) - assigned_total

    if remainder > 0:
        if has_son:
            total_parts = (sons * 2) + daughters
            shares["Son"] = (remainder * Fraction(sons * 2, total_parts), sons)
            if daughters > 0:
                shares["Daughter"] = (remainder * Fraction(daughters, total_parts), daughters)
                notes.append("Sons and daughters share the residue in a 2:1 ratio (Asabah bil-ghayr).")
        elif father:
            shares["Father"] = (shares.get("Father", (Fraction(0, 1), 1))[0] + remainder, 1)
            notes.append("Father receives the remaining residue as residuary (Asabah).")
        elif (full_brothers > 0 or full_sisters > 0) and not has_son and not father:
            if full_brothers > 0:
                total_parts = (full_brothers * 2) + full_sisters
                shares["Full Brother"] = (remainder * Fraction(full_brothers * 2, total_parts), full_brothers)
                if full_sisters > 0:
                    shares["Full Sister"] = (remainder * Fraction(full_sisters, total_parts), full_sisters)
            elif daughters > 0:
                shares["Full Sister"] = (remainder, full_sisters)
                notes.append("Full sister(s) act as residuary with daughter(s) (Asabah ma'a ghayr).")
            else:
                fs_share = Fraction(1, 2) if full_sisters == 1 else Fraction(2, 3)
                shares["Full Sister"] = (fs_share, full_sisters)

    total_frac = sum(val[0] for val in shares.values())
    if total_frac > 1:
        notes.append(f"Applied 'Awl (proportional reduction): sum of shares ({total_frac}) exceeded 1.")
        shares = {k: (v[0] / total_frac, v[1]) for k, v in shares.items()}
    elif total_frac < 1 and len(shares) > 0:
        spouse_keys = [k for k in shares if k in ("Husband", "Wife")]
        non_spouse_keys = [k for k in shares if k not in spouse_keys]
        if non_spouse_keys:
            spouse_total = sum(shares[k][0] for k in spouse_keys)
            non_spouse_total = sum(shares[k][0] for k in non_spouse_keys)
            available_for_radd = Fraction(1, 1) - spouse_total
            for k in non_spouse_keys:
                shares[k] = ((shares[k][0] / non_spouse_total) * available_for_radd, shares[k][1])
            notes.append("Applied Radd (return): surplus redistributed proportionally to blood heirs (excluding spouse).")

    excluded = []
    if (has_son or father) and total_siblings > 0:
        excluded.append("Full Brothers/Sisters excluded by living Son and/or Father.")

    return {"shares": shares, "notes": notes, "excluded": excluded}
