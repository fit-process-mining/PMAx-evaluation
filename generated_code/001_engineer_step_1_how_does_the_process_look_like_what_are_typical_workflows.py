# Summarize the process structure and the most typical workflows
# Avoid api.get_case_summary() because it raises an AttributeError in this environment.

dfg_summary = api.get_dfg_summary()
variant_summary = api.get_variant_summary()

# Discover and summarize a process model for a higher-level view of the process
api.discover_process_model()
model_summary = api.get_model_summary()

# Save standard process mining visualizations
api.save_dfg()
api.save_pnet()

# Create a robust case-level summary manually with pandas
import pandas as pd

log_df = api.event_log.copy()

case_stats = (
    log_df.groupby("case:concept:name")
    .agg(
        events=("concept:name", "size"),
        unique_activities=("concept:name", "nunique"),
        start_time=("time:timestamp", "min"),
        end_time=("time:timestamp", "max"),
    )
    .reset_index()
)

case_stats["duration_days"] = (
    (case_stats["end_time"] - case_stats["start_time"]).dt.total_seconds() / 86400.0
)

case_summary_stats = pd.DataFrame(
    {
        "metric": [
            "total_cases",
            "avg_events_per_case",
            "median_events_per_case",
            "avg_unique_activities_per_case",
            "avg_duration_days",
            "median_duration_days",
            "max_duration_days",
        ],
        "value": [
            int(case_stats["case:concept:name"].nunique()),
            float(case_stats["events"].mean()),
            float(case_stats["events"].median()),
            float(case_stats["unique_activities"].mean()),
            float(case_stats["duration_days"].mean()),
            float(case_stats["duration_days"].median()),
            float(case_stats["duration_days"].max()),
        ],
    }
)

api.save_dataframe(
    case_stats.head(1000),
    description="Sample of case-level statistics including number of events, number of unique activities, and case duration in days."
)

api.save_dataframe(
    case_summary_stats,
    description="Aggregate case-level summary statistics to characterize common case behavior and duration."
)

# Save textual summaries as a dataframe for downstream analysis
summary_df = pd.DataFrame(
    {
        "summary_type": ["dfg", "variants", "model"],
        "summary_text": [dfg_summary, variant_summary, model_summary],
    }
)
api.save_dataframe(
    summary_df,
    description="Textual summaries of the process structure, common variants, and discovered process model."
)

# Return the event log unchanged
final_event_log = api.event_log