# 10.02 — Parameterization and scheduling

**Free Edition**

## Can you test a stricter limit without editing the notebook?

Silver has **1,000** order lines. The daily job should pass, but a test that asks for one more line should fail.

A **job parameter** supplies an input to the run. The `check_quality` notebook reads `min_order_lines` through a widget. A **task parameter** belongs to one task.

| Run | Minimum requested | Actual | Result |
|---|---:|---:|---|
| Saved default | 1,000 | 1,000 | Pass |
| One-time override | 1,001 | 1,000 | Expected failure |

## Pass the result to the next task

A **task value** is an output from a running task. After a successful check, `has_quarantine` reads `{{tasks.check_quality.values.quarantine_rows}}`. In this project the value is **20**.

```mermaid
flowchart TD
    Q["check_quality · success"] --> C{"has_quarantine · count > 0?"}
    C -->|True · 20| R["Run report_quarantine"]
    C -->|False · 0| S["Skip report_quarantine"]
```

A **trigger** starts the job. First test the values by hand. Then set a daily schedule and pause it after checking the next run time.

## What you need

- A Databricks Free Edition workspace.
- The job `ecomsphere_daily` from [10.01](../01_jobs_and_task_dependencies/lesson.md), with its five tasks and the EcomSphere tables. This is part of the EcomSphere project, so complete 10.01 first.
- A new notebook for the report task.

## Exercise

### Step 1 — Add a job parameter

**Work in** · Job page

The notebook `10_check_quality` already reads a widget named `min_order_lines`. A job parameter with the same name supplies its value. Silver holds 1,000 lines.

1. Open the job `ecomsphere_daily`.
2. In the job details panel, find **Job parameters** and click **Edit parameters**.
3. Add this parameter and save:

   | Key | Value |
   |---|---|
   | `min_order_lines` | `1000` |

4. Click **Run now**.

**Expected:** `check_quality` succeeds.

### Step 2 — Override the value for one run

**Work in** · Job page

This run deliberately fails. Check whether the override changes the saved default.

1. Open the menu next to **Run now** and choose **Run now with different settings**.
2. Set `min_order_lines` to `1001` and run.

**Expected:** `check_quality` fails with `Silver has 1000 order lines; at least 1001 expected`. The saved default stays 1,000.

### Step 3 — Run a task only when needed

**Work in** · Notebook for **Cell 01**, then job **Tasks** tab

`check_quality` publishes the number of quarantined rows as a **task value**, a small value another task can read. There are 20. You report them only when the number is above 0.

1. Create a notebook named `12_report_quarantine` in `ecomsphere_job`.
2. Paste **Cell 01** into it.

**Cell 01 · Report quarantined rows by reason**

```python
display(spark.sql("""
    SELECT dq_reason, COUNT(*) AS rows
    FROM workspace.ecomsphere_silver.orders_quarantine
    GROUP BY dq_reason ORDER BY dq_reason
"""))
```

3. On the job's **Tasks** tab, add a task and set:

   | Field | Value |
   |---|---|
   | **Task name** | `has_quarantine` |
   | **Type** | **If/else condition** |
   | **Depends on** | `check_quality` |
   | **Condition** | `{{tasks.check_quality.values.quarantine_rows}}` `>` `0` |

4. Add a task and set:

   | Field | Value |
   |---|---|
   | **Task name** | `report_quarantine` |
   | **Type** | **Notebook** |
   | **Path** | `ecomsphere_job/12_report_quarantine` |
   | **Depends on** | `has_quarantine` (**true**) |

5. Click **Run now**.

**Expected:** `has_quarantine` is true and `report_quarantine` shows 4 reasons with 5 rows each.

### Step 4 — Schedule the job

**Work in** · Job details panel

1. Under **Schedules & Triggers**, click **Add trigger**.
2. Set:

   | Field | Value |
   |---|---|
   | **Trigger type** | **Scheduled** |
   | **Schedule** | Every day at 06:00 |
   | **Time zone** | Your time zone |

3. Save the trigger.

**Expected:** the next run time appears on the job.

4. Pause the trigger.

> [!WARNING]
> A job left scheduled keeps using your daily quota. Pause it when you finish the lesson.

<details>
<summary><b>Restart the lab</b></summary>

Delete the tasks `report_quarantine` and `has_quarantine`, and remove the trigger.

</details>

## Go deeper

<details>
<summary><b>Other triggers and loops</b></summary>

| Trigger | Starts a run when |
|---|---|
| File arrival | New files land in a Unity Catalog location |
| Table update | Chosen tables change |
| Continuous | The previous run ends |

A **For each** task runs a nested task once for every item of a list, such as each region, with a limit on how many run at once.

</details>

<details>
<summary><b>Job parameters and task parameters</b></summary>

A job parameter is shared by the whole job. A task parameter is set on one task. When both have the same name, the job parameter wins.

</details>

## Check your understanding

1. Why did the override not change the saved job?
2. How did the condition task get the number 20?
3. Which trigger suits files that arrive at unknown times?

## FAQ

<details>
<summary><b>Are widget values numbers?</b></summary>

No, they are text. Convert them, as `int(...)` does in the check notebook.

</details>

## References

- [Job parameters](https://docs.databricks.com/aws/en/jobs/parameters)
- [Task values](https://docs.databricks.com/aws/en/jobs/task-values)
- [If/else condition task](https://docs.databricks.com/aws/en/jobs/tasks/if-else)
- [Triggers](https://docs.databricks.com/aws/en/jobs/triggers)

---

**Next** · [10.03 — Reliability and operational monitoring](../03_reliability_and_monitoring/lesson.md)
