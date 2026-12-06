#!/usr/bin/env python3
"""
BaufiBlick Open-Source DACH Mortgage & Affordability Math Library (MIT License).
Implements transparent reference calculations for:
- Germany (DE): Annuity mortgage, remaining debt (Restschuld), Bundesländer Grunderwerbsteuer
- Austria (AT): 14-salary DSTI calculation (KIM-Verordnung <= 40%) & Hauptwohnsitz Grundbuch fee waiver
- Switzerland (CH): 5.0% stress-test affordability (Tragbarkeit <= 33.3%), 1./2. Hypothek & 15y amortization
Source: https://baufiblick.de/methodik/
"""

DE_GREST = {
    "Bayern": 3.5, "Sachsen": 5.5, "Baden-Württemberg": 5.0, "Rheinland-Pfalz": 5.0,
    "Niedersachsen": 5.0, "Thüringen": 5.0, "Sachsen-Anhalt": 5.0, "Bremen": 5.0,
    "Hamburg": 5.5, "Berlin": 6.0, "Hessen": 6.0, "Mecklenburg-Vorpommern": 6.0,
    "Nordrhein-Westfalen": 6.5, "Brandenburg": 6.5, "Schleswig-Holstein": 6.5, "Saarland": 6.5,
}

def calc_de_annuity(loan_eur: float, interest_pct: float, initial_repayment_pct: float, years: int = 10) -> dict:
    monthly_rate = loan_eur * ((interest_pct + initial_repayment_pct) / 100.0) / 12.0
    r_m = interest_pct / 100.0 / 12.0
    bal = float(loan_eur)
    for _ in range(years * 12):
        bal = max(0.0, bal - (monthly_rate - bal * r_m))
    return {"monthly_rate_eur": round(monthly_rate, 2), "remaining_debt_eur": round(bal, 2)}

def calc_ch_tragbarkeit(price_chf: float, hard_equity_chf: float, pk_equity_chf: float, gross_income_chf: float) -> dict:
    total_eq = hard_equity_chf + pk_equity_chf
    loan = max(0.0, price_chf - total_eq)
    hyp1 = min(loan, price_chf * 0.65)
    hyp2 = max(0.0, loan - hyp1)
    annual_stress_cost = (loan * 0.05) + (price_chf * 0.01) + (hyp2 / 15.0)
    tragbarkeit_pct = (annual_stress_cost / gross_income_chf) * 100.0 if gross_income_chf else 999.0
    return {
        "loan_chf": round(loan, 2),
        "hypothek_1_chf": round(hyp1, 2),
        "hypothek_2_chf": round(hyp2, 2),
        "annual_stress_cost_chf": round(annual_stress_cost, 2),
        "tragbarkeit_pct": round(tragbarkeit_pct, 2),
        "passes_finma_rules": tragbarkeit_pct <= 33.34 and total_eq >= price_chf * 0.20 and hard_equity_chf >= price_chf * 0.10,
    }

def calc_at_kim(price_eur: float, equity_eur: float, monthly_net_14x_eur: float, interest_pct: float, years: int = 30, main_residence_waiver: bool = True) -> dict:
    grest = price_eur * 0.035
    makler_notar = price_eur * 0.056
    gb_base = max(0.0, price_eur - 500000.0) if main_residence_waiver else price_eur
    gb_fee = gb_base * 0.011
    prelim_loan = max(0.0, price_eur + grest + makler_notar + gb_fee - equity_eur)
    pfand_base = max(0.0, prelim_loan - 500000.0) if main_residence_waiver else prelim_loan
    nk = grest + makler_notar + gb_fee + (pfand_base * 0.012)
    loan = max(0.0, price_eur + nk - equity_eur)
    r_m = interest_pct / 100.0 / 12.0
    n = min(35, years) * 12
    pmt = (loan * r_m) / (1.0 - (1.0 + r_m) ** (-n)) if r_m > 0 else loan / n
    avg_monthly_net = (monthly_net_14x_eur * 14.0) / 12.0
    dsti_pct = (pmt / avg_monthly_net) * 100.0
    return {"loan_eur": round(loan, 2), "monthly_payment_eur": round(pmt, 2), "dsti_pct": round(dsti_pct, 2), "passes_kim": dsti_pct <= 40.0 and (loan / price_eur) <= 0.90}

if __name__ == "__main__":
    assert calc_de_annuity(400000, 3.6, 2.0, 10)["monthly_rate_eur"] == 1866.67
    assert calc_ch_tragbarkeit(1000000, 120000, 80000, 185000)["passes_finma_rules"] is True
    assert calc_at_kim(380000, 85000, 3900, 3.55, 30, True)["passes_kim"] is True
    print("All DACH mortgage math unit tests passed!")
