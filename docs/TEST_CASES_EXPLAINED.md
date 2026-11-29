# Test Cases Explained

This document describes every automated test of this project: **what** it checks, **how** it works,
and **why** it matters.

**In numbers:** Postman 20 requests / 79 assertions + data-driven 3 iterations / 21 assertions,
pytest 22 tests, k6 6 checks and 7 thresholds under a load of up to 30 virtual users.

---

## 1. Postman collection (Newman)

**Structure.** The collection has six folders. Collection-level test scripts apply to every request:
response time under 2 seconds, and a JSON content type whenever there is a body. Pre-request scripts generate
unique ids and names, stored in collection variables and reused by the following requests (request chaining).

### Folder "Pets"
| Request | What is checked |
|---|---|
| Create a pet | 200, response valid against the Pet JSON schema, same id, name and status as sent |
| Get the pet by id | 200, it is the pet created by the previous request (chaining through `{{petId}}`) |
| Update the pet (sold) | 200, status changed to "sold" |
| Find pets by status (sold) | 200, every returned pet is "sold", and our pet is in the results |

### Folder "Store"
| Request | What is checked |
|---|---|
| Place an order for the pet | 200, Order JSON schema, the order references our pet with quantity 2 |
| Get the order by id | 200, same order id |
| Get the inventory | 200, an object mapping each status to a non-negative quantity |
| Delete the order | 200 |

### Folder "Cleanup and deletion checks"
| Request | What is checked |
|---|---|
| Delete the pet | 200, the deleted id is confirmed in the message |
| The deleted pet is gone | 404 with "Pet not found": deletion really happened |

### Folder "Users"
| Request | What is checked |
|---|---|
| Create a user | 200 |
| Get the user | 200, User JSON schema, email stored as sent |
| Log in | 200, a session message, and the `X-Rate-Limit` / `X-Expires-After` headers |
| Update the user / The update is stored | 200, then the new phone number is returned |
| Delete the user / Log out | 200 |

### Folder "Negative cases"
| Request | What is checked |
|---|---|
| Unknown pet | 404 with the exact error body `{code: 1, type: "error", message: "Pet not found"}` |
| Non-numeric pet id | 404 with a "NumberFormatException" message |
| Unknown user | 404 with "User not found" |

### Folder "Data-driven"
Run with `newman ... --folder Data-driven -d postman/data/pets.csv`: the folder runs once per row of the CSV
file (available, pending, sold). Each iteration creates a pet with the name and status of the row, checks them,
then deletes the pet. *Why it matters:* new cases are added as data, without touching the collection.

---

## 2. pytest suite

**How it is built.** A `PetstoreClient` wraps `requests.Session`. Fixtures create test data (pets, users,
orders) and delete it after each test, even when the test fails. Responses are validated against JSON schemas
stored in `schemas/`. Tests are marked `smoke` or `regression`.

**Eventual consistency.** The public Petstore runs on several servers behind a load balancer: a pet created
on one server can be missing on another for a moment. The `eventually()` helper repeats a call until the
expected status is returned (a few attempts, one second apart). After the last attempt the real response is
asserted, so real errors are never hidden.

### Pets (`tests/test_pet.py`)
| ID | Test | What is checked |
|---|---|---|
| TC-P01 | Create a pet | 200, Pet schema, the response equals exactly the pet sent |
| TC-P02 | Get a pet by id | 200, Pet schema, same name |
| TC-P03 | Update with PUT | New name and status returned and stored |
| TC-P04 | Update with form data | 200, ApiResponse schema, message contains the pet id |
| TC-P05 | Delete a pet | 200 with the id, then 404 "Pet not found" |
| TC-P06 | Find by status (×3: available, pending, sold) | Every result has the requested status, our pet is in the list |
| TC-P07 | Unknown pet | 404 with the exact error body |
| TC-P08 | Non-numeric id | 404 with "NumberFormatException" |
| TC-P09 | Delete an unknown pet | 404 |

### Store (`tests/test_store.py`)
| ID | Test | What is checked |
|---|---|---|
| TC-S01 | Place an order | 200, Order schema, all fields as sent, ship date kept |
| TC-S02 | Get an order | 200, Order schema, same pet |
| TC-S03 | Delete an order | 200, then 404 "Order not found" |
| TC-S04 | Inventory | A map of status → non-negative integer; the test creates its own "available" pet so it never depends on existing data |
| TC-S05 | Inventory response time | Under 2 seconds |

