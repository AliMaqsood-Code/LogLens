# LogLens: Application Package

This folder contains the LogLens backend: log parsing, the anomaly-detection
model, the database layer and the FastAPI routes.

**Status legend:** ✅ built · 🔜 planned

---

## 1. Folder layout

```text
app/
├── main.py          ✅ FastAPI entry point (app creation, router registration)
├── routes/          ✅ HTTP endpoints (analysis ✅, history/auth/reports 🔜)
├── services/        ✅ Business logic (prediction ✅, grouping/explain/report 🔜)
├── models/          🔜 SQLAlchemy table definitions
├── schemas/         🔜 Pydantic request/response models
├── database/        🔜 Engine, session, table creation
├── utils/           🔜 Shared helpers (security, file validation)
└── ml/              ✅ Parsing, labeling, training
    ├── preprocess.py   ✅ OpenStack line parser + text normalization
    ├── labeling.py     ✅ Rule-based labels (proof of concept)
    ├── train.py        ✅ TF-IDF + Logistic Regression training script
    └── parsers/        🔜 Parser registry (one parser per log format)
```

---

## 2. Database design (SQLite via SQLAlchemy) 🔜

Four tables:

```text
users 1 ──< analyses >── 1 model_versions
               │
               1
               │
               ^
          log_entries
```

### `users`
| Column | Type | Notes |
|---|---|---|
| id | integer, PK | |
| username | text, unique | |
| email | text, unique | |
| password_hash | text | Hashed, never stored in plain text |
| role | text | `user` or `admin` |
| is_active | boolean | |
| created_at | datetime | |

### `analyses` (one row per uploaded file)
| Column | Type | Notes |
|---|---|---|
| id | integer, PK | |
| user_id | FK → users | Owner of the analysis |
| model_version_id | FK → model_versions | Model that produced the result |
| filename | text | |
| file_size_bytes | integer | |
| log_format | text | Detected or user-chosen format |
| total_lines | integer | |
| anomaly_count | integer | |
| normal_count | integer | |
| anomaly_percent | float | |
| created_at | datetime | |

### `log_entries` (one row per analyzed line)
| Column | Type | Notes |
|---|---|---|
| id | integer, PK | |
| analysis_id | FK → analyses | Deleting an analysis deletes its entries |
| line_no | integer | Position in the file |
| logged_at | datetime, nullable | For time-based charts |
| level | text | INFO, WARNING, ... |
| component | text | |
| content | text | Searchable message |
| raw | text | Original line |
| label | integer (0/1) | 0 = normal, 1 = anomalous |
| score | float | Anomaly probability |
| reasons | text | Why it was flagged, e.g. `http_error,slow_request` |
| event_pattern | text | Normalized message, used to group repeated anomalies |

Index: `(analysis_id, label)` for fast explorer filtering.

### `model_versions` (one row per trained model)
| Column | Type | Notes |
|---|---|---|
| id | integer, PK | |
| name, version | text | e.g. "TF-IDF + LogReg", "v1" |
| algorithm | text | Logistic Regression, Linear SVM, Random Forest, ... |
| log_format | text | Format this model was trained for |
| label_source | text | e.g. "rule-based, 2k sample" or "LogHub labels" |
| trained_at | datetime | |
| accuracy, precision, recall, f1 | float | Model Evaluation page |
| tn, fp, fn, tp | integer | Confusion matrix |
| file_path | text | Location of the `.joblib` file |

---

## 3. Handling different log formats 🔜

Log formats differ, and a model trained on one system's logs does not transfer
to another. LogLens handles this in layers:

1. **Parser registry.** Each supported format has its own parser that outputs
   the same columns (`logged_at`, `level`, `component`, `content`, `raw`).
2. **Auto-detection.** Each parser is tried on the first ~50 lines of an upload;
   the one with the best match rate wins. The user can override this in the UI.
3. **One model per format.** The analyzer picks the model whose `log_format`
   matches the detected format.
4. **Generic fallback.** If no parser fits, a loose parser
   (timestamp + level + message) runs in a clearly labeled *generic mode*,
   using rules plus an unsupervised rarity check. It is less accurate.
5. **Clear failure.** If nothing can read the file, the user gets a
   "format not recognized" error rather than meaningless results.

**Supported formats:** OpenStack ✅. A second format and the generic fallback 🔜.

---

## 4. Machine learning pipeline ✅

1. Parse raw lines into columns (`ml/preprocess.py`).
2. Normalize message text: mask IDs, IPs, paths and numbers; keep HTTP status
   codes and a coarse slow/ok request-latency token.
3. Label lines with rules (`ml/labeling.py`): WARNING-or-higher level, HTTP
   status ≥ 400, request time > 0.5 s, or an error keyword.
4. Train TF-IDF + Logistic Regression (`ml/train.py`) and save it to
   `trained_models/`.

> **Important:** the current labels come from rules, not ground truth, because
> the 2k OpenStack sample has no anomaly labels. The metrics therefore show
> how well the model reproduces those rules, not real-world accuracy.
> Retraining on the full LogHub dataset with its real labels, ideally at the
> session (instance) level, is planned.

Run training from the project root:

```bash
python -m app.ml.train
```

---

## 5. API endpoints

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `/health` | Health check | ✅ |
| POST | `/api/analyze` | Upload a log file and analyze it | ✅ (saving to DB 🔜) |
| POST | `/api/auth/register` | Create an account | 🔜 |
| POST | `/api/auth/login` | Log in, receive a JWT token | 🔜 |
| GET | `/api/auth/me` | Current user | 🔜 |
| GET | `/api/dashboard` | Totals and time-based chart data | 🔜 |
| GET | `/api/history` | The user's past analyses | 🔜 |
| GET | `/api/history/{id}` | One analysis with summary | 🔜 |
| DELETE | `/api/history/{id}` | Delete an analysis | 🔜 |
| GET | `/api/analyses/{id}/entries` | Filter and search log entries | 🔜 |
| GET | `/api/analyses/{id}/groups` | Anomalies grouped by pattern | 🔜 |
| GET | `/api/analyses/{id}/entries/{entry_id}/explain` | Top terms behind a score | 🔜 |
| GET | `/api/models` | Available models and metrics | 🔜 |
| GET | `/api/analyses/{id}/report.csv` / `.pdf` | Downloadable reports | 🔜 |

---

## 6. Authentication 🔜

- Registration and login with hashed passwords.
- JWT access tokens; every analysis endpoint requires a logged-in user.
- Each user sees only their own analyses. Admins can see all analyses and
  manage models.

---

## 7. Roadmap

1. ✅ Model: parsing, labeling, training
2. ✅ Backend skeleton, prediction service, upload endpoint
3. 🔜 Database models and saving analyses
4. 🔜 Authentication and per-user history
5. 🔜 Dashboard, anomaly explorer, grouping and explanations
6. 🔜 Model comparison and evaluation page
7. 🔜 Second log format, generic fallback mode
8. 🔜 Reports (CSV, PDF), tests, Docker
9. 🔜 Retrain on the full LogHub dataset with real labels