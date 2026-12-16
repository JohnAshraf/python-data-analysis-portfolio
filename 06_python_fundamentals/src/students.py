"""
Student records manager: file-backed CRUD with validation (completed version of the course mini-project).

Record format, one per line:  first last term gpa reg_no        e.g.  sherif said 5 3.4 1234
Run the menu:  python src/students.py [records.txt]
"""
import sys
from dataclasses import dataclass, asdict


@dataclass(frozen=True)
class Student:
    first: str
    last: str
    term: int
    gpa: float
    reg: str

    def line(self) -> str:
        return f"{self.first} {self.last} {self.term} {self.gpa:g} {self.reg}"


def parse(line: str) -> Student:
    """Validate and parse one record; raises ValueError with a readable reason."""
    parts = line.strip().lower().split()
    if len(parts) != 5:
        raise ValueError("expected 5 fields: first last term gpa reg_no")
    first, last, term, gpa, reg = parts
    if not (term.isdigit() and 1 <= int(term) <= 12):
        raise ValueError("term must be a whole number from 1 to 12")
    try:
        g = float(gpa)
    except ValueError:
        raise ValueError("gpa must be a number") from None
    if not 0 <= g <= 4:
        raise ValueError("gpa must be between 0 and 4")
    if not reg.isdigit():
        raise ValueError("reg_no must be digits only")
    return Student(first, last, int(term), g, reg)


def load(path) -> list[Student]:
    try:
        with open(path) as f:
            return [parse(l) for l in f if l.strip()]
    except FileNotFoundError:
        return []


def save(path, students) -> None:
    with open(path, "w") as f:
        f.writelines(s.line() + "\n" for s in students)


def add(students, new: Student):
    if any(s.reg == new.reg for s in students):
        raise ValueError(f"reg_no {new.reg} already exists")
    return students + [new]


def search(students, reg):
    return next((s for s in students if s.reg == reg), None)


def remove(students, reg):
    if search(students, reg) is None:
        raise KeyError(reg)
    return [s for s in students if s.reg != reg]            # builds a new list (the original removed items while iterating)


def update_gpa(students, reg, gpa):
    s = search(students, reg)
    if s is None:
        raise KeyError(reg)
    return [Student(**{**asdict(x), "gpa": parse(f"{x.first} {x.last} {x.term} {gpa} {x.reg}").gpa}) if x.reg == reg else x for x in students]


def sort_by(students, key="gpa", descending=True):
    if key not in {"first", "last", "term", "gpa", "reg"}:
        raise ValueError("unknown sort key")
    return sorted(students, key=lambda s: getattr(s, key), reverse=descending)


def menu(path="students.txt"):
    students = load(path)
    while True:
        opt = input("1-add 2-print all 3-search 4-remove 5-update gpa 6-sort or done: ").strip().lower()
        try:
            if opt == "done": break
            elif opt == "1": students = add(students, parse(input("first last term gpa reg_no: "))); save(path, students)
            elif opt == "2": [print(s.line()) for s in students]
            elif opt == "3": print(search(students, input("reg_no: ").strip()) or "not found")
            elif opt == "4": students = remove(students, input("reg_no: ").strip()); save(path, students)
            elif opt == "5": students = update_gpa(students, input("reg_no: ").strip(), input("new gpa: ")); save(path, students)
            elif opt == "6": [print(s.line()) for s in sort_by(students, input("key (first/last/term/gpa/reg): "), input("descending? y/n: ") == "y")]
            else: print("unknown option")
        except (ValueError, KeyError) as e:
            print("error:", e)


if __name__ == "__main__":
    menu(sys.argv[1] if len(sys.argv) > 1 else "students.txt")