### Users (`tests/test_user.py`)
| ID | Test | What is checked |
|---|---|---|
| TC-U01 | Create then read a user | User schema, all fields as sent |
| TC-U02 | Update a user | New email and phone stored |
| TC-U03 | Delete a user | 200 with the username, then 404 "User not found" |
| TC-U04 | Login | Session message, `X-Rate-Limit` and `X-Expires-After` headers |
| TC-U05 | Logout | 200 "ok" |
| TC-U06 | Unknown user | 404 "User not found" |

---

## 3. k6 load test

**Scenario.** Each virtual user repeats two groups: browse available pets, then a full pet lifecycle
(create, read, delete), with a random think time of 0.5 to 1.5 seconds like a real user.

**Profiles.** `smoke` (1 user), `load` (ramp to 10, hold 30 users, ramp down: 80 seconds), `stress` (up to 100).
Each profile ramps up quickly and then holds its load.

**Checks (6).** Status codes of the four requests, the search returns a list, the created pet has the same id.

**Thresholds (7): the pass/fail criteria of the load test.**
| Threshold | Meaning |
|---|---|
| `http_req_failed < 1 %` | Almost no failed request |
| `http_req_duration p(95) < 500 ms`, `p(99) < 1000 ms` | Response times for 95 % and 99 % of requests |
| `create pet p(95) < 800 ms` | Specific budget for the write operation |
| `checks > 99 %` | Functional correctness under load |
| `pet_lifecycle_duration p(95) < 2 s` | Custom business metric: a full create/read/delete |
| `pets_created count > 0` | Guard: the test really did something |

**Ethics.** The script refuses to run a load profile against the public Petstore: load tests only target the
private container.

---

## 4. Test reports

Every pipeline on `main` publishes four reports on GitHub Pages
([amineadmane.fr/postman-pytest-k6-petstore](http://amineadmane.fr/postman-pytest-k6-petstore/)),
even when some tests fail. Each tool has its own report format, made for a different reader.

| Report | Tool | Best for | What it shows |
|---|---|---|---|
| `newman-report.html` | Newman + **htmlextra** reporter | Testers and developers investigating an API problem | Every request with its URL, headers, body, response and the result of each assertion; summary per folder; failed assertions highlighted |
| `newman-data-driven.html` | Newman + htmlextra | Testers reviewing data coverage | The same requests repeated once per row of `pets.csv`, with the data used in each iteration |
| `pytest-report.html` | **pytest-html** (self-contained) | Developers and the QA team | A sortable table of all tests with status and duration; for a failure, the assertion, the expected and actual values and the traceback |
| `k6-report.html` | **k6 web dashboard** (exported) | Technical team and managers | Time-series charts: active virtual users, requests per second, response time percentiles (p90, p95, p99), errors, and the result of every threshold |

**Machine-readable reports.** Newman and pytest also write **JUnit XML** files (`reports/*.xml`), the standard
format read by CI tools (GitHub, GitLab, Jenkins, Azure DevOps) and test management tools to display results and
history. k6 writes a JSON summary (`k6-summary.json`) that can be compared from one run to the next.

**How to read the k6 dashboard.** The "virtual users" curve shows the ramp-up, the steady load and the ramp-down.
A healthy API keeps a flat response time curve while the number of users grows; a curve that rises with the load
means the system reaches its limits. The thresholds table at the end gives the pass/fail verdict.

**Why several report types?** A report is a communication tool: a developer needs the exact failing request, a
QA lead needs the coverage, a manager needs to know whether performance is acceptable. Choosing the right report
for the reader is part of the tester's job.

---

## 5. Problems met and how they were solved

**A load test that tested nothing, but was green.**
*Symptom:* the first smoke run finished with every threshold green, but sent zero requests.
*Analysis:* the smoke profile ramped from 0 to 1 user over its whole 20 seconds, so the only virtual user
started at the very end. And with no request, the error rate is 0 %, so every threshold passed.
*Solution:* every profile now ramps up quickly and then holds its load, and a guard threshold
(`pets_created: count>0`) fails any run that did not really create pets.
*Lesson:* a green test is only meaningful if you know it actually exercised the system.

**A test that depended on existing data.**
*Symptom:* during validation against an empty Petstore, the inventory test failed: the inventory was empty.
*Solution:* the test now creates its own "available" pet before reading the inventory, and checks that it is
counted. *Lesson:* a test must create the data it needs, never rely on what happens to be there.

**Eventual consistency of the public demo.**
*Context:* the public Petstore runs on several servers; reading a pet right after creating it can return 404.
*Solution:* in pytest, an `eventually()` polling helper; in CI, a private single-server Petstore in Docker.

**Validation before delivery.** The three suites were first run against a local imitation of the Petstore API
(same endpoints, same error messages), which caught the two problems above before the first CI run.
