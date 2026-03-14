final_report = [
    {
        "type": "text",
        "content": "### Throughput time distribution\nThe throughput times are concentrated in the **2- to 6-week range**, with a clear right-skewed distribution. Across 31,509 cases, the **average throughput time is 21.9 days** and the **median is 19.1 days**, which shows that most cases complete in about three weeks, while a smaller set of slower cases pulls the mean upward."
    },
    {
        "type": "artifact",
        "content": "artifact_6"
    },
    {
        "type": "text",
        "content": "The histogram above shows that the bulk of cases cluster between roughly **7 and 60 days**, with especially strong concentration in the **7-14 day**, **14-30 day**, and **30-60 day** ranges. Very short cases exist, but they are rare, and extremely long cases form a long tail on the right side of the distribution."
    },
    {
        "type": "text",
        "content": "### Key summary statistics\nThe central spread confirms this pattern:\n- **10th percentile:** 7.9 days\n- **25th percentile:** 11.3 days\n- **Median:** 19.1 days\n- **75th percentile:** 31.5 days\n- **90th percentile:** 35.1 days\n- **95th percentile:** 42.5 days\n\nSo, about half of all cases finish between roughly **11 and 31 days**, and **90% of cases complete within about 35 days**. The maximum of **286 days** indicates a very small number of extreme outliers."
    },
    {
        "type": "text",
        "content": "### Distribution by throughput buckets\nLooking at the bucketed distribution:\n- **<= 1 day:** 0.8%\n- **1-7 days:** 6.3%\n- **7-14 days:** 28.9%\n- **14-30 days:** 29.0%\n- **30-60 days:** 34.1%\n- **60-90 days:** 0.7%\n- **90-180 days:** 0.2%\n- **>180 days:** almost none\n\nThis means the process is dominated by medium-duration cases, with the single largest group being **30-60 days**, closely followed by **14-30 days** and **7-14 days**. Together, these three buckets account for the overwhelming majority of cases."
    },
    {
        "type": "artifact",
        "content": "artifact_7"
    },
    {
        "type": "text",
        "content": "The boxplot above highlights the same structure: a fairly compact central range, a median below the mean, and a visible set of high-end outliers. This is typical of a **positively skewed** process-time distribution, where most cases are resolved in a moderate time window, but a limited number remain open much longer."
    },
    {
        "type": "text",
        "content": "### Interpretation\nIn practical terms, throughput times throughout the process are **not evenly distributed**. They are concentrated around a typical operating window of about **1 to 5 weeks**, with relatively few cases resolved very quickly and a very small number stretching into several months. The process therefore appears operationally stable for most cases, but with a distinct long tail of exceptions or difficult cases."
    }
]