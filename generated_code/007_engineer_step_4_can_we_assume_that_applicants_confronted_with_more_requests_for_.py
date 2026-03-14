import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Work on the current event log
log_df = api.event_log.copy()

# Sort log for stable case-level analysis
log_df = log_df.sort_values(["case:concept:name", "time:timestamp"]).copy()

# Define the activity representing requests for completion
completion_request_activity = "W_Complete application"

# Count how many completion requests each applicant/case received
completion_counts = (
    log_df.assign(is_completion_request=(log_df["concept:name"] == completion_request_activity).astype(int))
    .groupby("case:concept:name", as_index=False)
    .agg(
        completion_requests=("is_completion_request", "sum")
    )
)

# Determine whether a final offer was accepted at case level.
# We treat a case as accepted if it contains the activity O_Accepted.
case_outcome = (
    log_df.groupby("case:concept:name")
    .agg(
        final_offer_accepted=("concept:name", lambda x: bool((x == "O_Accepted").any())),
        offer_refused=("concept:name", lambda x: bool((x == "O_Refused").any())),
        offer_cancelled=("concept:name", lambda x: bool((x == "O_Cancelled").any())),
        application_denied=("concept:name", lambda x: bool((x == "A_Denied").any())),
        application_cancelled=("concept:name", lambda x: bool((x == "A_Cancelled").any())),
    )
    .reset_index()
)

# Build analysis table
analysis_df = completion_counts.merge(case_outcome, on="case:concept:name", how="left")

# Create grouped completion-request buckets
analysis_df["completion_request_bucket"] = pd.cut(
    analysis_df["completion_requests"],
    bins=[-1, 0, 1, 2, 3, np.inf],
    labels=["0", "1", "2", "3", "4+"]
)

# Acceptance rates by exact number of completion requests
acceptance_by_count = (
    analysis_df.groupby("completion_requests", as_index=False)
    .agg(
        cases=("case:concept:name", "count"),
        accepted_cases=("final_offer_accepted", "sum")
    )
)
acceptance_by_count["acceptance_rate"] = (
    acceptance_by_count["accepted_cases"] / acceptance_by_count["cases"]
)

api.save_dataframe(
    acceptance_by_count,
    description="Acceptance rate by exact number of completion-request activities (W_Complete application) observed in a case."
)

# Acceptance rates by grouped buckets
acceptance_by_bucket = (
    analysis_df.groupby("completion_request_bucket", observed=False, as_index=False)
    .agg(
        cases=("case:concept:name", "count"),
        accepted_cases=("final_offer_accepted", "sum"),
        refused_cases=("offer_refused", "sum"),
        cancelled_offers=("offer_cancelled", "sum"),
        denied_applications=("application_denied", "sum"),
        cancelled_applications=("application_cancelled", "sum"),
    )
)
acceptance_by_bucket["acceptance_rate"] = acceptance_by_bucket["accepted_cases"] / acceptance_by_bucket["cases"]
acceptance_by_bucket["non_acceptance_rate"] = 1.0 - acceptance_by_bucket["acceptance_rate"]

api.save_dataframe(
    acceptance_by_bucket,
    description="Case outcomes and acceptance rates grouped by number of completion requests."
)

# Compare cases with no completion requests vs one or more
analysis_df["has_completion_request"] = analysis_df["completion_requests"] > 0

comparison_df = (
    analysis_df.groupby("has_completion_request", as_index=False)
    .agg(
        cases=("case:concept:name", "count"),
        avg_completion_requests=("completion_requests", "mean"),
        accepted_cases=("final_offer_accepted", "sum"),
    )
)
comparison_df["acceptance_rate"] = comparison_df["accepted_cases"] / comparison_df["cases"]
comparison_df["non_acceptance_rate"] = 1.0 - comparison_df["acceptance_rate"]

api.save_dataframe(
    comparison_df,
    description="Comparison of acceptance rates between cases with no completion requests and cases with at least one completion request."
)

# Correlation-style numeric check
analysis_df["accepted_int"] = analysis_df["final_offer_accepted"].astype(int)
correlation_df = pd.DataFrame(
    {
        "metric": ["pearson_correlation_completion_requests_vs_acceptance"],
        "value": [analysis_df["completion_requests"].corr(analysis_df["accepted_int"])]
    }
)

api.save_dataframe(
    correlation_df,
    description="Pearson correlation between number of completion requests and final offer acceptance indicator. Negative values suggest more completion requests are associated with lower acceptance."
)

# Visualization 1: Acceptance rate by completion-request bucket
plot_bucket = acceptance_by_bucket.copy()
plot_bucket["acceptance_rate_pct"] = plot_bucket["acceptance_rate"] * 100.0

fig1, ax1 = plt.subplots(figsize=(8, 5))
ax1.bar(plot_bucket["completion_request_bucket"].astype(str), plot_bucket["acceptance_rate_pct"])
ax1.set_title("Acceptance Rate by Number of Completion Requests")
ax1.set_xlabel("Number of completion requests")
ax1.set_ylabel("Acceptance rate (%)")

api.save_visualization(
    fig1,
    description="Bar chart showing how final offer acceptance rates vary with the number of completion requests in a case.",
    data=plot_bucket[["completion_request_bucket", "cases", "accepted_cases", "acceptance_rate", "non_acceptance_rate"]]
)

# Visualization 2: Case volume by exact completion-request count
plot_count = acceptance_by_count.copy()
plot_count = plot_count.sort_values("completion_requests")

fig2, ax2 = plt.subplots(figsize=(10, 5))
ax2.bar(plot_count["completion_requests"].astype(str), plot_count["cases"])
ax2.set_title("Case Volume by Exact Number of Completion Requests")
ax2.set_xlabel("Completion requests per case")
ax2.set_ylabel("Number of cases")

api.save_visualization(
    fig2,
    description="Bar chart showing how many cases experienced each exact number of completion requests.",
    data=plot_count
)

# Optional summary table for downstream interpretation
summary_table = pd.DataFrame(
    {
        "interpretation_note": [
            "Use the grouped acceptance rates and the correlation metric to assess whether more completion requests are associated with lower acceptance.",
            "This is observational evidence only and does not by itself prove causality.",
            "Final offer acceptance is operationalized as presence of activity O_Accepted in the case."
        ]
    }
)

api.save_dataframe(
    summary_table,
    description="Interpretation notes for assessing whether more completion requests are associated with lower final offer acceptance."
)

# Return the event log unchanged
final_event_log = api.event_log