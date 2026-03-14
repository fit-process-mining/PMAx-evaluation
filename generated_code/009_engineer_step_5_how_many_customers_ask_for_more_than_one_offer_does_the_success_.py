import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Work on the current event log
log_df = api.event_log.copy()

# Define case id
case_col = "case:concept:name"

# -----------------------------
# 1) Count offers per customer/case
# -----------------------------
offers_per_case = (
    log_df.loc[log_df["OfferID"].notna(), [case_col, "OfferID"]]
    .drop_duplicates()
    .groupby(case_col, as_index=False)
    .agg(number_of_offers=("OfferID", "nunique"))
)

all_cases = log_df[[case_col]].drop_duplicates()
offers_per_case = all_cases.merge(offers_per_case, on=case_col, how="left")
offers_per_case["number_of_offers"] = offers_per_case["number_of_offers"].fillna(0).astype(int)

# -----------------------------
# 2) Define success at case level
# -----------------------------
case_success = (
    log_df.groupby(case_col)
    .agg(success=("concept:name", lambda x: bool((x == "O_Accepted").any())))
    .reset_index()
)

analysis_df = offers_per_case.merge(case_success, on=case_col, how="left")
analysis_df["success"] = analysis_df["success"].fillna(False)
analysis_df["more_than_one_offer"] = analysis_df["number_of_offers"] > 1

# -----------------------------
# 3) How many customers ask for more than one offer?
# -----------------------------
offer_count_summary = (
    analysis_df.groupby("more_than_one_offer", as_index=False)
    .agg(
        cases=(case_col, "count"),
        successful_cases=("success", "sum")
    )
)
offer_count_summary["success_rate"] = offer_count_summary["successful_cases"] / offer_count_summary["cases"]

api.save_dataframe(
    offer_count_summary,
    description="Number of cases with more than one offer versus zero or one offer, including success rates."
)

multi_offer_counts = pd.DataFrame(
    {
        "metric": [
            "total_cases",
            "cases_with_more_than_one_offer",
            "share_with_more_than_one_offer",
            "baseline_success_rate_all_cases",
            "success_rate_more_than_one_offer",
            "success_rate_zero_or_one_offer"
        ],
        "value": [
            int(analysis_df[case_col].nunique()),
            int(analysis_df["more_than_one_offer"].sum()),
            float(analysis_df["more_than_one_offer"].mean()),
            float(analysis_df["success"].mean()),
            float(analysis_df.loc[analysis_df["more_than_one_offer"], "success"].mean()) if analysis_df["more_than_one_offer"].any() else np.nan,
            float(analysis_df.loc[~analysis_df["more_than_one_offer"], "success"].mean()) if (~analysis_df["more_than_one_offer"]).any() else np.nan,
        ]
    }
)

api.save_dataframe(
    multi_offer_counts,
    description="Key metrics for prevalence of multi-offer cases and comparison of their success rate against the overall baseline."
)

# -----------------------------
# 4) Compare success rate to baseline
# -----------------------------
pivot = pd.crosstab(
    analysis_df["more_than_one_offer"],
    analysis_df["success"]
).reindex(index=[False, True], columns=[False, True], fill_value=0)

contingency = pivot.reset_index().rename(
    columns={
        "more_than_one_offer": "more_than_one_offer",
        False: "success_false",
        True: "success_true"
    }
)

api.save_dataframe(
    contingency,
    description="Contingency table for success versus whether a case has more than one offer."
)

# Chi-square statistic (without p-value, to avoid non-whitelisted imports)
observed = pivot.to_numpy(dtype=float)
row_totals = observed.sum(axis=1, keepdims=True)
col_totals = observed.sum(axis=0, keepdims=True)
grand_total = observed.sum()

if grand_total > 0:
    expected = (row_totals @ col_totals) / grand_total
    valid = expected > 0
    chi2_stat = float((((observed - expected) ** 2) / np.where(valid, expected, np.nan))[valid].sum())
else:
    chi2_stat = np.nan

# Additional practical significance metrics
success_rate_multi = (
    float(analysis_df.loc[analysis_df["more_than_one_offer"], "success"].mean())
    if analysis_df["more_than_one_offer"].any()
    else np.nan
)
success_rate_baseline = float(analysis_df["success"].mean())
success_rate_non_multi = (
    float(analysis_df.loc[~analysis_df["more_than_one_offer"], "success"].mean())
    if (~analysis_df["more_than_one_offer"]).any()
    else np.nan
)

