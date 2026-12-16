# Python fundamentals: two small, finished, tested programs

| Program | What it shows |
|---|---|
| `src/students.py` | File-backed student-records manager: **add / print / search / remove / update GPA / sort**, with input validation, duplicate detection and a menu |
| `src/ml_prep.py` | NumPy z-score normalisation (fit on training data only) and a reproducible train / validation / test split |

The course versions of these programs were incomplete: the student menu offered *remove, update, sort* but implemented only 3 of 6 options,
and the list manager removed items while looping over the same list (which skips elements). These versions finish the features, validate input,
and have 7 unit tests (`python -m pytest -q tests`).

```bash
python src/students.py students.txt        # interactive menu
python -m pytest -q tests
```
