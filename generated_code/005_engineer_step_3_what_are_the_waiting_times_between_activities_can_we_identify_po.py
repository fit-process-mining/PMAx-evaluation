import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# Work on the current event log
log_df = api.event_log.copy()

# Sort to ensure correct within-case ordering
log_df = log_df.sort_values(["case:concept:name", "time:timestamp"]).copy()

# Compute next event information within each case
log_df["next_activity"] = log_df.groupby("case:concept:name")["concept:name"].shift(-1)
log_df["next_timestamp"] = log_df.groupby("case:concept:name")["time:timestamp"].shift(-1)

# Waiting time between consecutive events in hours
log_df["waiting_time_hours"] = (
    (log_df["next_timestamp"] - log_df["time:timestamp"]).dt.total_seconds() / 3600.0
)

# Keep only valid consecutive pairs
transitions_df = log_df[
    log_df["next_activity"].notna() & log_df["waiting_time_hours"].notna()
].copy()

transitions_df["transition"] = (
    transitions_df["concept:name"] + " -> " + transitions_df["next_activity"]
)

# Aggregate waiting times by transition
transition_wait_summary = (
    transitions_df.groupby(["concept:name", "next_activity", "transition"])
    .agg(
        occurrences=("waiting_time_hours", "size"),
        mean_wait_hours=("waiting_time_hours", "mean"),
        median_wait_hours=("waiting_time_hours", "median"),
        p90_wait_hours=("waiting_time_hours", lambda x: x.quantile(0.90)),
        p95_wait_hours=("waiting_time_hours", lambda x: x.quantile(0.95)),
        max_wait_hours=("waiting_time_hours", "max"),
    )
    .reset_index()
    .sort_values(["median_wait_hours", "mean_wait_hours", "occurrences"], ascending=[False, False, False])
)

api.save_dataframe(
    transition_wait_summary,
    description="Waiting time statistics in hours between consecutive activities, aggregated by transition."
)

# Focus on frequent transitions as likely operational chokeholds
frequent_transition_waits = transition_wait_summary[
    transition_wait_summary["occurrences"] >= 100
].copy()

potential_chokeholds = frequent_transition_waits.sort_values(
    ["median_wait_hours", "p90_wait_hours", "occurrences"],
    ascending=[False, False, False]
).head(20)

api.save_dataframe(
    potential_chokeholds,
    description="Potential chokeholds: frequent transitions with the highest waiting times between consecutive activities."
)

# Case-level total idle time approximation
case_idle_time = (
    transitions_df.groupby("case:concept:name")
    .agg(
        total_wait_hours=("waiting_time_hours", "sum"),
        mean_wait_hours=("waiting_time_hours", "mean"),
        median_wait_hours=("waiting_time_hours", "median"),
        transitions=("waiting_time_hours", "size"),
    )
    .reset_index()
    .sort_values("total_wait_hours", ascending=False)
)

api.save_dataframe(
    case_idle_time.head(1000),
    description="Top cases by total accumulated waiting time across consecutive activity transitions."
)

# Histogram of all waiting times
fig_hist, ax_hist = plt.subplots(figsize=(10, 6))
ax_hist.hist(transitions_df["waiting_time_hours"].replace([np.inf, -np.inf], np.nan).dropna(), bins=50)
ax_hist.set_title("Distribution of Waiting Times Between Consecutive Activities")
ax_hist.set_xlabel("Waiting time (hours)")
ax_hist.set_ylabel("Number of transitions")

api.save_visualization(
    fig_hist,
    description="Histogram of waiting times in hours between consecutive activities across all cases.",
    data=transitions_df[["case:concept:name", "concept:name", "next_activity", "waiting_time_hours"]]
)

# Bar chart for top chokeholds by median waiting time
top_chokeholds_plot = potential_chokeholds.head(15).copy()
top_chokeholds_plot = top_chokeholds_plot.sort_values("median_wait_hours", ascending=True)

fig_bar, ax_bar = plt.subplots(figsize=(12, 8))
ax_bar.barh(top_chokeholds_plot["transition"], top_chokeholds_plot["median_wait_hours"])
ax_bar.set_title("Potential Chokeholds by Median Waiting Time")
ax_bar.set_xlabel("Median waiting time (hours)")
ax_bar.set_ylabel("Transition")

api.save_visualization(
    fig_bar,
    description="Horizontal bar chart of the most likely chokeholds, defined as frequent transitions with the highest median waiting times.",
    data=top_chokeholds_plot[["transition", "occurrences", "mean_wait_hours", "median_wait_hours", "p90_wait_hours", "p95_wait_hours", "max_wait_hours"]]
)

# Additional activity-pair level summary for easier interpretation
activity_wait_summary = (
    transitions_df.groupby(["concept:name", "next_activity"])
    .agg(
        occurrences=("waiting_time_hours", "size"),
        avg_wait_hours=("waiting_time_hours", "mean"),
        median_wait_hours=("waiting_time_hours", "median"),
    )
    .reset_index()
    .sort_values(["avg_wait_hours", "occurrences"], ascending=[False, False])
)

api.save_dataframe(
    activity_wait_summary,
    description="Simplified waiting time summary by source and target activity pair."
)

# Return the event log unchanged
final_event_log = api.event_log