# Relative risk and odds ratio
multi_success = float(pivot.loc[True, True])
multi_fail = float(pivot.loc[True, False])
non_multi_success = float(pivot.loc[False, True])
non_multi_fail = float(pivot.loc[False, False])

relative_risk = (
    (success_rate_multi / success_rate_non_multi)
    if pd.notna(success_rate_multi) and pd.notna(success_rate_non_multi) and success_rate_non_multi != 0
    else np.nan
)

odds_ratio = (
    ((multi_success / multi_fail) / (non_multi_success / non_multi_fail))
    if multi_fail != 0 and non_multi_fail != 0 and non_multi_success != 0
    else np.nan
)

significance_df = pd.DataFrame(
    {
        "metric": [
            "success_rate_all_cases",
            "success_rate_cases_with_more_than_one_offer",
            "success_rate_cases_with_zero_or_one_offer",
            "difference_multi_offer_vs_all",
            "difference_multi_offer_vs_zero_or_one",
            "relative_risk_multi_vs_zero_or_one",
            "odds_ratio_multi_vs_zero_or_one",
            "chi_square_statistic_df_1"
        ],
        "value": [
            success_rate_baseline,
            success_rate_multi,
            success_rate_non_multi,
            success_rate_multi - success_rate_baseline if pd.notna(success_rate_multi) else np.nan,
            success_rate_multi - success_rate_non_multi if pd.notna(success_rate_multi) and pd.notna(success_rate_non_multi) else np.nan,
            relative_risk,
            odds_ratio,
            chi2_stat
        ]
    }
)

api.save_dataframe(
    significance_df,
    description="Comparison of success rates for cases with more than one offer against the baseline process, including effect-size metrics and chi-square statistic."
)

# -----------------------------
# 5) Breakdown by exact number of offers
# -----------------------------
by_exact_offer_count = (
    analysis_df.groupby("number_of_offers", as_index=False)
    .agg(
        cases=(case_col, "count"),
        successful_cases=("success", "sum")
    )
)
by_exact_offer_count["success_rate"] = by_exact_offer_count["successful_cases"] / by_exact_offer_count["cases"]

api.save_dataframe(
    by_exact_offer_count,
    description="Success rate by exact number of distinct offers observed within a case."
)

# -----------------------------
# 6) Visualizations
# -----------------------------
plot_counts = offer_count_summary.copy()
plot_counts["group"] = plot_counts["more_than_one_offer"].map({False: "0-1 offer", True: ">1 offer"})

fig1, ax1 = plt.subplots(figsize=(7, 5))
ax1.bar(plot_counts["group"], plot_counts["cases"])
ax1.set_title("Cases by Number of Offers")
ax1.set_xlabel("Offer group")
ax1.set_ylabel("Number of cases")

api.save_visualization(
    fig1,
    description="Bar chart comparing the number of cases with zero or one offer against cases with more than one offer.",
    data=plot_counts[["group", "cases", "successful_cases", "success_rate"]]
)

plot_rates = plot_counts.copy()
plot_rates["success_rate_pct"] = plot_rates["success_rate"] * 100.0

fig2, ax2 = plt.subplots(figsize=(7, 5))
ax2.bar(plot_rates["group"], plot_rates["success_rate_pct"])
ax2.set_title("Success Rate by Offer Group")
ax2.set_xlabel("Offer group")
ax2.set_ylabel("Success rate (%)")

api.save_visualization(
    fig2,
    description="Bar chart comparing success rates between cases with zero or one offer and cases with more than one offer.",
    data=plot_rates[["group", "cases", "success_rate", "success_rate_pct"]]
)

plot_exact = by_exact_offer_count.copy()
plot_exact["success_rate_pct"] = plot_exact["success_rate"] * 100.0

fig3, ax3 = plt.subplots(figsize=(10, 5))
ax3.bar(plot_exact["number_of_offers"].astype(str), plot_exact["success_rate_pct"])
ax3.set_title("Success Rate by Exact Number of Offers")
ax3.set_xlabel("Number of distinct offers in case")
ax3.set_ylabel("Success rate (%)")

api.save_visualization(
    fig3,
    description="Bar chart showing how success rate varies by the exact number of distinct offers associated with a case.",
    data=plot_exact
)

# Return the event log unchanged
final_event_log = api.event_log