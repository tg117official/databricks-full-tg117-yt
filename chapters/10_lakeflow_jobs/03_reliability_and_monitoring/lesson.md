# 10.03 — Reliability and operational monitoring

**Free Edition**

## Should you rerun the whole job for one failed check?

Silver has **1,000** order lines. A one-time parameter asks for **2,000**. The tables were built correctly. Which work needs to run again?

![Bronze, Silver, Gold and the revenue check pass. The quality check fails twice with a 2,000 limit. Repair succeeds at 1,000.](assets/repair-run.svg)

| Action in Lakeflow Jobs | What happens |
|---|---|
| **Retry** | Automatically try the task again. This can help with a temporary connection problem. |
| **Repair run** | Fix the cause and rerun the failed task and affected dependents in the same run. |
| **New run** | Start again at Bronze. Use this when the source data itself needs to change. |

If you kept the 10.02 branch, `has_quarantine` waits for a successful quality check. The repair can then run `report_quarantine` when the count is above zero.

## Limit the impact of a failure

A **timeout** stops a task that runs too long. Setting **maximum concurrent runs** to one prevents overlapping runs. A **notification** can alert the team when a run fails.

## What you need

- A Databricks Free Edition workspace.
- The job `ecomsphere_daily` from [10.01](../01_jobs_and_task_dependencies/lesson.md), with its EcomSphere tables. Complete 10.01 first.
- The job parameter `min_order_lines`. **Step 1** adds it if you don't have it.

## Exercise

### Step 1 — Set the safety settings

**Work in** · Job page

1. Open `ecomsphere_daily`.
2. In **Job parameters**, set `min_order_lines` to `1000`, and add it if it is missing.
3. Open the `check_quality` task, find **Retries**, and set 1 retry.
4. In the same task, set a **Timeout** of 10 minutes.
5. Save the task.
6. In the job details panel, set **Maximum concurrent runs** to `1`.
7. Optionally, under job **Notifications**, add your email address for **Failure**.

**Expected:** the settings show on the task and the job.

### Step 2 — Make the job fail

**Work in** · Job page

Silver has 1,000 lines. You ask for 2,000, as if a source file arrived half empty. Predict which tasks will succeed, and how many times `check_quality` runs.

1. Click the menu next to **Run now** and choose **Run now with different settings**.
2. Set `min_order_lines` to `2000` and run.
3. Open the run.

**Expected:** `bronze`, `silver`, `gold`, and `check_revenue` succeed. `check_quality` fails twice: the first attempt and one retry. The run is marked failed.

4. Click the failed attempt and read the error.

**Expected:** `Silver has 1000 order lines; at least 2000 expected`. The same error twice shows that a retry can't fix a wrong expectation.

### Step 3 — Fix and repair

**Work in** · Run page

The error names the incorrect limit. Correct it in the repair dialog.

If the data itself were wrong, you would fix it and rerun from `bronze`, because a repair keeps the earlier tasks' results.

1. On the failed run, click **Repair run**.
2. Set `min_order_lines` to `1000` in the repair dialog.
3. Start the repair.

**Expected:** only `check_quality`, and any task that was skipped because of it, run again. The run then succeeds. The successful tasks keep their earlier results.

4. Open the job's **Runs** tab.

**Expected:** one run, shown as repaired, with its duration and status. This page is the run history.

> [!NOTE]
> Repair is safe when tasks are safe to run again. These tasks overwrite their tables or use `COPY INTO`, so repeating them does not duplicate data.

**Check your result.**

| | New run | Repair |
|---|---|---|
| `bronze`, `silver`, `gold` | Run again | Not run |
| `check_quality` | Run | Run |

<details>
<summary><b>Restart the lab</b></summary>

Remove the retry, timeout, and notification, and set `min_order_lines` to `1000`.

</details>

## Go deeper

<details>
<summary><b>Monitoring many jobs</b></summary>

The **Jobs & Pipelines** page lists recent runs across jobs. System tables such as `system.lakeflow.job_run_timeline` hold run history for queries and alerts, where system schemas are enabled.

</details>

<details>
<summary><b>Queueing</b></summary>

With queueing on, a run that can't start because of the concurrency limit waits instead of being skipped.

</details>

## Check your understanding

1. Why did the retry not help?
2. What does a repair skip?
3. Why limit a job to one concurrent run?

## FAQ

<details>
<summary><b>Should every task have many retries?</b></summary>

No. Retries delay the alert and cost compute. Use them for problems that pass by themselves.

</details>

## References

- [Repair job runs](https://docs.databricks.com/aws/en/jobs/repair-job-failures)
- [Job notifications](https://docs.databricks.com/aws/en/jobs/notifications)
- [Monitor jobs](https://docs.databricks.com/aws/en/jobs/monitor)

---

**Next** · [11.01 — File management](../../11_performance_optimization/01_file_management/lesson.md)
