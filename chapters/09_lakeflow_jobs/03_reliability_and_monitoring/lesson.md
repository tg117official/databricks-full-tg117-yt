# 09.03 — Reliability and operational monitoring

**Free Edition**

## What should run again after a failure?

One task counts three items. The next task requires at least four. A **retry** repeats the failed task automatically. If its input is wrong, the same task can fail again.

A **repair run** lets you correct the input and repeat the failed part of a multi-task job, including affected dependents.

![Count succeeds once. Validate fails twice with a minimum of four. A repair uses three and passes.](assets/repair-run.svg)

## What you need

A Free Edition workspace. Use two new Python notebooks and a new Lakeflow job. This example deliberately fails one run.

### Step 1 — Save the task code

**Work in** · Workspace → your folder → Create → Notebook

Save each cell in a separate notebook. The job passes the count from the first to the second.

**Cell 01 · Save as `count_items`**

```python
items = ["A", "B", "C"]
dbutils.jobs.taskValues.set(key="size", value=len(items))
print("items", len(items))
```

**Cell 02 · Save as `validate_size`**

```python
dbutils.widgets.text("size", "0")
dbutils.widgets.text("minimum", "3")
size = int(dbutils.widgets.get("size"))
minimum = int(dbutils.widgets.get("minimum"))
if size < minimum:
    raise ValueError(f"Found {size}, expected at least {minimum}")
print("accepted", size)
```

### Step 2 — Set up one retry

**Work in** · Jobs & Pipelines → Create → Job

1. Name the job `repair_sample`. Use **Notebook** tasks, **Workspace** source and **Serverless** compute. Save `count` pointing to `count_items`.
2. Add `validate` pointing to `validate_size`. Set **Depends on** to `count`. Add the task parameter `size` with value `{{tasks.count.values.size}}`.
3. Set **Retries** on `validate` to one retry and its **Timeout** to ten minutes. Save the task.
4. Under **Job parameters**, set `minimum` to `3`. Set **Maximum concurrent runs** to `1` so two runs of this job cannot overlap.

A timeout limits a long attempt. Retries can help when a temporary connection fails. **Notifications** can alert you on failure. No notification destination is needed here.

### Step 3 — Inspect a failed run

**Work in** · Job → **Run now** menu → **Run now with different settings**

Override `minimum` with `4`. Start the run. In **Runs**, open the failed run and select `validate`. Compare its two attempts.

**Expected** · `count` prints `items 3` once. Both attempts of `validate` fail with `Found 3, expected at least 4`. The data did not change between attempts.

### Step 4 — Repair the failed task

**Work in** · Failed run → **Repair run**

Confirm that three is the correct minimum for this sample. Change `minimum` to `3` in the repair dialog, leave the successful count task out of the repair and start it.

**Expected** · `validate` prints `accepted 3`. Inspect the repair history. The first task’s original result is reused. The job now has a successful repair alongside the earlier failed attempts.

If the original count was wrong, fix the source and start a new run so the job counts the items again.

<details>
<summary><b>Restart the lab</b></summary>

Keep the job default at 3. Select a new run with the override 4 to repeat the failure and repair.

</details>

## References

- [Run a job with different settings](https://docs.databricks.com/aws/en/jobs/run-now)
- [Repair job runs](https://docs.databricks.com/aws/en/jobs/repair-job-failures)
- [Job notifications](https://docs.databricks.com/aws/en/jobs/notifications)
- [Monitor jobs](https://docs.databricks.com/aws/en/jobs/monitor)
- [Job parameters](https://docs.databricks.com/aws/en/jobs/parameters)

---

[Course map](../../../README.md) · **Next** · [10.01 — File management](../../10_performance_optimization/01_file_management/lesson.md)
