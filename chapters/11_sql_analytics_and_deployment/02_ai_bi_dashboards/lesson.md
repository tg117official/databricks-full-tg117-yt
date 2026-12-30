# 11.02 — AI/BI dashboards

**Free Edition**

## Can one filter update three charts?

You want to see the total number of requests, how it changes each day and how much each service contributes. An **AI/BI dashboard** can use one dataset for all three views. A filter lets you explore one service at a time.

```mermaid
flowchart TD
    D["6 rows · 2 services across 3 days"] --> F["Service filter"]
    F --> A["Counter · total requests"]
    F --> B["Line · daily requests"]
    F --> C["Bars · requests by service"]
```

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

![A total of 150, daily values 30, 50 and 70, and service totals of 90 and 60.](assets/november-requests.svg)

### Step 3 — Test the filter

**Work in** · Dashboard page → **Add a filter (field/parameter)**

Choose **Multiple values**, select `requests.service` as the field and use `Service` as the title. Select only **Files**.

**Expected** · The counter drops to **60**. The line shows **10, 20, 30**. Only the Files bar remains. If a chart stays at 150, check its dataset and the filter’s fields. Clear the filter to restore both services.

### Step 4 — Inspect the published version

**Work in** · Dashboard → **Publish**

Review the audience and data permissions first. Keep the practice dashboard private. Publish within your own workspace if permitted, then open the published version.

**Expected** · The published version shows the saved charts. Change a title in the draft. Viewers see that layout change only after you publish again. Refreshing data updates query results and serves a different purpose.

<details>
<summary><b>Restart the lab</b></summary>

Open the draft, clear the service filter and run the dataset again. The six rows come from the query itself.

</details>

## References

- [Dashboards](https://docs.databricks.com/aws/en/dashboards/)
- [Create a dashboard](https://docs.databricks.com/aws/en/dashboards/tutorials/create-dashboard)

---

[Course map](../../../README.md) · **Next** · [11.03 — Enterprise deployment overview](../03_enterprise_deployment/lesson.md)
