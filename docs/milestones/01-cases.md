# Milestone 1: the database and the cases screen

The first working slice of CASEFILE 360. By the end you can create a case in a browser, see it in a list, and open it.

Seven gaps are marked `TODO` in the code. Twelve tests are already written, and each one turns green as you fill a gap.

## Before you start

From the repo root:

```
pip install -r requirements.txt
```

Then check the skeleton runs before you change anything:

```
python backend/app.py
```

Open `http://127.0.0.1:5000`. You should see an empty dashboard. Press Ctrl+C in the terminal to stop the server.

Now run the tests:

```
pytest -q
```

Expect **10 failed, 2 passed**. Failing tests are your to-do list, not a problem.

## How to work

Fill one TODO, run `pytest -q`, see one more test pass. In order:

| TODO | File | Function | Tests it fixes |
| --- | --- | --- | --- |
| 1 | `backend/models/case_model.py` | `get_case` | 2 |
| 2 | `backend/models/case_model.py` | `create_case` | 2 |
| 3 | `backend/models/case_model.py` | `count_cases_by_status` | 1 |
| 4 | `backend/services/case_service.py` | `create_case` | 4 |
| 5 | `backend/services/case_service.py` | `dashboard_counts` | 1 |
| 6 | `backend/routes/cases.py` | `new_case` POST | 1 |
| 7 | `backend/routes/cases.py` | `detail` | 1 |

Each TODO has instructions in its docstring, with the SQL or the shape of the answer. `get_all_cases()` directly above TODO 1 is a complete worked example of the same four steps.

Run one test at a time while you work:

```
pytest tests/test_cases.py::test_create_case_then_read_it_back -v
```

## What you are learning

**TODOs 1 to 3, the model layer.** Parameterised SQL: the `?` placeholder, and why string concatenation in SQL is the vulnerability called SQL injection. Also `commit()`, without which an insert silently does nothing.

**TODOs 4 and 5, the service layer.** Where validation belongs. Validate in the service and it holds however the data arrives; validate in the route and only that route is protected.

**TODOs 6 and 7, the route layer.** Reading a submitted form, redirecting after a successful POST so a refresh does not submit twice, and returning a real 404 for something that does not exist.

## When you are stuck

Three things to try, in order:

1. **Read the error message from the bottom up.** The last line names the problem; the lines above say where.
2. **Check `commit()`.** If an insert "does nothing", this is almost always why.
3. **Print it.** `print(case)` before the line that fails shows you what you actually have, which is often not what you assumed.

## Done when

```
pytest -q
```

reports **12 passed**, and in the browser you can create a case, see it listed, and open its page.

Then commit:

```
git add backend tests requirements.txt pytest.ini docs/milestones
git commit -m "Add case management: database, service and cases screen"
git push
```

## Questions to be ready for

- Why is the SQL in `models/` rather than in the route?
- What does the `?` in a SQL statement do, and what goes wrong without it?
- Why does a successful form submission redirect instead of rendering a page?
- Why are times stored in UTC and displayed in WAT?

---
All organizations, people, systems and data referenced here are fictional and exist only for the CASEFILE 360 portfolio project.
