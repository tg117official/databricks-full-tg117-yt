# 09.01 — Jobs and task dependencies

**Free Edition**

## Why use Lakeflow Jobs?

Imagine you have three notebooks. One loads data. The next checks it. The last one creates a report. If the load fails and you still run the report, you might see yesterday’s numbers.

**Lakeflow Jobs** lets you tell Databricks what to run, when to start and which steps must succeed first. Managing those steps is called **orchestration**.

| Term | Meaning | Example |
|---|---|---|
| Job | The saved plan | Load, check and report |
| Task | One step in that plan | Run the check notebook |
| Run | One execution of the plan | Today’s run at 9 am |

A task can run a notebook, a SQL query, a Python script, a pipeline update or another job. An **If/else** task can choose a path based on a result.

## Read the arrows

An arrow shows a **dependency**. With the usual success rule, the task at the end of the arrow waits for the task at the start to succeed.

**In sequence** · The report needs the result of the check.

```mermaid
flowchart LR
    A["Load"] --> B["Check"] --> C["Report"]
    style B fill:#ddf3ef,stroke:#19736a,color:#12344b
```

**In parallel** · Both checks need the count. Neither needs the other check.

```mermaid
flowchart TD
    S["Count rows"] --> A["Is the count above zero?"]
    S --> B["Is the count even?"]
    A --> R["Report after both pass"]
    B --> R
    style S fill:#e2edfa,stroke:#37648a,color:#12344b
    style R fill:#ddf3ef,stroke:#19736a,color:#12344b
```

This map is a **directed acyclic graph (DAG)**. The arrows point forward. Following them can never bring you back to the same task.

## Jobs and declarative pipelines

| What you want to do | Databricks component |
|---|---|
| Run a notebook, update a pipeline, then run a SQL check | **Lakeflow Jobs** follows the task links you set |
| Keep several related tables up to date | **Lakeflow Spark Declarative Pipelines** finds the links in your table definitions |

A pipeline update can be one task in a larger job.

## Two notebooks, three tasks

In this job, `seed` counts four items and saves the number as a **task value**. Another task can read this value during the same run. Both checks use the same notebook with different rules.

```mermaid
flowchart TD
    S["seed · count_sample<br/>count = 4"] --> A["nonempty · check_count<br/>4 is above zero"]
    S --> B["even · check_count<br/>4 divides evenly by 2"]
```

The lab ends with these two checks. There is no report task to create.

## What you need

A Free Edition workspace and permission to create a job. The notebooks below supply the data. Save each cell in its own Python notebook so the job can run them separately.

Open **Jobs & Pipelines** to find your jobs. Inside a job, the task graph shows the steps. **Job details** holds settings for the whole job. **Runs** shows what happened each time. You can open a run to see each task’s output.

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

A **widget** is a named input in a notebook. The job supplies `n` and `rule` as text. The notebook turns `n` into a number. A manual run of the second notebook would use zero and fail the first check.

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

Read `{{tasks.seed.values.count}}` as “use the value called `count` from the task called `seed`.” The arrows control **when** each check starts. The parameter tells it **which number** to use.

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

- [Task dependencies](https://docs.databricks.com/aws/en/jobs/run-if)
- [Declarative pipelines](https://docs.databricks.com/aws/en/ldp/)
- [Lakeflow Jobs](https://docs.databricks.com/aws/en/jobs/)
- [Configure tasks](https://docs.databricks.com/aws/en/jobs/configure-task)
- [Task values](https://docs.databricks.com/aws/en/jobs/task-values)

---

[Course map](../../../README.md) · **Next** · [09.02 — Parameterization and scheduling](../02_parameterization_and_scheduling/lesson.md)
