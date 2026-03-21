# Golden datasets

Structured query–answer pairs for evaluation and RAG / retrieval experiments.

| File | Source | Description |
|------|--------|-------------|
| `devops_incidents_golden_dataset.csv` | `tests/data/devops_incident_response_train_rows.json` (Hugging Face `Snaseem2026/devops-incident-response`) | DevOps incident Q&A: root cause, resolution, diagnosis, prevention, impact, summary |

**Regenerate devops incidents CSV** (after updating the JSON export):

```bash
python tests/scripts/devops_golden_dataset_gen.py
```

Columns: `incident_id`, `category`, `query_type`, `query`, `answer`.

See also: `tests/data/courses_golden_dataset.csv` for the courses catalog format: `query`, optional `persona` (`alice` / `bob` for persona-specific expected answers; leave empty for generic rows), and `answer`. The same `query` may appear on multiple rows with different `persona` values when Alice vs Bob should have different relevant courses.
