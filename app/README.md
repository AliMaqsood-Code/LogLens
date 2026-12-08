# LogLens: Application Package

This folder contains the LogLens backend: log parsing, template mining, the anomaly-detection model, the database layer and the FastAPI routes.

**Status legend:** ✅ built · 🔄 built, being rewritten · 🔜 planned

---

## 1. Folder layout

```text
app/
├── main.py              ✅ FastAPI entry point
├── routes/
│   ├── analysis.py      🔄 upload and analyze
│   ├── models.py        🔜 train, list, delete models
│   └── history, auth, reports   🔜
├── services/
│   ├── prediction_service.py    🔄 parse, score and explain a file
│   ├── training_service.py      🔜 train and register a model
│   └── grouping / explain / report   🔜
├── models/              🔜 SQLAlchemy table definitions
├── schemas/             🔜 Pydantic request/response models
├── database/            🔜 engine, session, table creation
├── utils/               🔜 security, file validation
└── ml/
    ├── parsers/
    │   ├── base.py          ✅ parser contract
    │   ├── registry.py      ✅ format lookup and auto-detection
    │   ├── openstack.py     ✅ OpenStack parser
    │   └── generic.py       🔜 fallback parser for unknown formats
    ├── templates.py     🔜 Drain template mining
    ├── features.py      🔜 numeric features per entry
    ├── detector.py      🔜 Isolation Forest, thresholding, scoring
    ├── rules.py         🔄 explanation rules (renamed from labeling.py)
    ├── train.py         🔄 training entry point (command line)
    └── benchmark.py     🔜 offline evaluation on labeled data
```

---

## 2. Machine learning pipeline

LogLens is **unsupervised**: models learn from a baseline of normal logs and need no labels.

1. **Parse** (`parsers/`): raw lines become columns `line_no, logged_at, level, component, content, raw`. Multi-line entries such as stack traces are joined where the parser supports it.
2. **Mine templates** (`templates.py`): Drain converts each message to an event template. The template miner state is saved with the model.
3. **Build features** (`features.py`): for each entry
   - rarity of its template in the baseline (log-scaled frequency)
   - whether the template was never seen in training
   - severity level
   - rarity of its component
   - optional numeric fields from the parser (OpenStack: HTTP status, request time)
4. **Detect** (`detector.py`): an Isolation Forest scores each entry. The threshold is a percentile of the training scores (the contamination setting). The score distribution is stored so sensitivity can be changed at analysis time.
5. **Explain** (`rules.py` and the model): each flagged entry gets reasons.
   - Model reasons: unseen template, rare template (with count), rare component.
   - Rule reasons: `bad_level`, `http_error`, `slow_request`, `error_keyword`.

Rules are for explanation only and never used as training labels. Format-agnostic rules (level, keywords) apply to every format; format-specific rules live with the format's parser.

### Analysis modes

| Mode | How it works |
|---|---|
| `builtin` | Uses the shipped OpenStack model |
| `custom` | Uses a model the user trained (`model_id`) |
| `quickscan` | Fits a model on the uploaded file and scores that same file; results are marked lower reliability |

### Evaluation

- User-trained models: training statistics only (rows, templates, threshold, score distribution, % flagged). There are no accuracy metrics, because there are no labels.
- Built-in model: benchmarked with `ml/benchmark.py` on the labeled full OpenStack dataset (precision, recall, F1 on held-out data).

---

## 3. Handling different log formats

1. **Parser registry.** Each known format has a parser that outputs the same columns. Auto-detection tries each parser on the first ~50 lines and picks the best match; the user can override it.
2. **Generic parser 🔜.** If no parser fits, a loose parser (timestamp + level + message) is used so custom models and quick scan still work on unknown formats.
3. **Format and model must agree.** The built-in model is only used for OpenStack files. For other formats the user trains a custom model or runs a quick scan.
4. **Clear failure.** If nothing can parse the file, the user gets a "format not recognized" error instead of meaningless results.

**Supported formats:** OpenStack ✅. Generic fallback 🔜.

---

## 4. Model lifecycle and storage

```text
trained_models/
├── builtin/openstack/        # shipped model (committed)
└── users/<user_id>/<model>/  # user-trained models (git-ignored)
```

Each model artifact contains the Drain state, the feature statistics, the Isolation Forest and the threshold/score distribution.

