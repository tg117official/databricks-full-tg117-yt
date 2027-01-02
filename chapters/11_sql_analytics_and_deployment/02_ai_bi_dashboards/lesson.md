# 11.02 — AI/BI dashboards

**Free Edition**

## From a SQL result to an interactive dashboard

A query can return one row for each service and day. To see a trend, you would have to compare the rows yourself. An **AI/BI dashboard** puts the total, the trend and a comparison on one page. You can explore them by changing a filter.

![The dashboard shows 150 requests, daily totals of 30, 50 and 70, and a comparison of Search and Files.](assets/november-requests.svg)

| Part | What it means here |
|---|---|
| Dataset | The six rows returned by a SQL query |
| Visualization | One way to show the rows, such as a line chart |
| Dashboard | The page that holds the charts and controls |
| Filter | A control that lets you choose which rows to include |

## One choice changes three results

```mermaid
flowchart TD
    D["Dataset · six rows"] --> F["Service filter · Files"]
    F --> A["Counter<br/>60 requests"]
    F --> B["Line<br/>10, 20, 30"]
    F --> C["Bar<br/>Files only"]
    style F fill:#e2edfa,stroke:#37648a,color:#12344b
```

A **field filter** selects values in a column, such as `service`. A **parameter** passes a value into a query, for example a minimum request count in `WHERE request_count >= :minimum`. Use a field filter here so all three charts follow the same choice.

## What you need

A Free Edition workspace with a SQL warehouse and permission to create dashboards. The dataset below supplies its own rows.

### Step 1 — Add the dataset

**Work in** · New → Dashboard → **Data**

Name the dashboard `Requests in November`. Choose the SQL warehouse and **Add SQL dataset**. Run the query below and rename the dataset `requests`.

**Cell 01 · Six daily counts**

```sql
SELECT * FROM VALUES
  (DATE '2026-11-01', 'Search', 20), (DATE '2026-11-01', 'Files', 10),
  (DATE '2026-11-02', 'Search', 30), (DATE '2026-11-02', 'Files', 20),
  (DATE '2026-11-03', 'Search', 40), (DATE '2026-11-03', 'Files', 30)
AS t(day_seen, service, request_count);
```

**Expected** · Six rows, one per day and service. Counting rows gives 6. **Summing** `request_count` gives 150.

### Step 2 — Build the three views

**Work in** · Dashboard page → **Add a visualization**

Place each chart on the canvas. Select `requests` every time. Use **Sum** for the measure in all three charts.

| Chart | Group or X axis | Value or Y axis | Expected |
|---|---|---|---|
| Counter | None | `request_count` | 150 |
| Line | `day_seen`, daily | `request_count` | 30, 50, 70 |
| Bar | `service` | `request_count` | Search 90, Files 60 |

On November 1, Search has 20 requests and Files has 10. The line chart should start at **30**. If it starts at 2, check that the chart sums requests instead of counting rows.

### Step 3 — Test the filter

**Work in** · Dashboard page → **Add a filter (field/parameter)**

Choose **Multiple values**, select `requests.service` as the field and use `Service` as the title. Select only **Files**.

**Expected** · The counter drops to **60**. The line shows **10, 20, 30**. Only the Files bar remains. If a chart stays at 150, check its dataset and the filter’s fields. Clear the filter to restore both services.

### Step 4 — Inspect the published version

**Work in** · Dashboard → **Publish**

Your **draft** is the version you can edit. **Publish** makes a snapshot of the layout available to the people you allow to see it.

| Data permissions | Whose access determines the results? |
|---|---|
| Individual | Each viewer uses their own permissions on the data |
| Shared | Viewers can see results using the publisher’s data access |

Check who can open the dashboard and which rows they should see before choosing permissions. Keep the practice dashboard private. Publish within your own workspace if permitted, then open the published version.

**Expected** · The published version shows the saved charts. Change a title in the draft. Viewers see that layout change only after you publish again. Refreshing data updates query results and serves a different purpose.

### How do new numbers reach the dashboard?

```mermaid
flowchart TD
    A["Edit a title or chart"] --> B["Publish again"] --> C["Viewers see the new layout"]
    D["Source rows change"] --> E["Refresh the data"] --> F["Charts show updated numbers"]
```

A **schedule** can refresh a published dashboard at regular intervals. The sample uses six fixed rows, so refreshing it gives the same 150 requests. Leave scheduling off for this exercise.

<details>
<summary><b>Try a chart with Genie Code</b></summary>

If Genie Code is enabled in your dashboard, open its panel in the draft. Try this request.

> Use the requests dataset. Draw a line chart with one point per day. Sum request_count across services.

Clear the filter. Check the three points against **30, 50 and 70**. If the numbers differ, inspect the date grouping and the calculation.

</details>

<details>
<summary><b>Restart the lab</b></summary>

Open the draft, clear the service filter and run the dataset again. The six rows come from the query itself.

</details>

## References

- [Dashboard filters](https://docs.databricks.com/aws/en/dashboards/manage/filters)
- [Sharing and data permissions](https://docs.databricks.com/aws/en/dashboards/share/share)
- [Scheduled updates](https://docs.databricks.com/aws/en/dashboards/share/schedule-subscribe)
- [Genie Code for dashboards](https://docs.databricks.com/aws/en/dashboards/manage/dashboard-agent)
- [Dashboards](https://docs.databricks.com/aws/en/dashboards/)
- [Create a dashboard](https://docs.databricks.com/aws/en/dashboards/tutorials/create-dashboard)

---

[Course map](../../../README.md) · **Next** · [11.03 — Enterprise deployment overview](../03_enterprise_deployment/lesson.md)
