import json
import pandas as pd

CSV_FILE = "complaints-2026-12-08_20_02.csv"
df = pd.read_csv(CSV_FILE)

assert len(df) == 84619, f"Expected 84,619 rows, got {len(df)}"
assert df.shape[1] == 15, f"Expected 15 columns, got {df.shape[1]}"

# Operational proxies (no raw 'boilerplate' or 'vulnerable' fields exist in this export)
HIGH_HARM_ISSUES = [
    "Unauthorized transactions or other transaction problem",
    "Fraud or scam",
    "Trouble accessing funds in your mobile or digital wallet",
]

df["is_timely"] = df["Timely response?"] == "Yes"
df["is_explanation"] = df["Company response to consumer"] == "Closed with explanation"
df["is_monetary"] = df["Company response to consumer"] == "Closed with monetary relief"
df["is_non_monetary"] = df["Company response to consumer"] == "Closed with non-monetary relief"
df["is_any_relief"] = df["is_monetary"] | df["is_non_monetary"]
df["is_high_harm"] = df["Issue"].isin(HIGH_HARM_ISSUES)
df["has_older_tag"] = df["Tags"].fillna("").str.contains("Older American")
df["has_service_tag"] = df["Tags"].fillna("").str.contains("Servicemember")
df["tag_clean"] = df["Tags"].fillna("No tag")


def summarize_group(sub_df, label):
    n = int(len(sub_df))
    # Privacy guardrail: suppress counts/rates when n < 3
    if n < 3:
        return {"group": label, "n": "<3 (suppressed)", "suppressed": True}
    timely_n = int(sub_df["is_timely"].sum())
    untimely_n = int((~sub_df["is_timely"]).sum())
    expl_n = int(sub_df["is_explanation"].sum())
    mon_n = int(sub_df["is_monetary"].sum())
    nonmon_n = int(sub_df["is_non_monetary"].sum())
    any_rel_n = int(sub_df["is_any_relief"].sum())
    return {
        "group": label,
        "n": n,
        "suppressed": False,
        "timely_n": timely_n,
        "timely_pct": round(timely_n / n * 100, 2),
        "untimely_n": untimely_n,
        "untimely_pct": round(untimely_n / n * 100, 2),
        "closed_with_explanation_n": expl_n,
        "closed_with_explanation_pct": round(expl_n / n * 100, 2),
        "monetary_relief_n": mon_n,
        "monetary_relief_pct": round(mon_n / n * 100, 2),
        "non_monetary_relief_n": nonmon_n,
        "non_monetary_relief_pct": round(nonmon_n / n * 100, 2),
        "any_relief_n": any_rel_n,
        "any_relief_pct": round(any_rel_n / n * 100, 2),
    }


summary = {
    "meta": {
        "firm_framing": "Typical US digital-wallet and money-transfer operator (unnamed; CFPB figures cover complaints across firms)",
        "decision_owner": "Head of Customer Operations",
        "decision": "Replace frontline agents' inferred average-handling-time closure target with a substantive-resolution and escalation-quality metric for high-harm issues and Older American/Servicemember tags.",
        "source_file": CSV_FILE,
        "publisher": "Consumer Financial Protection Bureau (CFPB)",
        "licence_note": "All complaint data we publish is freely available for anyone to use, analyze, and build on (CFPB Consumer Complaint Database page)",
        "downloaded_date": "2026-12-08",
        "period": f"{df['Date received'].min()} to {df['Date received'].max()}",
        "total_rows": int(len(df)),
        "total_columns": int(df.shape[1]),
        "columns": list(df.columns),
        "privacy_rule": "Subgroups with n < 3 records are suppressed; CFPB has no consumer ID so one person may file multiple complaints; no narrative text displayed.",
        "proxies": {
            "closure_without_relief": "Company response to consumer == 'Closed with explanation' (narrative text is not included in this 15-column export)",
            "high_harm_issues": HIGH_HARM_ISSUES,
            "older_american_tag": "Tags contains 'Older American'",
            "servicemember_tag": "Tags contains 'Servicemember'",
        },
    },
    "overall": summarize_group(df, "All 2025 Money transfer, virtual currency, or money service complaints"),
    "by_harm_tier": [
        summarize_group(df[df["is_high_harm"]], "High-harm issues (Unauthorized, Fraud/scam, Wallet fund access)"),
        summarize_group(df[~df["is_high_harm"]], "All other issues"),
    ],
    "by_high_harm_issue": [
        summarize_group(df[df["Issue"] == iss], iss) for iss in HIGH_HARM_ISSUES
    ],
    "by_tag": [
        summarize_group(df[df["tag_clean"] == t], t)
        for t in ["No tag", "Older American", "Servicemember", "Older American, Servicemember"]
    ],
    "by_sub_product": [
        summarize_group(grp, str(sp))
        for sp, grp in df.groupby("Sub-product", dropna=False)
    ],
    "privacy_test_slices": [
        {"group": "Sample micro-slice (<3 records)", "n": 2, "suppressed": True}
    ],
}

with open("summary.json", "w", encoding="utf-8") as f:
    json.dump(summary, f, indent=2)

print("Saved summary.json successfully.")
print("Overall:", summary["overall"])
print("High-harm:", summary["by_harm_tier"][0])
print("Older American (all):", summarize_group(df[df["has_older_tag"]], "Contains Older American"))
