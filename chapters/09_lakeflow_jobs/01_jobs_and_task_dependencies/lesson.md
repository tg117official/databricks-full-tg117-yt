# 09.01 — Jobs and task dependencies

**Free Edition**

## Which tasks can run at the same time?

Two checks need the same row count. You could run one check after the other, but neither check needs the other’s result. Both can start as soon as the count is ready.

**Lakeflow Jobs** runs a set of steps called **tasks**. Each dependency says which task must finish first. The arrows form a directed acyclic graph (DAG). Follow the arrows and you never loop back to the start.

```mermaid
flowchart LR
    S["seed · count 4 rows"] --> A["nonempty · count above 0"]
    S --> B["even · count divisible by 2"]
```

A task can run a notebook, a SQL query or a pipeline. Here three notebook tasks share just one number. A **task value** carries that number between tasks in the same run.

## What you need

A Free Edition workspace and permission to create a job. The notebooks below supply the data. Save each cell in its own Python notebook so the job can run them separately.

### Step 1 — Save the two notebooks

**Work in** · Workspace → your folder → Create → Notebook

**Cell 01 · Save as `count_sample`**

```python
sample = [8, 12, 17, 21]
count = len(sample)
dbutils.jobs.taskValues.set(key="count", value=count)
print("rows", count)
```

**Cell 02 · Save as `check_count`**

```python
dbutils.widgets.text("n", "0")
dbutils.widgets.text("rule", "nonempty")
n = int(dbutils.widgets.get("n"))
rule = dbutils.widgets.get("rule")
passed = {"nonempty": n > 0, "even": n % 2 == 0}[rule]
print(rule, n, passed)
assert passed, rule
```

The job supplies the widget values. A manual run of the second notebook would use zero and fail the first check.

### Step 2 — Draw the dependencies

**Work in** · Jobs & Pipelines → Create → Job

1. Name the job `sample_checks`. Choose **Notebook**, **Workspace** as the source and **Serverless** compute. Browse to the saved notebook for each task.
2. Save `seed` first. Use **Add task** for each check. Enter each parameter as a separate key and value in the task’s **Parameters**.
3. Check **Depends on** for both checks. Remove any automatic dependency between them.

| Task name | Notebook | Depends on | Parameters |
|---|---|---|---|
| `seed` | `count_sample` | None | None |
| `nonempty` | `check_count` | `seed` | `rule` = `nonempty` and `n` = `{{tasks.seed.values.count}}` |
| `even` | `check_count` | `seed` | `rule` = `even` and `n` = `{{tasks.seed.values.count}}` |

**Expected** · The graph branches at `seed`. The tasks are eligible to run together even if their start times differ.

### Step 3 — Inspect each result

**Work in** · Job → **Run now** → **Runs** → latest run

Open each task and read its output.

| Task | Output |
|---|---|
| `seed` | `rows 4` |
| `nonempty` | `nonempty 4 True` |
| `even` | `even 4 True` |

**Try a change** · Remove 21 from the sample and start a new run. Both checks now receive 3. Only `even` fails. Put 21 back for a successful run.

<details>
<summary><b>Restart the lab</b></summary>

Restore all four numbers in `count_sample` and choose **Run now**. Each run gets a new count.

</details>

## References

- [Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/)
- [Configure tasks](https://docs.databricks.com/aws/en/jobs/configure-task)
- [Task values](https://docs.databricks.com/aws/en/jobs/task-values)

---

[Course map](../../../README.md) · **Next** · [09.02 — Parameterization and scheduling](../02_parameterization_and_scheduling/lesson.md)
