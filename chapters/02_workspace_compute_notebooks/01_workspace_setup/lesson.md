# 02.01 — Workspace setup

**Free Edition**

## Files on a laptop that nobody else can run

A new EcomSphere engineer keeps scripts on a laptop, so a teammate can't run or review them. A shared workspace holds the code, the compute, and the data in one place. How do you set one up and prove that it runs?

| Where the work lives | Teammate can run it | Has compute |
|---|---|---|
| Scripts on one laptop | No | Only the laptop's |
| Notebook in a workspace | Yes | Yes |

## The big picture

A **workspace** is the web application where your team does Databricks work. **Free Edition** is a no-cost version with limited, fully managed compute.

```mermaid
flowchart LR
    S["Sign up"] --> W["Workspace"] --> F["Folder"] --> N["Notebook"] --> R["Run a cell"]
```

| Where you work | What you do there |
|---|---|
| **Workspace** browser | Keep folders, notebooks, and Git folders |
| **Notebook** | Write and run code |
| **Catalog** | Find tables and files |
| **Compute** | See what runs your code |
| **Jobs & Pipelines** | Schedule work |
| **SQL Editor** | Run SQL queries |

| Level | What it is |
|---|---|
| **Account** | Your organization's top level: users, billing, and workspaces |
| **Workspace** | Where a team organizes its work |
| **Metastore** | Unity Catalog's record of catalogs and tables, shared by workspaces in a region |
| **Compute** and **storage** | The machines that run work and the place data is kept. Neither is inside your notebook |

## What you need

- An email address, or a Google or Microsoft account, to sign up.
- A web browser.
- Optional, for Step 4: a public or private Git repository that you can read.

Free Edition is for learning, not for commercial work. It has a daily usage quota; if compute stops, continue after the quota resets.

---

## Exercise

### Step 1 — Sign up for Free Edition

**Work in** · Web browser

You create your own account and workspace. There is no credit card step.

1. Open [signup.databricks.com](https://signup.databricks.com).
2. Sign up with your email, Google, or Microsoft account.
3. Follow the screens until the workspace home page opens.

**Expected:** a page with a sidebar on the left that includes **Workspace**, **Catalog**, and **Compute**.

> [!NOTE]
> Screen wording during sign-up changes from time to time. Choose the free option for learning if you are asked.

### Step 2 — Create a folder and a notebook

**Work in** · Workspace browser

A folder keeps one project's files together. You create one for the course.

1. In the left sidebar, click **Workspace**.
2. Open your user folder, the one named with your email address.
3. Click **Create**, then **Folder**.
4. Type `tg117` and create the folder.
5. Open the `tg117` folder.
6. Click **Create**, then **Notebook**.
7. Click the notebook name at the top and type `01_first_notebook`.

**Expected:** an empty notebook with one cell, in the `tg117` folder.

### Step 3 — Run your first code

**Work in** · Notebook · **Cells 01–02**

A **cell** is one block of code that you run on its own. **Compute** is the machine that runs it. In Free Edition it is **serverless**: Databricks starts and manages it, and you only choose to connect.

1. In the compute selector at the top right of the notebook, choose **Serverless**.
2. Paste **Cell 01** into the first cell and click the run button at the left of the cell.

**Cell 01 · Show who and where you are**

```python
display(spark.sql("SELECT current_user() AS user_name, current_catalog() AS catalog, current_schema() AS schema"))
```

**Expected:** one row with your email address. The first run can take a little longer while compute starts.

3. Add a new cell, paste **Cell 02**, and run it.

**Cell 02 · Compute the value of three orders**

```python
orders = [("O1", 1500), ("O2", 500), ("O3", 9000)]
df = spark.createDataFrame(orders, "order_id STRING, amount INT")
print(df.agg({"amount": "sum"}).first()[0])
```

**Expected:** 11000.

### Step 4 — Connect a Git repository

**Work in** · Workspace browser

A **Git folder** is a workspace folder linked to a Git repository, so that code is versioned and reviewed. You clone a repository to see how it looks. A public repository needs no credentials to read.

1. In the left sidebar, click **Workspace**, and open your user folder.
2. Click **Create**, then **Git folder**.
3. Fill in the dialog:

   | Field | Value |
   |---|---|
   | **Git repository URL** | The HTTPS address of your repository |
   | **Git provider** | The provider of that address, such as GitHub |
   | **Git folder name** | Leave as it is |
   | **Sparse checkout mode** | Leave it off |

4. Click **Create Git folder**.

**Expected:** a folder with the repository's files and a branch name next to it.

> [!NOTE]
> To push changes, or to read a private repository, you first add a Git credential under your user **Settings**, in **Linked accounts**. Never paste a token into a notebook.

**Check your result.** You have a folder, a notebook that printed 11000, and, if you did Step 4, a Git folder. Keep the `tg117` folder; later lessons use notebooks in it.

<details>
<summary><b>Restart the lab</b></summary>

Delete the `tg117` folder and the Git folder from the Workspace browser, then start at Step 2. Deleted objects go to the trash.

</details>

## Go deeper

<details>
<summary><b>Workspace, account, and metastore</b></summary>

An **account** is the top level of a Databricks customer. It can hold many workspaces, for example one for development and one for production. A **metastore** holds the catalog of data that workspaces in a region share. Free Edition gives you one workspace and one metastore, and no account console.

</details>

## Check your understanding

1. What runs the code in your notebook?
2. Why put code in a Git folder?
3. Name one thing you do in **Catalog**.

## FAQ

<details>
<summary><b>Is Free Edition the same as a paid trial?</b></summary>

No. A trial gives paid features for a limited time. Free Edition has no time limit but has smaller limits and only serverless compute.

</details>

## References

- [Free Edition limitations](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)
- [Git folders](https://docs.databricks.com/aws/en/repos/git-operations-with-repos)
- [Notebooks](https://docs.databricks.com/aws/en/notebooks/)
