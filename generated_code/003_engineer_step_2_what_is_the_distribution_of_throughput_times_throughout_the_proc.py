import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Work on the current event log
log_df = api.event_log.copy()

# Compute case-level throughput times
case_throughput = (
    log_df.groupby("case:concept:name")
    .agg(
        start_time=("time:timestamp", "min"),
        end_time=("time:timestamp", "max"),
        events=("concept:name", "size"),
    )
    .reset_index()
)

case_throughput["throughput_days"] = (
    case_throughput["end_time"] - case_throughput["start_time"]
).dt.total_seconds() / 86400.0

# Summary statistics
throughput_summary = pd.DataFrame(
    {
        "metric": [
            "cases",
            "mean_throughput_days",
            "median_throughput_days",
            "std_throughput_days",
            "min_throughput_days",
            "p10_throughput_days",
            "p25_throughput_days",
            "p75_throughput_days",
            "p90_throughput_days",
            "p95_throughput_days",
            "max_throughput_days",
        ],
        "value": [
            int(case_throughput["case:concept:name"].nunique()),
            float(case_throughput["throughput_days"].mean()),
            float(case_throughput["throughput_days"].median()),
            float(case_throughput["throughput_days"].std()),
            float(case_throughput["throughput_days"].min()),
            float(case_throughput["throughput_days"].quantile(0.10)),
            float(case_throughput["throughput_days"].quantile(0.25)),
            float(case_throughput["throughput_days"].quantile(0.75)),
            float(case_throughput["throughput_days"].quantile(0.90)),
            float(case_throughput["throughput_days"].quantile(0.95)),
            float(case_throughput["throughput_days"].max()),
        ],
    }
)

api.save_dataframe(
    throughput_summary,
    description="Summary statistics of case throughput times measured as the time between first and last event per case, in days."
)

# Histogram of throughput times
fig_hist, ax_hist = plt.subplots(figsize=(10, 6))
ax_hist.hist(case_throughput["throughput_days"].dropna(), bins=50)
ax_hist.set_title("Distribution of Case Throughput Times")
ax_hist.set_xlabel("Throughput time (days)")
ax_hist.set_ylabel("Number of cases")

api.save_visualization(
    fig_hist,
    description="Histogram showing the distribution of case throughput times in days across all cases.",
    data=case_throughput[["case:concept:name", "throughput_days"]]
)

# Boxplot of throughput times
fig_box, ax_box = plt.subplots(figsize=(10, 4))
ax_box.boxplot(case_throughput["throughput_days"].dropna(), vert=False)
ax_box.set_title("Boxplot of Case Throughput Times")
ax_box.set_xlabel("Throughput time (days)")

api.save_visualization(
    fig_box,
    description="Boxplot summarizing the spread and outliers of case throughput times in days.",
    data=case_throughput[["case:concept:name", "throughput_days"]]
)

# Throughput time distribution table by bins
bin_edges = [-0.001, 1, 7, 14, 30, 60, 90, 180, np.inf]
bin_labels = ["<=1 day", "1-7 days", "7-14 days", "14-30 days", "30-60 days", "60-90 days", "90-180 days", ">180 days"]

case_throughput["throughput_bin"] = pd.cut(
    case_throughput["throughput_days"],
    bins=bin_edges,
    labels=bin_labels
)

throughput_bins = (
    case_throughput["throughput_bin"]
    .value_counts(dropna=False)
    .reindex(bin_labels, fill_value=0)
    .reset_index()
)
throughput_bins.columns = ["throughput_bin", "case_count"]
throughput_bins["percentage"] = throughput_bins["case_count"] / throughput_bins["case_count"].sum() * 100.0

api.save_dataframe(
    throughput_bins,
    description="Distribution of cases across throughput time buckets."
)

# Return the event log unchanged
final_event_log = api.event_log