# 12.02 — AI/BI dashboards

**Free Edition**

## What should the sales manager see each morning?

Start with the total. Then show when sales changed and which categories contributed most. An **AI/BI dashboard** turns these three questions into one page.

![November preview from the EcomSphere CSVs. Revenue is 6,109,390 across 902 lines. Electronics leads the five categories.](assets/november-sales.svg)

*Preview from the project files. The line counts explain the revenue calculation. You’ll build the revenue counter, daily line and category bars below.*

## Build all three visuals from one dataset

The **SQL warehouse** runs the dataset query. It keeps 902 of the 1,000 Gold lines by excluding cancelled orders. Each visualization uses the same `sold_lines` dataset.

| Question | Visual | What to compare |
|---|---|---|
| How much did we sell? | Counter | Sum of `revenue` |
| When did sales change? | Line | Daily sums across 30 days |
| Which category leads? | Bar | Five totals, with Electronics highest |

A **filter** narrows all three results together. Publishing makes a version for viewers. The dashboard shows the last query results, so refresh it or set a schedule.

## What you need

- A Databricks Free Edition workspace.
- The Gold table `workspace.ecomsphere_gold.sales`, 1,000 rows, from [06.03](../../06_medallion_architecture/03_gold_and_data_modeling/lesson.md). Run Chapter 06 first.

## Exercise

### Step 1 — Create the dataset

**Work in** · Dashboard **Data** tab · **Cell 01**

One detail dataset feeds all three visuals, so one filter applies to all of them.

1. In the left sidebar, click **New**, then **Dashboard**.
2. Change the dashboard name to `EcomSphere sales`.
3. Open the **Data** tab and click **Add SQL dataset**.
4. Paste **Cell 01** and click **Run**.

**Cell 01 · Sales dataset**

```sql
SELECT order_date, category, city, status, order_id, quantity, revenue
FROM workspace.ecomsphere_gold.sales
WHERE status <> 'cancelled';
```

**Expected:** 902 rows.

5. Double-click the dataset title and rename it to `sold_lines`.

### Step 2 — Add three visuals

**Work in** · Dashboard page canvas

1. Open the page tab, **Untitled page**.
2. Click **Add a visualization** and place it on the canvas.
3. Set it up:

   | Field | Value |
   |---|---|
   | **Dataset** | `sold_lines` |
   | **Visualization** | **Counter** |
   | **Value** | Sum of `revenue` |

**Expected:** 6,109,390, possibly shown in short form such as 6.11M.

4. Add another visualization:

   | Field | Value |
   |---|---|
   | **Dataset** | `sold_lines` |
   | **Visualization** | **Line** |
   | **X axis** | `order_date`, daily |
   | **Y axis** | Sum of `revenue` |

**Expected:** 30 points, one for each day of November.

5. Add a third:

   | Field | Value |
   |---|---|
   | **Dataset** | `sold_lines` |
   | **Visualization** | **Bar** |
   | **X axis** | `category` |
   | **Y axis** | Sum of `revenue` |

**Expected:** 5 bars, with Electronics highest at about 1.44M.

### Step 3 — Add a filter

**Work in** · Dashboard page canvas

1. Click **Add a filter (field/parameter)** and place it on the canvas.
2. Set it up:

   | Field | Value |
   |---|---|
   | **Filter** | **Multiple values** |
   | **Fields** | `sold_lines.category` |
   | **Title** | `Category` |

3. Select `Books` in the filter.

**Expected:** the counter shows **1,294,280** (about 1.29M). Only the Books bar remains, and the line shows daily Books sales.

4. Clear the filter.

### Step 4 — Publish

**Work in** · Dashboard top bar

Viewers see the published version, so later edits to the draft don't surprise them.

> [!IMPORTANT]
> The publish dialog controls whose data permissions apply. Check the audience and the access setting before publishing this practice dashboard.

1. Click **Publish**.
2. Keep **Share with data permissions (default)**.
3. Click **Publish** in the dialog.
4. Click **Copy link**.

**Expected:** a link that opens the published dashboard.

<details>
<summary><b>Restart the lab</b></summary>

Delete the dashboard `EcomSphere sales` from your workspace folder, then start again at Step 1.

</details>

## Go deeper

<details>
<summary><b>Schedules and questions in plain language</b></summary>

A published dashboard can be refreshed on a schedule and sent to subscribers. **Genie** lets people ask questions about approved tables in plain language. Check its answers against the underlying query.

</details>

## Check your understanding

1. Why do the three visuals share one dataset?
2. What does publishing add to a draft?
3. Where is the rule that excludes cancelled orders?

## FAQ

<details>
<summary><b>Does the dashboard store a copy of the data?</b></summary>

No. It runs its datasets on a SQL warehouse, and may show cached results for a while.

</details>

## References

- [Dashboards](https://docs.databricks.com/aws/en/dashboards/)
- [Create a dashboard](https://docs.databricks.com/aws/en/dashboards/tutorials/create-dashboard)

---

**Next** · [12.03 — Enterprise deployment overview](../03_enterprise_deployment/lesson.md)