- **Train:** the user uploads a baseline, the server validates it (type, size, minimum number of entries), trains, saves the artifact and registers a `model_versions` row.
- **Analyze:** the chosen model is loaded (cached) and the file is scored.
- **Security:** models are only ever created by the server. Uploaded `.joblib` files are never loaded, because joblib files are pickles and can execute code. Training and upload sizes are limited.

---

## 5. Database design (SQLite via SQLAlchemy) 🔜

```text
users 1 ──< analyses >── 0..1 model_versions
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
| password_hash | text | Hashed |
| role | text | `user` or `admin` |
| is_active | boolean | |
| created_at | datetime | |

### `model_versions` (one row per trained model)
| Column | Type | Notes |
|---|---|---|
| id | integer, PK | |
| user_id | FK → users, nullable | Null for the built-in model |
| name | text | |
| kind | text | `builtin` or `custom` |
| log_format | text | Format it was trained on |
| algorithm | text | e.g. "Isolation Forest" |
| trained_at | datetime | |
| train_rows | integer | Entries in the baseline |
| n_templates | integer | Templates mined |
| contamination | float | Percentile used for the default threshold |
| threshold | float | Default anomaly threshold |
| score_stats | text (JSON) | Score distribution summary |
| precision, recall, f1 | float, nullable | Only for the built-in model (benchmark) |
| file_path | text | Location of the artifact |

### `analyses` (one row per uploaded file)
| Column | Type | Notes |
|---|---|---|
| id | integer, PK | |
| user_id | FK → users | |
| model_version_id | FK → model_versions, nullable | Null for quick scan |
| mode | text | `builtin`, `custom` or `quickscan` |
| sensitivity | float | Threshold setting used |
| filename | text | |
| file_size_bytes | integer | |
| log_format | text | Detected or chosen |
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
| line_no | integer | |
| logged_at | datetime, nullable | |
| level | text | |
| component | text | |
| content | text | |
| raw | text | Original line |
| label | integer (0/1) | 1 = flagged as anomalous |
| score | float | Anomaly score |
| reasons | text | Model and rule reasons, comma-separated |
| template | text | Mined event template, used to group repeated anomalies |

Index: `(analysis_id, label)`.

---

## 6. API endpoints

| Method | Path | Purpose | Status |
|---|---|---|---|
| GET | `/health` | Health check | ✅ |
| POST | `/api/analyze` | Upload and analyze (`mode`, `model_id`, `sensitivity`) | 🔄 |
| POST | `/api/models/train` | Train a custom model from a baseline upload | 🔜 |
| GET | `/api/models` | List built-in and the user's models | 🔜 |
| GET | `/api/models/{id}` | Model details and statistics | 🔜 |
| DELETE | `/api/models/{id}` | Delete a custom model | 🔜 |
| POST | `/api/auth/register` | Create an account | 🔜 |
| POST | `/api/auth/login` | Log in, receive a JWT | 🔜 |
| GET | `/api/auth/me` | Current user | 🔜 |
| GET | `/api/dashboard` | Totals and chart data | 🔜 |
| GET | `/api/history` | The user's past analyses | 🔜 |
| GET | `/api/history/{id}` | One analysis with summary | 🔜 |
| DELETE | `/api/history/{id}` | Delete an analysis | 🔜 |
| GET | `/api/analyses/{id}/entries` | Filter and search entries | 🔜 |
| GET | `/api/analyses/{id}/groups` | Anomalies grouped by template | 🔜 |
| GET | `/api/analyses/{id}/report.csv` | CSV report | 🔜 |

---

## 7. Authentication 🔜

- Registration and login with hashed passwords.
- JWT access tokens; analysis and model endpoints require a logged-in user.
- Each user sees only their own analyses and models. Admins can see all analyses and manage the built-in model.

---

## 8. Running the ML code

Train a model from the command line (once the refactor lands):

```bash
python -m app.ml.train --format openstack --input path/to/normal.log
python -m app.ml.benchmark        # evaluate the built-in model on labeled data
```

---

## 9. Roadmap

1. ✅ Parser contract, registry, OpenStack parser
2. 🔜 Unsupervised core: templates, features, detector, explanation rules
3. 🔜 Rewritten prediction and training services, updated upload endpoint
4. 🔜 Built-in OpenStack model trained on full normal data, plus benchmark
5. 🔜 Database models, saving analyses, model registry
6. 🔜 Authentication and per-user history
7. 🔜 Custom model training endpoint, generic parser, quick scan
8. 🔜 Dashboard, anomaly explorer, grouping, model details page
9. 🔜 Reports, tests, Docker