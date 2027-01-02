# 09.03 — Reliability and operational monitoring

**Free Edition**

## When a job fails

**Lakeflow Jobs** keeps a history of each run. Open a failed run to find the task that stopped, read its error and decide what to repeat.

If a connection drops for a few seconds, trying again may work. If the task needs four items and the input has only three, trying again with the same input gives the same error.

```mermaid
flowchart TD
    A["Open the failed task"] --> B["What went wrong?"]
    B --> C["Connection dropped"]
    B --> D["Wrong input or rule"]
    C --> E["Retry the task"]
    D -->|After the fix| G["Reuse earlier results?"]
    G -->|Yes| H["Repair the affected tasks"]
    G -->|No| I["Start a fresh run"]
    style E fill:#e2edfa,stroke:#37648a,color:#12344b
    style H fill:#ddf3ef,stroke:#19736a,color:#12344b
```

| Action | What happens |
|---|---|
| **Retry** | A policy can try the task again automatically after a failure |
| **Repair run** | You choose tasks to repeat in a multi-task run after fixing the problem |
| **New run** | You start a separate execution, for example to read corrected source data |

A repaired notebook starts from the beginning. If it already added some rows, check whether running it again could add the same rows twice.

## What can you control?

| Setting | What it controls | Where to look |
|---|---|---|
| Retries | How many more attempts to make | Task settings |
| Timeout | How long a task attempt can run | Task settings |
| Maximum concurrent runs | How many runs of this job may overlap | Job details |
| Notifications | Who hears about failures or long runs | Job or task settings |

A limit of one concurrent run still allows independent tasks **within** that run to work in parallel.

## A count of three and a minimum of four

The count is correct. The minimum for this sample should be three. The first run deliberately uses four so you can see what happens.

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
3. On `validate`, open **Retries**. For this exercise, clear **Enable serverless auto-optimization** if shown. It can add extra retries. Set **one retry** and a **Timeout** of ten minutes. Save the task.
4. Under **Job parameters**, set `minimum` to `3`. Set **Maximum concurrent runs** to `1` so two runs of this job cannot overlap.

Open **Notifications** and find the failure alert. Leave it unset for this lab. A task alert can tell you which step failed. A job alert tells you how the whole run ended.

### Step 3 — Inspect a failed run

**Work in** · Job → **Run now** menu → **Run now with different settings**

Override `minimum` with `4`. Start the run. In **Runs**, open the failed run and select `validate`. Open the task output. Compare the error, start time and duration for each attempt.

**Expected** · `count` prints `items 3` once. With one retry and no extra automatic retries, both attempts of `validate` fail with `Found 3, expected at least 4`. The data did not change between attempts.

### Step 4 — Repair the failed task

**Work in** · Failed run → **Repair run**

Keep the tasks and their dependencies unchanged. The intended minimum here is three. You can trust the count because the three items are correct. Change `minimum` to `3` in the repair dialog, leave the successful count task out of the repair and start it.

**Expected** · `validate` prints `accepted 3`. Inspect the repair history. The first task’s original result is reused. The job now has a successful repair alongside the earlier failed attempts.

If the original count was wrong, fix the source and start a new run so the job counts the items again.

<details>
<summary><b>Restart the lab</b></summary>

Keep the job default at 3. Select a new run with the override 4 to repeat the failure and repair.

</details>

## References

- [Serverless retries](https://docs.databricks.com/aws/en/jobs/run-serverless-jobs)
- [Run a job with different settings](https://docs.databricks.com/aws/en/jobs/run-now)
- [Repair job runs](https://docs.databricks.com/aws/en/jobs/repair-job-failures)
- [Job notifications](https://docs.databricks.com/aws/en/jobs/notifications)
- [Monitor jobs](https://docs.databricks.com/aws/en/jobs/monitor)
- [Job parameters](https://docs.databricks.com/aws/en/jobs/parameters)

---

[Course map](../../../README.md) · **Next** · [10.01 — File management](../../10_performance_optimization/01_file_management/lesson.md)
