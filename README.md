# Swagger Petstore – API & Load Testing (Postman · pytest · k6)

[![API and Load Tests](../../actions/workflows/api-tests.yml/badge.svg)](../../actions/workflows/api-tests.yml)

API test automation of the **Swagger Petstore** REST API with three complementary tools:
**Postman/Newman** (collection), **Python/pytest** (code) and **k6** (load testing).

> Portfolio project by **Amine Admane** – QA / Test Automation.
> Live reports: [amineadmane.fr/postman-pytest-k6-petstore](http://amineadmane.fr/postman-pytest-k6-petstore/)

---

## What this project demonstrates

| Skill | Where to look |
|---|---|
| **Postman collection** | [`postman/`](postman) – folders, collection-level tests, pre-request scripts, request chaining with variables |
| **JSON schema validation (Postman)** | `pm.response.to.have.jsonSchema()` on pets, orders and users |
| **Environments** | `local` (Docker) and `public` environments, same collection |
| **Data-driven testing (Postman)** | `Data-driven` folder run once per row of [`pets.csv`](postman/data/pets.csv) |
| **Newman in CI** | Command-line runs with HTML (htmlextra) and JUnit reports |
| **pytest** | [`tests/`](tests) – fixtures, markers, parametrize, self-cleaning test data |
| **API client in Python** | [`petstore_api/client.py`](petstore_api/client.py) on `requests.Session` |
| **JSON schema validation (Python)** | [`schemas/`](schemas) with `jsonschema` |
| **Eventual consistency** | `eventually()` polling helper for the multi-server public demo |
| **Load testing with k6** | [`k6/load-test.js`](k6/load-test.js) – ramping users, groups, checks, custom metrics, thresholds (SLOs) |
| **Docker** | Every CI job starts its own private Petstore container |
| **CI/CD** | [GitHub Actions](.github/workflows/api-tests.yml): Newman and pytest in parallel, then k6, then reports on GitHub Pages |
| **Documentation** | [`docs/TEST_CASES_EXPLAINED.md`](docs/TEST_CASES_EXPLAINED.md) – every test explained |

## Test coverage

| Tool | Content | Numbers |
|---|---|---|
| **Postman / Newman** | Pets, store, users, cleanup checks, negative cases | 20 requests, 79 assertions |
| **Postman data-driven** | Pet creation with 3 statuses from a CSV file | 3 iterations, 21 assertions |
| **pytest** | Same domains in Python, with JSON schemas and parametrized tests | 22 tests |
| **k6** | Browse + create/read/delete lifecycle under load, up to 30 virtual users | 6 checks, 7 thresholds |

## Why three tools?

- **Postman** is what most QA teams share with developers: readable, quick to explore an API, and runnable in CI with Newman.
- **pytest** gives the full power of code: reusable fixtures, parametrization, helpers, version control friendly.
- **k6** answers a different question: not "does it work?" but "does it still work, fast enough, with many users at the same time?".

## Project structure

```
postman/
├── petstore.postman_collection.json   # Collection (6 folders)
├── local.postman_environment.json     # http://localhost:8080/v2 (Docker)
├── public.postman_environment.json    # https://petstore.swagger.io/v2
└── data/pets.csv                      # Data for the data-driven folder
petstore_api/client.py                 # Python API client
schemas/                               # JSON schemas: pet, order, user, api_response
tests/                                 # pytest suite (conftest.py + 3 test modules)
k6/load-test.js                        # k6 load test (smoke / load / stress profiles)
docker-compose.yml                     # Private Petstore for local runs
```

## Run it locally

```bash
# 1. Start a private Petstore (recommended)
docker compose up -d

# 2. Postman collection with Newman (Node.js 20+)
npm ci
npm run newman          # functional collection + HTML report in reports/
npm run newman:data     # data-driven folder with the CSV file

# 3. pytest (Python 3.10+)
pip install -r requirements.txt
PETSTORE_BASE_URL=http://localhost:8080/v2 python -m pytest
python -m pytest -m smoke                      # smoke tests only

# 4. k6 load test (k6 installed: https://grafana.com/docs/k6/latest/set-up/install-k6/)
k6 run k6/load-test.js                         # load profile, 30 virtual users
k6 run -e PROFILE=smoke k6/load-test.js        # 1 user sanity check
```

The collection can also be imported in the Postman app with one of the two environments.

## CI pipeline

```
push / pull request / weekday schedule
        │
   ┌────┴─────┐
   ▼          ▼
 Newman     pytest        (each with its own Petstore in Docker)
   └────┬─────┘
        ▼
       k6                 (load test only if functional tests pass)
        ▼
 Reports on GitHub Pages: Newman, data-driven, pytest, k6 dashboard
```

## Design decisions

- **Load testing only against our own instance.** Putting load on a public service you do not own is not acceptable. The k6 script refuses to run a load profile against the public Petstore.
- **Thresholds as pass/fail criteria.** k6 thresholds (error rate < 1 %, p95 < 500 ms, ...) make the load test a real quality gate in CI, not just a graph.
- **A guard threshold.** A load test that sends no request has 0 % errors and passes every threshold. The `pets_created: count>0` threshold makes such a run fail.
- **Private Petstore in CI.** The public demo is shared, its data changes constantly and it runs on several servers. A container per job gives reproducible results.
