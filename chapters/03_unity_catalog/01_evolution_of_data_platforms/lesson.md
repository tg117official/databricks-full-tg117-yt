# 03.01 — Evolution of data platforms

## Why do teams use both files and tables?

A device sends a JSON file every minute. You want to keep each original file. You also want to ask a simple SQL question such as “What was the highest temperature today?”

These two needs helped shape three ways of managing data.

```mermaid
flowchart TD
    D["Incoming data"] --> W["Warehouse · prepare tables for SQL"]
    D --> L["Lake · keep files in many formats"]
    L --> H["Lakehouse · manage tables on lake storage"]
    W -. "Table features" .-> H
```

| Approach | What it makes easy | What needs care |
|---|---|---|
| Traditional warehouse | Query well-defined tables with SQL | Decide how to fit new fields into those tables |
| Data lake | Store JSON, CSV, Parquet and images in cloud storage | A folder alone cannot tell readers which files belong to one completed update |
| Lakehouse | Keep files and use reliable tables on the same storage | Choose table definitions, access rules and how to handle bad input |

## What happens halfway through a write?

Suppose a table has two files. A writer needs to replace both. A reader starts after the first replacement file arrives.

```mermaid
flowchart LR
    A["Version 1<br/>Files A and B"] --> B["Write C and D<br/>Readers still see A and B"]
    B --> C["Commit version 2<br/>New reads see C and D"]
```

With **Delta Lake**, the writer records the new file list in a transaction log when the whole change is ready. Readers use a committed version. A reader who starts halfway through sees the old pair together.

## Which tool does what in Databricks?

- **Cloud storage** holds the original files and the files behind the table.
- **Delta Lake** tracks the table versions.
- **Spark** can process the JSON. **Databricks SQL** can query the resulting table.
- **Unity Catalog** controls who can read the table.

A lakehouse is an architecture. Databricks is a platform you can use to build one. You can still keep the original JSON for a future question.

## References

- [What is a data lakehouse?](https://docs.databricks.com/aws/en/lakehouse/)
- [Delta Lake on Databricks](https://docs.databricks.com/aws/en/delta/)

---

[Course map](../../../README.md) · **Next** · [03.02 — Unity Catalog architecture](../02_unity_catalog_architecture/lesson.md)
