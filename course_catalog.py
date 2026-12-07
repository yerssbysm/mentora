"""Course catalog: 10 IT courses that universities usually teach.

Every lesson text and every quiz question below was written for this project (our own short lecture notes).
Each lesson also links to a FREE official course or book on the same subject (CS50 / Harvard OpenCourseWare,
MIT OpenCourseWare, MDN, Khan Academy, OSTEP, Pro Git, the Scrum Guide ...). We link to those platforms instead of
copying their content: their lessons belong to their authors.

Format of a lesson text: paragraphs, "## " headings, "- " bullets, ``` code blocks, `inline code`, **bold**.
Loaded into the database by seed_courses.py (safe to run many times).
"""

PY4E = ("Python for Everybody (py4e.com)", "https://www.py4e.com/lessons")
CS50P = ("CS50's Introduction to Programming with Python (Harvard)", "https://cs50.harvard.edu/python/")
CS50X = ("CS50x: Introduction to Computer Science (Harvard)", "https://cs50.harvard.edu/x/")
PYDOC = ("The Python Tutorial (python.org)", "https://docs.python.org/3/tutorial/")
ODS = ("Open Data Structures (free book, CC BY)", "https://opendatastructures.org/")
VISUALGO = ("VisuAlgo: animated data structures and algorithms", "https://visualgo.net/en")
CS50SQL = ("CS50's Introduction to Databases with SQL (Harvard)", "https://cs50.harvard.edu/sql/")
SQLBOLT = ("SQLBolt: interactive SQL lessons", "https://sqlbolt.com/")
CMU445 = ("CMU 15-445 Database Systems", "https://15445.courses.cs.cmu.edu/")
MIT6006 = ("MIT 6.006 Introduction to Algorithms (MIT OpenCourseWare)", "https://ocw.mit.edu/courses/6-006-introduction-to-algorithms-spring-2020/")
KHANALGO = ("Khan Academy: Algorithms", "https://www.khanacademy.org/computing/computer-science/algorithms")
CPALGO = ("Algorithms for Competitive Programming (cp-algorithms.com)", "https://cp-algorithms.com/")
PYCLASS = ("Python Tutorial: Classes (python.org)", "https://docs.python.org/3/tutorial/classes.html")
ORACLEOOP = ("Oracle Java Tutorials: OOP Concepts", "https://docs.oracle.com/javase/tutorial/java/concepts/")
MDNLEARN = ("MDN: Learn web development", "https://developer.mozilla.org/en-US/docs/Learn_web_development")
JSINFO = ("The Modern JavaScript Tutorial (javascript.info)", "https://javascript.info/")
MDNHTTP = ("MDN: Overview of HTTP", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/Overview")
OSTEP = ("Operating Systems: Three Easy Pieces (free book)", "https://pages.cs.wisc.edu/~remzi/OSTEP/")
NETBOOK = ("Computer Networks: A Systems Approach (online book)", "https://book.systemsapproach.org/")
SCRUM = ("The Scrum Guide", "https://scrumguides.org/scrum-guide.html")
PROGIT = ("Pro Git (free book, CC BY-NC-SA)", "https://git-scm.com/book/en/v2")
PYRAMID = ("The Practical Test Pyramid (martinfowler.com)", "https://martinfowler.com/articles/practical-test-pyramid.html")
MISSING = ("The Missing Semester of Your CS Education (MIT)", "https://missing.csail.mit.edu/")


def T(name, lesson, practice, link, quiz, lesson_level="Beginner", practice_level="Intermediate", minutes=(20, 30)):
    return {"name": name, "materials": [(lesson[0], lesson_level, lesson[1], link, minutes[0]),
                                        (practice[0], practice_level, practice[1], link, minutes[1])], "quiz": quiz}


COURSES = [
# ------------------------------------------------------------------ 1
{"code": "CSS 101", "title": "Introduction to Programming (Python)", "level": "Beginner", "provider": PY4E,
 "description": "First programming course: variables, decisions and collections in Python. After it you can write small programs that read data, make decisions and store results.",
 "topics": [
  T("Variables and Data Types",
    ("Variables, values and types", """A **variable** is a name that refers to a value stored in memory. In Python you create it with `=`; there is no separate declaration.

```
name = "Aruzhan"      # str
age = 19               # int
gpa = 3.67             # float
is_student = True      # bool
```

## The four basic types
- `int` — whole numbers, any size: `2026`, `-5`
- `float` — numbers with a fractional part: `3.14`
- `str` — text in quotes: `"SDU"`
- `bool` — `True` or `False`

Use `type(x)` to see the type of a value. Python is **dynamically typed**: the same name can later point to a value of another type.

## Converting types
`input()` always returns a string, so convert it before doing arithmetic: `age = int(input("Age: "))`. Other conversions: `float("2.5")`, `str(10)`.

## Operators
`+ - * /` work as expected; `//` is integer division (`7 // 2 == 3`), `%` is the remainder (`7 % 2 == 1`) and `**` is power. `+` on strings joins them: `"Hello, " + name`.

**Key idea:** a variable is a label, not a box — `b = a` makes both names refer to the same value."""),
    ("Practice: variables and input", """Solve these in a Python file or in the online interpreter.

1. Ask the user for two numbers and print their sum, difference and average.
2. Read a temperature in Celsius and print it in Fahrenheit (`F = C * 9 / 5 + 32`).
3. Read the number of minutes and print it as hours and minutes using `//` and `%` (e.g. 135 → `2 h 15 min`).
4. What does `print(type(7 / 2))` print? Why is it not `int`?

**Check yourself:** `"5" + "5"` gives `"55"`, while `int("5") + int("5")` gives `10`."""),
    PY4E,
    [("Which type does input() return?", "int", "str", "float", "It depends on what the user types", "B"),
     ("What is the value of 17 // 5?", "3.4", "2", "3", "4", "C"),
     ("What is the value of 17 % 5?", "2", "3", "0", "5", "A"),
     ("Which value has the type bool?", "\"True\"", "1", "True", "None", "C")]),
  T("Conditional Statements",
    ("if, elif and else", """Programs make decisions with **conditional statements**. A condition is an expression that is `True` or `False`.

```
score = int(input("Score: "))
if score >= 90:
    grade = "A"
elif score >= 75:
    grade = "B"
elif score >= 50:
    grade = "C"
else:
    grade = "F"
print(grade)
```

## Rules
- The block under `if` is defined by **indentation** (4 spaces), not by braces.
- Python checks branches **top to bottom** and runs only the **first** true one.
- `else` is optional and catches everything else.

## Comparison and logic
Comparison: `== != < <= > >=`. Logic: `and`, `or`, `not`. Example: `if 18 <= age < 65 and has_id:`.

## Common mistakes
- Using `=` (assignment) instead of `==` (comparison).
- Ordering branches badly: if `score >= 50` comes first, an A student also gets "C".

**Key idea:** put the most specific condition first."""),
    ("Practice: decisions", """1. Read a year and print whether it is a leap year (divisible by 4 and not by 100, or divisible by 400).
2. Read three numbers and print the largest without using `max()`.
3. Write a program that converts a percentage into the SDU letter scale you know.
4. Rewrite `if x > 0: print("pos")` / `if x < 0: print("neg")` / `if x == 0: print("zero")` with one `if/elif/else`. Why is it better?"""),
    PY4E,
    [("How many branches of an if/elif/else chain run at most?", "All true ones", "Exactly one", "Two", "None", "B"),
     ("What defines the body of an if statement in Python?", "Curly braces", "The word end", "Indentation", "Semicolons", "C"),
     ("Which operator compares two values for equality?", "=", "==", "===", "equals", "B"),
     ("x = 7. Which condition is True?", "x > 5 and x < 6", "not x > 5", "x < 5 or x > 6", "x == 5", "C")]),
  T("Python Lists and Dictionaries",
    ("Lists and dictionaries", """Collections store many values under one name.

## Lists — ordered, by position
```
grades = [90, 75, 88]
grades.append(95)        # add to the end
print(grades[0])         # 90 — indexes start at 0
print(grades[-1])        # 95 — last element
print(len(grades))       # 4
for g in grades:
    print(g)
```
Slices: `grades[1:3]` → elements 1 and 2. Lists are **mutable**: `grades[0] = 100`.

## Dictionaries — by key
```
student = {"name": "Dias", "year": 2}
student["gpa"] = 3.4           # add a key
print(student["name"])         # Dias
print(student.get("email", "-"))  # default if missing
for key, value in student.items():
    print(key, value)
```
Keys are unique; looking up a key is fast no matter how big the dictionary is.

## When to use which
Use a **list** when order matters or you have many similar items. Use a **dictionary** when you look things up by a name or id.

**Key idea:** `d[key]` raises `KeyError` if the key is missing — use `d.get(key)` when unsure."""),
    ("Practice: working with collections", """1. Read 5 grades into a list and print the average, the highest and the lowest.
2. Count how many times each word appears in a sentence using a dictionary (`counts[w] = counts.get(w, 0) + 1`).
3. Given `prices = {"apple": 300, "milk": 650}`, print every product that costs more than 500.
4. What is printed by `a = [1, 2]; b = a; b.append(3); print(a)`? Explain."""),
    CS50P,
    [("What is the index of the first element of a list?", "1", "0", "-1", "It depends", "B"),
     ("Which call adds an element to the end of a list?", "list.add(x)", "list.push(x)", "list.append(x)", "list.insert(x)", "C"),
     ("What does d.get('k', 0) return if 'k' is not in d?", "KeyError", "None", "0", "'k'", "C"),
     ("Which structure gives fast lookup by a name?", "list", "dictionary", "string", "tuple", "B")]),
 ]},
# ------------------------------------------------------------------ 2 (existing course, existing topics + one new)
{"code": "CSS 102", "title": "Programming Principles", "level": "Beginner", "provider": CS50X,
 "description": "How to structure programs: loops, functions and recursion. You learn to split a problem into smaller steps and to reason about how code runs.",
 "topics": [
  {"name": "Recursion", "existing": {
    "Recursion Basics": ("""A function is **recursive** when it calls itself to solve a smaller version of the same problem.

```
def factorial(n):
    if n == 0:            # base case: stops the recursion
        return 1
    return n * factorial(n - 1)   # recursive case
```

## Two parts every recursive function needs
- **Base case** — the smallest input, answered directly.
- **Recursive case** — reduces the problem and calls the function again, moving towards the base case.

## What happens in memory
Each call gets its own frame on the **call stack**. `factorial(3)` waits for `factorial(2)`, which waits for `factorial(1)` … When the base case returns, the frames are removed one by one and the results are multiplied on the way back.

Without a base case the calls never stop and Python raises `RecursionError` (stack overflow).

**Key idea:** trust that the recursive call works for the smaller input, and only write how to combine its result.""", CS50X, 25),
    "Recursion: Advanced Problems": ("""Recursion shines on problems that split into **several** smaller subproblems.

## Divide and conquer: sum of a list
```
def total(xs):
    if not xs:
        return 0
    return xs[0] + total(xs[1:])
```

## Tree recursion: Fibonacci
`fib(n) = fib(n-1) + fib(n-2)` makes two calls each time — the number of calls grows exponentially. Store already computed results (**memoization**) to make it fast:
```
from functools import lru_cache
@lru_cache
def fib(n):
    return n if n < 2 else fib(n - 1) + fib(n - 2)
```

## Practice
1. Reverse a string recursively.
2. Count the digits of a number recursively.
3. Solve Towers of Hanoi for 3 disks and count the moves (2^n − 1).
4. Write a recursive binary search on a sorted list.""", CS50X, 40)}, "quiz": None},
  {"name": "Loops", "existing": {
    "Loops Explained": ("""Loops repeat a block of code.

## for — repeat for each item
```
for i in range(5):        # 0, 1, 2, 3, 4
    print(i)
for ch in "SDU":
    print(ch)
```
`range(a, b, step)` produces numbers from `a` up to, but not including, `b`.

## while — repeat while a condition is true
```
n = 10
while n > 0:
    print(n)
    n -= 2
```
Always make sure something inside the loop changes the condition, otherwise the loop never ends.

## break and continue
`break` leaves the loop at once; `continue` skips to the next iteration.

## Accumulator pattern
```
total = 0
for x in [4, 8, 15]:
    total += x
```

**Key idea:** use `for` when you know what to go through, `while` when you repeat until something happens.

## Practice
1. Print the multiplication table from 1 to 10.
2. Sum all even numbers from 1 to 100.
3. Ask for passwords until the user types the right one (`while`).""", CS50X, 25)},
   "quiz": [("What numbers does range(2, 6) produce?", "2 3 4 5 6", "2 3 4 5", "3 4 5 6", "0 1 2 3 4 5", "B"),
            ("Which statement leaves a loop immediately?", "continue", "pass", "break", "return 0", "C"),
            ("What happens if a while condition never becomes False?", "Python stops it after 1000 steps", "Infinite loop", "SyntaxError", "It runs once", "B"),
            ("total = 0; for x in [1, 2, 3]: total += x. What is total?", "3", "6", "123", "0", "B")]},
  T("Functions and Scope",
    ("Defining and calling functions", """A **function** is a named block of code that does one job. It makes programs shorter, easier to test and easier to read.

```
def area(width, height=1):
    \"\"\"Return the area of a rectangle.\"\"\"
    return width * height

print(area(3, 4))      # 12
print(area(5))         # 5 — height uses its default
```

## Parameters and return values
- **Parameters** are the names in the definition; **arguments** are the values you pass.
- `return` sends a value back and ends the function. A function without `return` returns `None`.
- Keyword arguments make calls clearer: `area(height=2, width=3)`.

## Scope
Variables created inside a function are **local**: they exist only during the call. Code inside a function can read global variables, but assigning to a name makes it local unless you write `global` (avoid this — pass values as parameters instead).

```
x = 10
def f():
    x = 5      # a new local x
f(); print(x)  # 10
```

**Key idea:** a good function has a clear name, takes inputs as parameters and gives its result with `return` instead of printing it."""),
    ("Practice: write your own functions", """1. Write `is_even(n)` that returns `True` or `False`.
2. Write `max_of_three(a, b, c)` and test it with 5 different inputs.
3. Write `letter_grade(score)` and reuse it in a loop over a list of scores.
4. What does this print and why? `def f(): y = 1` then `f(); print(y)`"""),
    PYDOC,
    [("What does a function return if it has no return statement?", "0", "None", "An empty string", "An error", "B"),
     ("In def area(w, h=1), what is h=1?", "A global variable", "A default parameter value", "A return value", "A keyword", "B"),
     ("A variable created inside a function is…", "global", "local to that call", "shared by all functions", "constant", "B"),
     ("Why is return better than print inside a reusable function?", "It is faster", "The caller can use the result", "print does not work in functions", "There is no difference", "B")]),
 ]},
# ------------------------------------------------------------------ 3
{"code": "CSS 202", "title": "Data Structures", "level": "Intermediate", "provider": ODS,
 "description": "How data is organised in memory and why it matters: trees, sorting and hash tables, with their running times.",
 "topics": [
  {"name": "Trees", "existing": {
    "Binary Trees Intro": ("""A **tree** is a hierarchy of nodes. The top node is the **root**; nodes without children are **leaves**. In a **binary tree** every node has at most two children: left and right.

```
class Node:
    def __init__(self, value):
        self.value = value
        self.left = None
        self.right = None
```

## Vocabulary
- **Height** — number of edges on the longest path from the root to a leaf.
- **Subtree** — a node together with all its descendants.
- **Binary search tree (BST)** — for every node, values in the left subtree are smaller and values in the right subtree are larger.

## Why BSTs are useful
Searching a balanced BST takes about log2(n) steps: with 1 000 000 values that is ~20 comparisons. If values are inserted in sorted order, the tree degenerates into a list and search becomes n steps — balanced trees (AVL, red-black) prevent this.

**Key idea:** at each node a BST lets you throw away half of the remaining tree.""", VISUALGO, 25),
    "Tree Traversal": ("""**Traversal** means visiting every node once. For binary trees there are three depth-first orders:

- **Preorder:** node → left → right (copying a tree)
- **Inorder:** left → node → right (gives a BST's values in sorted order)
- **Postorder:** left → right → node (deleting a tree, evaluating expressions)

```
def inorder(node):
    if node is None:
        return
    inorder(node.left)
    print(node.value)
    inorder(node.right)
```

**Level-order** (breadth-first) visits the tree level by level using a queue.

## Practice
1. For the BST built from 50, 30, 70, 20, 40, 60, 80 write the preorder, inorder and postorder sequences.
2. Write a function that returns the height of a tree.
3. Count the leaves of a tree recursively.""", VISUALGO, 30)}, "quiz": None},
  {"name": "Sorting", "existing": {
    "Sorting Algorithms": ("""Sorting puts items in order. Different algorithms trade simplicity for speed.

| Algorithm | Idea | Average time |
|---|---|---|
| Selection sort | find the minimum, put it first, repeat | O(n²) |
| Insertion sort | insert each item into the sorted left part | O(n²), fast on almost sorted data |
| Merge sort | split in halves, sort each, merge | O(n log n) |
| Quick sort | pick a pivot, partition smaller/larger, recurse | O(n log n), worst O(n²) |

## Merge sort
```
def merge_sort(xs):
    if len(xs) <= 1:
        return xs
    mid = len(xs) // 2
    left, right = merge_sort(xs[:mid]), merge_sort(xs[mid:])
    out = []
    while left and right:
        out.append(left.pop(0) if left[0] <= right[0] else right.pop(0))
    return out + left + right
```

## Stability
A **stable** sort keeps equal items in their original order (merge sort and Python's `sorted()` are stable).

**Key idea:** for 1 000 000 items, n² is 10¹² steps while n log n is about 2·10⁷ — the algorithm matters more than the computer.""", VISUALGO, 35)},
   "quiz": [("What is the average running time of merge sort?", "O(n)", "O(n log n)", "O(n²)", "O(log n)", "B"),
            ("Which sort is fast on almost sorted data?", "Insertion sort", "Selection sort", "Quick sort with a bad pivot", "None", "A"),
            ("What is the worst case of quick sort?", "O(n log n)", "O(n)", "O(n²)", "O(1)", "C"),
            ("A stable sort…", "never uses recursion", "keeps equal items in their original order", "uses no extra memory", "is always O(n)", "B")]},
  T("Hash Tables",
    ("How hash tables work", """A **hash table** stores key–value pairs and finds a key in about **constant time**, O(1), on average. Python's `dict` and `set` are hash tables.

## The idea
1. A **hash function** turns the key into a number: `hash("SDU")`.
2. The number is reduced to an index of an internal array: `index = hash(key) % capacity`.
3. The pair is stored in that **bucket**.

## Collisions
Two keys can land in the same bucket. Two common fixes:
- **Chaining** — each bucket holds a small list of pairs.
- **Open addressing** — look for the next free slot (linear probing).

## Load factor and resizing
Load factor = items / buckets. When it grows too high (e.g. above 0.7), the table allocates a bigger array and re-inserts everything. Single inserts are still O(1) on average.

## Requirements for keys
Keys must be **hashable** and must not change: strings, numbers and tuples are fine, lists are not.

**Key idea:** hash tables trade memory and order for speed — they do not keep keys sorted."""),
    ("Practice: using hash tables", """1. Find the first repeated character in a string in one pass using a `set`.
2. Given a list of numbers and a target, find two numbers that add up to the target in O(n) (store what you have seen in a dict).
3. Group words that are anagrams of each other (key: the sorted letters).
4. Why can a list not be a dictionary key, but a tuple can?"""),
    ODS,
    [("What is the average lookup time in a hash table?", "O(1)", "O(log n)", "O(n)", "O(n²)", "A"),
     ("What is a collision?", "Two keys map to the same bucket", "The table is empty", "A key is deleted", "The hash function fails", "A"),
     ("Which of these can be a Python dict key?", "[1, 2]", "{'a': 1}", "(1, 2)", "set()", "C"),
     ("What happens when the load factor gets too high?", "Lookups stop working", "The table is resized and keys are re-inserted", "Keys are sorted", "Old keys are deleted", "B")]),
 ]},
# ------------------------------------------------------------------ 4
{"code": "INF 301", "title": "Databases", "level": "Intermediate", "provider": CS50SQL,
 "description": "Relational databases and SQL: querying tables, combining them with joins and designing a schema without redundancy.",
 "topics": [
  T("SQL Basics",
    ("SELECT, WHERE and ORDER BY", """A **relational database** stores data in tables: rows are records, columns are attributes. **SQL** is the language for asking questions about them.

```
SELECT name, gpa
FROM students
WHERE year = 2 AND gpa >= 3.0
ORDER BY gpa DESC
LIMIT 10;
```

## The parts of a query
- `SELECT` — which columns (`*` for all)
- `FROM` — which table
- `WHERE` — which rows (`=`, `<>`, `<`, `BETWEEN`, `IN (...)`, `LIKE 'A%'`, `IS NULL`)
- `ORDER BY` — sort (`ASC` by default, `DESC` for descending)
- `LIMIT` — at most N rows

## Aggregates
`COUNT(*)`, `AVG(gpa)`, `MIN`, `MAX`, `SUM`. With `GROUP BY` they work per group:
```
SELECT year, COUNT(*) AS n, AVG(gpa)
FROM students GROUP BY year HAVING COUNT(*) > 5;
```
`WHERE` filters rows **before** grouping; `HAVING` filters groups **after**.

**Key idea:** SQL describes *what* you want; the database decides *how* to get it."""),
    ("Practice: write queries", """Use the table `students(id, name, year, gpa, city)`.

1. All students from Almaty, sorted by name.
2. The three students with the highest GPA.
3. Number of students per year.
4. Years whose average GPA is above 3.2.
5. Students whose name starts with "A" and who have no city recorded (`IS NULL`).

Try your answers on SQLBolt's interactive exercises."""),
    SQLBOLT,
    [("Which clause filters rows before grouping?", "HAVING", "WHERE", "ORDER BY", "LIMIT", "B"),
     ("How do you sort results from largest to smallest?", "ORDER BY x ASC", "SORT x DOWN", "ORDER BY x DESC", "GROUP BY x", "C"),
     ("What does COUNT(*) return?", "The number of columns", "The number of rows", "The sum of values", "The first row", "B"),
     ("Which condition finds names starting with A?", "name = 'A*'", "name LIKE 'A%'", "name IN 'A'", "name STARTS 'A'", "B")]),
  {"name": "SQL Joins", "existing": {
    "SQL JOIN Tutorial": ("""Data is split across tables to avoid repetition; **joins** combine it again using matching keys.

```
SELECT s.name, c.title
FROM enrollments e
JOIN students s ON s.id = e.student_id
JOIN courses  c ON c.id = e.course_id;
```

## Kinds of joins
- **INNER JOIN** (or just `JOIN`) — only rows that have a match in both tables.
- **LEFT JOIN** — all rows of the left table; columns of the right table are `NULL` where there is no match. Use it to find "students with no enrollments": `LEFT JOIN ... WHERE e.student_id IS NULL`.
- **RIGHT JOIN** — the mirror of LEFT JOIN.
- **FULL OUTER JOIN** — all rows from both sides.
- **CROSS JOIN** — every combination (rarely what you want).

## The ON clause
`ON` states how rows match — usually a **foreign key** equals a **primary key**. Forgetting it creates a cross join with n × m rows.

**Key idea:** draw the two tables and ask "which rows must appear even without a partner?" — that decides INNER vs LEFT.

## Practice
1. List every course with the number of enrolled students, including courses with zero students.
2. Find students who are not enrolled in any course.""", CS50SQL, 30)}, "quiz": None},
  {"name": "Normalization", "existing": {
    "Normal Forms": ("""**Normalization** organises tables so that each fact is stored once. This prevents update, insert and delete anomalies.

## First normal form (1NF)
Each cell holds one atomic value; no repeating groups. ✗ `phones = "777..., 701..."` → put phones in their own table.

## Second normal form (2NF)
1NF + every non-key column depends on the **whole** primary key. In `enrollment(student_id, course_id, student_name, grade)`, `student_name` depends only on `student_id` → move it to `students`.

## Third normal form (3NF)
2NF + no non-key column depends on another non-key column (no **transitive** dependency). In `students(id, group_id, group_curator)`, the curator depends on the group → move it to `groups`.

## Anomalies normalization prevents
- **Update:** a curator's name stored in 300 rows must be changed in 300 places.
- **Insert:** you cannot add a new group until it has a student.
- **Delete:** deleting the last student of a group loses the group's curator.

**Key idea:** "the key, the whole key and nothing but the key." Sometimes a design is denormalized on purpose for faster reads — but that is a conscious decision.""", CMU445, 30)},
   "quiz": [("Which normal form forbids several values in one cell?", "1NF", "2NF", "3NF", "BCNF only", "A"),
            ("A non-key column depends on only part of a composite key. Which form is violated?", "1NF", "2NF", "3NF", "None", "B"),
            ("A transitive dependency (key → A → B) violates…", "1NF", "2NF", "3NF", "No form", "C"),
            ("Changing one fact in many rows is called…", "an insert anomaly", "an update anomaly", "a join", "an index", "B")]},
 ]},
# ------------------------------------------------------------------ 5
{"code": "CSS 203", "title": "Algorithms", "level": "Intermediate", "provider": MIT6006,
 "description": "Analysing and designing algorithms: asymptotic notation, graph search and dynamic programming — the core of technical interviews.",
 "topics": [
  T("Big-O Notation",
    ("Measuring algorithm efficiency", """**Big-O** describes how the running time (or memory) grows as the input size n grows, ignoring constants and small terms.

| Class | Name | Example |
|---|---|---|
| O(1) | constant | reading `xs[i]`, dict lookup |
| O(log n) | logarithmic | binary search |
| O(n) | linear | one loop over the list |
| O(n log n) | linearithmic | merge sort |
| O(n²) | quadratic | two nested loops over the list |
| O(2ⁿ) | exponential | trying all subsets |

## How to estimate
- Sequential steps **add**: O(n) + O(n) = O(n).
- Nested loops **multiply**: a loop of n inside a loop of n is O(n²).
- Drop constants: 3n + 100 is O(n).
- Halving the problem each step gives O(log n).

```
def has_duplicate(xs):          # O(n²)
    for i in range(len(xs)):
        for j in range(i + 1, len(xs)):
            if xs[i] == xs[j]:
                return True
    return False

def has_duplicate_fast(xs):     # O(n) with a set
    return len(set(xs)) != len(xs)
```

**Key idea:** Big-O is about growth — an O(n) algorithm beats an O(n²) one for large inputs, whatever the constants."""),
    ("Practice: analyse the code", """Give the Big-O of each fragment.

1. `for i in range(n): for j in range(10): ...`
2. `i = n; while i > 1: i //= 2`
3. `for i in range(n): for j in range(i): ...`
4. Binary search on a sorted list of n items.
5. Rewrite "find two numbers with a given sum" from O(n²) to O(n).

Watch the asymptotic-notation lessons on Khan Academy to check your reasoning."""),
    KHANALGO,
    [("What is the running time of binary search?", "O(n)", "O(log n)", "O(1)", "O(n²)", "B"),
     ("Two nested loops, each over n items, are…", "O(n)", "O(2n)", "O(n²)", "O(log n)", "C"),
     ("3n + 100 in Big-O is…", "O(3n)", "O(n + 100)", "O(n)", "O(1)", "C"),
     ("Which grows fastest?", "n log n", "n²", "2ⁿ", "n", "C")]),
  T("Graph Search (BFS and DFS)",
    ("Graphs, BFS and DFS", """A **graph** is a set of vertices connected by edges — road maps, social networks, prerequisites between courses. Store it as an **adjacency list**:

```
graph = {"A": ["B", "C"], "B": ["D"], "C": ["D"], "D": []}
```

## Breadth-first search (BFS)
Explores in layers using a **queue**. In an unweighted graph it finds the **shortest path** (fewest edges).
```
from collections import deque
def bfs(graph, start):
    seen, q = {start}, deque([start])
    while q:
        v = q.popleft()
        for w in graph[v]:
            if w not in seen:
                seen.add(w); q.append(w)
    return seen
```

## Depth-first search (DFS)
Goes as deep as possible before backtracking, using recursion or a **stack**. Used for detecting cycles, topological sorting (course prerequisites) and finding connected components.

## Cost
Both visit every vertex and edge once: **O(V + E)**.

**Key idea:** BFS = queue = shortest path in steps; DFS = stack = explore everything / ordering."""),
    ("Practice: graph problems", """1. Draw the graph of your semester's course prerequisites and find a valid order (topological sort with DFS).
2. In a grid maze (0 = free, 1 = wall), find the length of the shortest path with BFS.
3. Count the connected components ("islands") in a grid.
4. Why does BFS, but not DFS, guarantee the shortest path in an unweighted graph?"""),
    CPALGO,
    [("Which data structure does BFS use?", "Stack", "Queue", "Heap", "Hash table only", "B"),
     ("BFS on an unweighted graph finds…", "the longest path", "the shortest path in edges", "a minimum spanning tree", "all cycles", "B"),
     ("Running time of BFS/DFS with an adjacency list:", "O(V²)", "O(V + E)", "O(E log V)", "O(1)", "B"),
     ("Which task is a typical use of DFS?", "Topological sort", "Shortest path in a weighted graph", "Sorting numbers", "Hashing", "A")]),
  T("Dynamic Programming",
    ("Dynamic programming", """**Dynamic programming (DP)** solves a problem by combining answers to **overlapping subproblems**, computing each subproblem only once.

## When DP applies
1. **Optimal substructure** — the best answer is built from best answers of smaller problems.
2. **Overlapping subproblems** — the same smaller problems repeat.

## Two styles
**Top-down (memoization):** write the recursion, cache results.
**Bottom-up (tabulation):** fill a table from the smallest cases.

```
# Climbing stairs: 1 or 2 steps at a time — how many ways to reach step n?
def ways(n):
    dp = [0] * (n + 1)
    dp[0] = 1
    for i in range(1, n + 1):
        dp[i] = dp[i - 1] + (dp[i - 2] if i >= 2 else 0)
    return dp[n]
```

## Recipe
1. Define the state: what does `dp[i]` mean?
2. Write the transition: how does `dp[i]` use smaller states?
3. Set the base cases.
4. Decide the order of computation and where the answer is.

Classic problems: coin change, longest common subsequence, 0/1 knapsack, edit distance.

**Key idea:** if your recursion recomputes the same calls, store them — exponential becomes polynomial."""),
    ("Practice: DP problems", """1. Coin change: minimum number of coins (1, 5, 10) to make 37.
2. Longest common subsequence of "ALGORITHM" and "LOGARITHM".
3. 0/1 knapsack with capacity 10 and items (weight, value): (5, 10), (4, 40), (6, 30), (3, 50).
4. Explain why naive recursive Fibonacci is O(2ⁿ) and the DP version is O(n).

The DP lectures of MIT 6.006 solve these step by step."""),
    MIT6006,
    [("Which two properties make a problem suitable for DP?", "Sorting and searching", "Optimal substructure and overlapping subproblems", "Recursion and loops", "Greedy choice and hashing", "B"),
     ("Memoization means…", "solving from the largest case", "caching results of recursive calls", "sorting the input first", "using a queue", "B"),
     ("Naive recursive Fibonacci runs in…", "O(n)", "O(log n)", "exponential time", "O(1)", "C"),
     ("In bottom-up DP you…", "fill a table from the smallest cases", "guess the answer", "use only recursion", "never need base cases", "A")],
    practice_level="Advanced"),
 ]},
# ------------------------------------------------------------------ 6
{"code": "CSS 205", "title": "Object-Oriented Programming", "level": "Intermediate", "provider": ORACLEOOP,
 "description": "Designing programs with classes and objects: encapsulation, inheritance and polymorphism, with examples in Python.",
 "topics": [
  T("Classes and Objects",
    ("Classes, objects and methods", """A **class** is a blueprint; an **object** is a concrete thing built from it. A class bundles **data** (attributes) and **behaviour** (methods).

```
class BankAccount:
    def __init__(self, owner, balance=0):   # constructor
        self.owner = owner
        self.balance = balance

    def deposit(self, amount):
        self.balance += amount

    def __str__(self):
        return f"{self.owner}: {self.balance} KZT"

acc = BankAccount("Aruzhan")
acc.deposit(5000)
print(acc)        # Aruzhan: 5000 KZT
```

## Vocabulary
- `__init__` runs when an object is created.
- `self` is the object the method was called on.
- **Instance attributes** (`self.balance`) belong to one object; **class attributes** are shared by all objects.
- `__str__` controls how the object is printed.

**Key idea:** model the nouns of your problem as classes and the verbs as methods."""),
    ("Practice: design classes", """1. Write a `Student` class with name, a list of grades, `add_grade()` and `average()`.
2. Write a `Rectangle` class with `area()` and `perimeter()`; create three rectangles and print the largest.
3. Add a class attribute that counts how many `Student` objects were created.
4. What is the difference between `Student` and `Student("Dias")`?"""),
    PYCLASS,
    [("What is an object?", "A blueprint for classes", "An instance created from a class", "A function", "A module", "B"),
     ("When does __init__ run?", "When the class is defined", "When an object is created", "When the program ends", "Never automatically", "B"),
     ("What does self refer to in a method?", "The class", "The module", "The object the method was called on", "The parent class", "C"),
     ("An attribute shared by all objects of a class is…", "an instance attribute", "a class attribute", "a local variable", "a parameter", "B")]),
  T("Inheritance",
    ("Inheritance and method overriding", """**Inheritance** lets a class reuse and extend another class. The new class (**child**, subclass) gets all attributes and methods of the **parent** (superclass).

```
class Person:
    def __init__(self, name):
        self.name = name
    def describe(self):
        return f"I am {self.name}"

class Student(Person):
    def __init__(self, name, major):
        super().__init__(name)        # reuse the parent's constructor
        self.major = major
    def describe(self):               # override
        return super().describe() + f", I study {self.major}"

print(Student("Dias", "IS").describe())
```

## Terms
- **"is-a" relationship:** a Student *is a* Person — use inheritance. A Car *has an* Engine — use composition (an attribute) instead.
- **Overriding:** the child defines a method with the same name to change behaviour.
- `super()` calls the parent's version.
- `isinstance(s, Person)` is `True` for a Student.

**Key idea:** inherit to share behaviour between closely related types; prefer composition when the relation is "has-a"."""),
    ("Practice: class hierarchies", """1. Build `Shape` → `Circle`, `Square` with an overridden `area()`.
2. Build `Employee` → `Teacher`, `Admin`; give each a different `salary()` rule.
3. Decide for each pair whether inheritance or composition fits: Library–Book, Dog–Animal, University–Faculty.
4. What does `super().__init__(name)` do and what happens if you forget it?"""),
    ORACLEOOP,
    [("Inheritance models which relationship?", "has-a", "is-a", "uses-a", "none", "B"),
     ("What does super() give you?", "The child class", "Access to the parent class's methods", "A new object", "A global variable", "B"),
     ("Redefining a parent's method in the child is called…", "overloading", "overriding", "encapsulation", "hashing", "B"),
     ("Car and Engine are best modelled with…", "inheritance", "composition", "polymorphism only", "a global variable", "B")]),
  T("Polymorphism and Encapsulation",
    ("Polymorphism and encapsulation", """## Encapsulation
Hide the internal state and expose a small, safe interface. In Python a leading underscore marks an attribute as internal (`self._balance`); a **property** controls access:

```
class Account:
    def __init__(self):
        self._balance = 0
    @property
    def balance(self):
        return self._balance
    def withdraw(self, amount):
        if amount > self._balance:
            raise ValueError("Not enough money")
        self._balance -= amount
```
Other code cannot make the balance negative by accident — all changes go through `withdraw`.

## Polymorphism
"Many forms": different classes answer the **same method call** in their own way, so code can work with any of them.

```
for shape in [Circle(1), Square(2)]:
    print(shape.area())      # each class computes its own area
```
Python uses **duck typing**: if an object has the method you need, you can use it, whatever its class.

## The four pillars of OOP
Encapsulation · Abstraction · Inheritance · Polymorphism.

**Key idea:** write code against what objects *do* (their methods), not against what they *are*."""),
    ("Practice: interfaces and encapsulation", """1. Make `Shape.area()` raise `NotImplementedError` and implement it in three subclasses; sum the areas of a mixed list.
2. Add a `@property` for `Student.average` and a setter that rejects grades outside 0–100.
3. Write a function `notify_all(items)` that calls `.send()` on any object — test it with `Email` and `SMS` classes.
4. Name the four pillars of OOP and give a one-line example of each."""),
    PYCLASS,
    [("Encapsulation means…", "copying objects", "hiding internal state behind a public interface", "using many classes", "inheriting methods", "B"),
     ("Polymorphism lets you…", "call the same method on different classes", "create private variables", "avoid classes", "speed up loops", "A"),
     ("In Python, a leading underscore in _balance means…", "it is a constant", "it is internal by convention", "it is deleted", "it is global", "B"),
     ("Which is NOT one of the four pillars of OOP?", "Encapsulation", "Polymorphism", "Compilation", "Inheritance", "C")]),
 ]},
# ------------------------------------------------------------------ 7
{"code": "INF 202", "title": "Web Development", "level": "Beginner", "provider": MDNLEARN,
 "description": "How websites work and how to build them: page structure with HTML, style with CSS, behaviour with JavaScript, and communication over HTTP.",
 "topics": [
  T("HTML and CSS",
    ("Structure with HTML, style with CSS", """**HTML** describes the structure and meaning of content; **CSS** describes how it looks.

```
<!doctype html>
<html lang="en">
  <head><title>My page</title><link rel="stylesheet" href="style.css"></head>
  <body>
    <h1>Hello, SDU</h1>
    <p class="intro">A paragraph with a <a href="/about">link</a>.</p>
    <img src="logo.png" alt="SDU logo">
  </body>
</html>
```

## Semantic HTML
Use elements for their meaning: `<header>`, `<nav>`, `<main>`, `<article>`, `<button>`, `<table>` for tabular data. It helps screen readers, search engines and other developers. Always give images an `alt` text.

## CSS basics
```
.intro { color: #14213d; font-size: 18px; margin-bottom: 12px; }
```
- **Selectors:** `p`, `.class`, `#id`, `nav a`.
- **Box model:** content + padding + border + margin.
- **Layout:** Flexbox (`display: flex`) for rows/columns, Grid (`display: grid`) for two-dimensional layouts.
- **Responsive design:** `@media (max-width: 760px) { ... }` changes the layout on phones.

**Key idea:** HTML = what it is, CSS = how it looks, JavaScript = what it does."""),
    ("Practice: build a profile page", """1. Make a personal page with a heading, a photo with `alt`, a list of your courses and a link to your GitHub.
2. Style it with an external CSS file: a centered card, a coloured header, a custom font size.
3. Use Flexbox to put the photo and the text side by side, and a media query to stack them on screens below 600 px.
4. Validate your HTML with the W3C validator and fix every error."""),
    MDNLEARN,
    [("What is HTML responsible for?", "The page's behaviour", "The structure and meaning of content", "The server", "The database", "B"),
     ("Which CSS selector targets elements with class=\"card\"?", "#card", "card", ".card", "*card", "C"),
     ("What does the box model consist of?", "Content, padding, border, margin", "Header, body, footer", "HTML, CSS, JS", "Rows and columns", "A"),
     ("Which CSS feature changes the layout for small screens?", "@import", "@media queries", "z-index", "!important", "B")]),
  T("JavaScript Basics",
    ("JavaScript in the browser", """**JavaScript** makes pages interactive: it reacts to clicks, changes the page and talks to servers.

```
const button = document.querySelector("#greet");
const output = document.querySelector("#out");
button.addEventListener("click", () => {
  const name = document.querySelector("#name").value;
  output.textContent = `Hello, ${name}!`;
});
```

## Language basics
- Variables: `let` (can change), `const` (cannot be reassigned). Avoid old `var`.
- Types: number, string, boolean, `null`, `undefined`, object, array.
- Use `===` for comparison (no type conversion): `"5" == 5` is true, `"5" === 5` is false.
- Functions: `function add(a, b) { return a + b; }` or arrow functions `const add = (a, b) => a + b;`

## The DOM
The browser turns HTML into a tree of objects — the **DOM**. JavaScript finds elements (`querySelector`), changes them (`textContent`, `classList.add`) and listens to **events** (`click`, `input`, `submit`).

## Fetching data
```
const res = await fetch("/api/courses");
const courses = await res.json();
```

**Key idea:** JavaScript runs in the user's browser; never trust it for security — always check data on the server too."""),
    ("Practice: interactive page", """1. Build a counter with + and − buttons that never goes below 0.
2. Make a to-do list: an input, an "Add" button, and a click on an item to cross it out.
3. Show a live character count under a textarea (max 300).
4. Explain the difference between `==` and `===` with two examples."""),
    JSINFO,
    [("Which keyword declares a variable that cannot be reassigned?", "let", "var", "const", "static", "C"),
     ("What does \"5\" === 5 return?", "true", "false", "undefined", "an error", "B"),
     ("What is the DOM?", "A database", "The tree of objects the browser builds from HTML", "A CSS framework", "A server", "B"),
     ("How do you react to a button click?", "button.onhover", "addEventListener('click', ...)", "button.click = true", "CSS :click", "B")]),
  T("HTTP and REST APIs",
    ("HTTP requests and REST", """Browsers and servers talk using **HTTP**: the client sends a **request**, the server answers with a **response**.

```
GET /api/courses/7 HTTP/1.1
Host: learning.sdu.edu.kz
Accept: application/json
```
```
HTTP/1.1 200 OK
Content-Type: application/json

{"id": 7, "title": "Web Development"}
```

## Methods
`GET` read · `POST` create · `PUT`/`PATCH` update · `DELETE` remove. GET must not change data.

## Status codes
- **2xx** success (200 OK, 201 Created)
- **3xx** redirect (302 Found)
- **4xx** client error (400 Bad Request, 401 Unauthorized, 403 Forbidden, 404 Not Found)
- **5xx** server error (500, 503 Service Unavailable)

## REST
A style for APIs: **resources** have URLs (`/courses`, `/courses/7/lessons`), HTTP methods say what to do, responses are usually JSON, and every request carries all it needs (stateless).

HTTP is stateless, so logins use **cookies** or **tokens** sent with every request. **HTTPS** encrypts the traffic.

**Key idea:** URL = which resource, method = which action, status code = what happened."""),
    ("Practice: explore real requests", """1. Open the browser DevTools → Network tab, reload any site and find one GET request: note its status code and Content-Type.
2. Design REST URLs and methods for: list courses, create a course, enrol a student, remove a lesson.
3. Which status code fits: wrong password, page does not exist, new user created, database is down?
4. Why must a GET request not change data?"""),
    MDNHTTP,
    [("Which HTTP method should only read data?", "POST", "GET", "DELETE", "PUT", "B"),
     ("What does status 404 mean?", "Server error", "Created", "Not Found", "Redirect", "C"),
     ("Status codes 5xx mean…", "client errors", "server errors", "success", "redirects", "B"),
     ("In REST, /courses/7 identifies…", "an action", "a resource", "a status code", "a cookie", "B")]),
 ]},
# ------------------------------------------------------------------ 8
{"code": "CSS 301", "title": "Operating Systems", "level": "Advanced", "provider": OSTEP,
 "description": "What happens under your programs: processes and threads, CPU scheduling and memory management.",
 "topics": [
  T("Processes and Threads",
    ("Processes, threads and concurrency", """A **process** is a running program: its code, memory (address space), open files and CPU state. The OS gives each process the illusion of having its own computer.

## Process states
**New → Ready → Running → Waiting (for I/O) → Ready … → Terminated.** The OS switches between processes with a **context switch** (save registers of one, load another).

On Linux a process is created with `fork()` (copy of the parent) and usually `exec()` (load a new program).

## Threads
A **thread** is an independent flow of execution **inside** a process. Threads of one process share memory and files but have their own stack and registers.
- + cheap to create, easy to share data
- − shared data must be protected

## Race conditions
Two threads doing `count += 1` at the same time can lose an update, because the operation is read → add → write. Protect **critical sections** with a **lock (mutex)**:
```
with lock:
    count += 1
```
Careless locking can cause **deadlock**: thread A holds lock 1 and waits for 2, thread B holds 2 and waits for 1.

**Key idea:** processes are isolated from each other; threads share memory — faster, but you must synchronise."""),
    ("Practice: concurrency", """1. Draw the process state diagram and mark which events cause each transition.
2. Write a Python program where 4 threads each add 1 to a shared counter 100 000 times — run it without and with `threading.Lock()` and compare.
3. Give the four conditions needed for a deadlock.
4. When would you use several processes instead of threads?"""),
    OSTEP,
    [("What do threads of the same process share?", "Nothing", "Memory and open files", "Only the stack", "Registers", "B"),
     ("A race condition happens when…", "a program is too slow", "the result depends on the timing of concurrent threads", "a process is terminated", "memory is full", "B"),
     ("What protects a critical section?", "A lock (mutex)", "A bigger CPU", "A loop", "A context switch", "A"),
     ("Saving one process's CPU state and loading another's is a…", "fork", "deadlock", "context switch", "page fault", "C")]),
  T("CPU Scheduling",
    ("CPU scheduling algorithms", """When several processes are ready, the **scheduler** chooses which one runs next.

## Metrics
- **Turnaround time** = finish − arrival
- **Waiting time** = time spent in the ready queue
- **Response time** = first run − arrival (important for interactive apps)

## Algorithms
| Algorithm | Rule | Notes |
|---|---|---|
| FCFS | first come, first served | simple; short jobs wait behind long ones (convoy effect) |
| SJF | shortest job first | minimal average waiting time, but needs to know job lengths |
| Round Robin | each process gets a time slice (quantum), then goes to the back | good response time; quantum too small = many context switches |
| Priority | highest priority first | low-priority jobs can starve → use aging |
| MLFQ | several queues; jobs that use a whole slice move down | approximates SJF without knowing lengths (used by real OSes) |

## Example
Jobs A=8, B=4, C=1 ms arrive at time 0.
FCFS order A, B, C: waiting 0, 8, 12 → average 6.67 ms.
SJF order C, B, A: waiting 0, 1, 5 → average 2 ms.

**Key idea:** no scheduler is best for everything — it is a trade-off between throughput, fairness and response time."""),
    ("Practice: compute schedules", """Jobs (arrival, burst): P1 (0, 6), P2 (1, 3), P3 (2, 8), P4 (3, 2).

1. Draw the Gantt chart for FCFS and SJF (non-preemptive); compute the average waiting time for each.
2. Do the same for Round Robin with quantum 2.
3. Which algorithm gives the best response time? Which the best average waiting time?
4. What is starvation and how does aging fix it?"""),
    OSTEP,
    [("Which algorithm minimises average waiting time when job lengths are known?", "FCFS", "SJF", "Round Robin", "Random", "B"),
     ("Round Robin gives each process…", "unlimited time", "a fixed time slice", "the highest priority", "its own CPU", "B"),
     ("Short jobs waiting behind one long job in FCFS is called…", "starvation", "the convoy effect", "thrashing", "deadlock", "B"),
     ("Aging is used to prevent…", "starvation", "page faults", "context switches", "race conditions", "A")]),
  T("Memory Management",
    ("Virtual memory and paging", """Every process sees its own **virtual address space**; the OS and the hardware (MMU) translate virtual addresses into physical ones. This isolates processes and lets programs use more memory than is physically free.

## Paging
Memory is divided into fixed-size **pages** (often 4 KB) and physical **frames**. A **page table** maps page numbers to frame numbers.
- Virtual address = page number + offset.
- The **TLB** caches recent translations to keep them fast.

## Page faults
If a page is not in RAM, the access causes a **page fault**: the OS loads the page from disk and retries. If RAM is full, a **page replacement** algorithm picks a victim:
- **FIFO** — oldest page out (can show Belady's anomaly)
- **LRU** — least recently used page out (good, but costly to track exactly)
- **Optimal** — the page used furthest in the future (theoretical best)

**Thrashing:** when processes need more pages than fit, the system spends its time swapping instead of working.

## Stack and heap
Inside a process: code, global data, the **heap** (dynamic allocations) and the **stack** (function calls).

**Key idea:** virtual memory = isolation + the illusion of a big, private memory."""),
    ("Practice: paging", """1. With 4 KB pages, what are the page number and offset of virtual address 20 500?
2. Reference string 7 0 1 2 0 3 0 4 2 3, 3 frames: count page faults for FIFO and LRU.
3. Explain what the TLB is and why a TLB miss is slower.
4. What are the symptoms of thrashing and how can the OS reduce it?"""),
    OSTEP,
    [("What translates virtual addresses to physical ones?", "The compiler", "The page table / MMU", "The scheduler", "The file system", "B"),
     ("A page fault happens when…", "a page is not in RAM", "the CPU is idle", "a thread is created", "a file is closed", "A"),
     ("Which replacement algorithm removes the least recently used page?", "FIFO", "LRU", "Optimal", "Random", "B"),
     ("What is the TLB?", "A cache of address translations", "A disk", "A scheduling queue", "A lock", "A")]),
 ]},
# ------------------------------------------------------------------ 9
{"code": "INF 313", "title": "Computer Networks", "level": "Intermediate", "provider": NETBOOK,
 "description": "How data travels across the internet: the layered model, IP addressing and subnets, and the DNS system that turns names into addresses.",
 "topics": [
  T("Network Layers (TCP/IP)",
    ("The layered model", """Networks are built in **layers**; each layer offers a service to the one above and hides the details below.

| TCP/IP layer | OSI layers | Job | Examples |
|---|---|---|---|
| Application | 7, 6, 5 | what the user's program needs | HTTP, DNS, SMTP |
| Transport | 4 | process-to-process delivery | TCP, UDP (ports) |
| Internet | 3 | host-to-host across networks | IP, ICMP (routers) |
| Link | 2, 1 | one hop on one medium | Ethernet, Wi-Fi (switches, MAC) |

## Encapsulation
Going down, each layer adds its own header: HTTP data → TCP segment → IP packet → Ethernet frame. The receiver removes the headers in reverse order.

## TCP vs UDP
- **TCP:** connection (3-way handshake SYN, SYN-ACK, ACK), reliable, ordered, flow and congestion control — web, e-mail, files.
- **UDP:** no connection, no guarantees, low overhead — video calls, games, DNS queries.

**Ports** identify the program on a host: 80 HTTP, 443 HTTPS, 53 DNS, 22 SSH.

**Key idea:** a router works at the Internet layer (IP addresses), a switch at the Link layer (MAC addresses)."""),
    ("Practice: layers in action", """1. Put in order the headers a web page passes through when it leaves your laptop.
2. TCP or UDP: online banking, live football stream, DNS lookup, file download? Explain each.
3. Run `tracert sdu.edu.kz` (Windows) and count the routers on the path.
4. Describe the TCP three-way handshake in your own words."""),
    NETBOOK,
    [("Which layer is responsible for delivery between processes using ports?", "Link", "Internet", "Transport", "Application", "C"),
     ("Which protocol is connection-oriented and reliable?", "UDP", "TCP", "IP", "ICMP", "B"),
     ("A router mainly works with…", "MAC addresses", "IP addresses", "port numbers only", "URLs", "B"),
     ("Which port does HTTPS use by default?", "80", "21", "443", "53", "C")]),
  T("IP Addressing and Subnets",
    ("IPv4 addresses and subnetting", """An **IPv4 address** is 32 bits written as four numbers 0–255: `192.168.10.25`. It has a **network part** and a **host part**; the **subnet mask** (or prefix length) says where the split is.

## CIDR notation
`192.168.10.0/24` → the first 24 bits are the network, mask `255.255.255.0`, 256 addresses:
- network address `192.168.10.0`
- broadcast address `192.168.10.255`
- usable hosts `.1`–`.254` → 2⁸ − 2 = **254**

## Subnetting example
Split `192.168.10.0/24` into 4 equal subnets → borrow 2 bits → `/26` (64 addresses, 62 hosts each):
`.0/26`, `.64/26`, `.128/26`, `.192/26`.

## Private addresses and NAT
`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16` are private; a home router uses **NAT** to share one public address.

## IPv6
128-bit addresses like `2001:db8::1` — enough for every device; no NAT needed.

**Key idea:** hosts in the same subnet talk directly; to reach another subnet a packet goes to the **default gateway** (router)."""),
    ("Practice: subnetting", """1. For `10.20.30.40/20` find the network address, broadcast address and number of usable hosts.
2. Split `172.16.0.0/24` into subnets for 100, 50 and 20 hosts (VLSM).
3. Are `192.168.1.10/25` and `192.168.1.200/25` in the same subnet?
4. Why does a home network use `192.168.x.x`?

Practise in Packet Tracer the same way as in the INF 313 labs."""),
    NETBOOK,
    [("How many usable host addresses does a /24 network have?", "256", "254", "255", "128", "B"),
     ("What is the subnet mask for /26?", "255.255.255.0", "255.255.255.192", "255.255.255.128", "255.255.0.0", "B"),
     ("Which address is private?", "8.8.8.8", "192.168.5.1", "172.32.0.1", "11.0.0.1", "B"),
     ("To reach another subnet, a host sends the packet to…", "the DNS server", "the default gateway", "the broadcast address", "the switch only", "B")]),
  T("DNS",
    ("The Domain Name System", """People remember names (`sdu.edu.kz`); computers need IP addresses. **DNS** is the distributed directory that translates between them.

## How a lookup works
1. Your computer asks its **recursive resolver** (from your ISP or e.g. 8.8.8.8).
2. If the answer is not cached, the resolver asks a **root server** → which points to the **TLD server** for `.kz` → which points to the **authoritative server** for `sdu.edu.kz`.
3. The authoritative server returns the address; the resolver caches it for the record's **TTL** and answers you.

## Record types
| Type | Meaning |
|---|---|
| A / AAAA | name → IPv4 / IPv6 address |
| CNAME | alias of another name |
| MX | mail server of the domain |
| NS | authoritative name servers |
| TXT | free text (e.g. domain verification) |

DNS mostly uses **UDP port 53** (TCP for large answers).

## Try it
`nslookup sdu.edu.kz` or `nslookup -type=MX gmail.com`.

**Key idea:** DNS is hierarchical and heavily cached — that is why it scales to the whole internet."""),
    ("Practice: DNS lookups", """1. Use `nslookup` to find the A record of three sites and the MX record of one university.
2. Draw the path of a lookup for `moodle.example.kz` that is not cached anywhere.
3. What would happen if a record's TTL were 1 second? 1 week?
4. What is the difference between an A record and a CNAME?"""),
    NETBOOK,
    [("What does DNS do?", "Encrypts traffic", "Translates names to IP addresses", "Assigns MAC addresses", "Routes packets", "B"),
     ("Which record maps a name to an IPv4 address?", "MX", "CNAME", "A", "NS", "C"),
     ("Which port does DNS mainly use?", "UDP 53", "TCP 80", "TCP 443", "UDP 67", "A"),
     ("What does TTL control for a DNS record?", "Its security", "How long it may be cached", "Its size", "Its owner", "B")]),
 ]},
# ------------------------------------------------------------------ 10
{"code": "INF 451", "title": "Software Engineering", "level": "Intermediate", "provider": MISSING,
 "description": "How teams build software: Agile and Scrum, version control with Git, and testing — the practices used in this very project.",
 "topics": [
  T("Agile and Scrum",
    ("Agile and the Scrum framework", """**Agile** is a way of building software in short iterations with frequent feedback, instead of one big plan up front (waterfall).

## Scrum roles
- **Product Owner** — owns the Product Backlog and decides what is most valuable.
- **Scrum Master** — helps the team follow Scrum and removes obstacles.
- **Developers** — build a usable Increment every Sprint.

## Events
- **Sprint** — a fixed time box (1–4 weeks) that ends with a usable increment.
- **Sprint Planning** — choose backlog items and a Sprint Goal.
- **Daily Scrum** — 15 minutes to inspect progress and adapt the plan.
- **Sprint Review** — show the increment to stakeholders.
- **Retrospective** — improve how the team works.

## Artifacts
**Product Backlog** (ordered list of user stories), **Sprint Backlog**, **Increment** — with the **Definition of Done**.

## User stories
"As a *student*, I want *to see my progress*, so that *I can plan my study*." Good stories are small, testable and have **acceptance criteria** (Given / When / Then). Teams estimate them in **story points**.

**Key idea:** deliver small working pieces often, inspect, and adapt."""),
    ("Practice: plan a sprint", """1. Write three user stories with Given/When/Then acceptance criteria for a library app.
2. Estimate them in story points with planning poker in your team.
3. Fill a Sprint Backlog for a 2-week sprint with a clear Sprint Goal.
4. Hold a 10-minute retrospective: what went well, what to improve, one action item."""),
    SCRUM,
    [("Who orders the Product Backlog?", "Scrum Master", "Product Owner", "The customer's manager", "Developers only", "B"),
     ("How long is the Daily Scrum?", "1 hour", "15 minutes", "As long as needed", "One day", "B"),
     ("Which event focuses on improving how the team works?", "Sprint Review", "Sprint Retrospective", "Sprint Planning", "Daily Scrum", "B"),
     ("A good user story has…", "only a title", "acceptance criteria", "the code inside", "no estimate ever", "B")]),
  T("Version Control with Git",
    ("Git basics for teams", """**Git** records the history of your project so you can go back, compare versions and work in parallel with teammates.

```
git init                      # start a repository
git status                    # what changed?
git add app.py                # stage a change
git commit -m "Add login"     # save a snapshot
git log --oneline             # history
```

## Branches
A **branch** is an independent line of work.
```
git switch -c feature/profile   # new branch
# ...commit work...
git switch main
git merge feature/profile
```
If both branches changed the same lines, Git reports a **merge conflict**: edit the file, keep the right version, `git add`, `git commit`.

## Remotes (GitHub)
`git clone URL`, `git pull` (get teammates' work), `git push` (share yours). Teams usually open a **pull request** so someone reviews the code before it reaches `main`.

## Good habits
- Small commits with clear messages ("Fix quiz score rounding", not "update").
- Never commit passwords or `.env` files — use `.gitignore`.
- Pull before you start working.

**Key idea:** commit = snapshot, branch = parallel line of work, pull request = review before merging."""),
    ("Practice: a team workflow", """1. Create a repository, make three commits and view them with `git log --oneline`.
2. Create a branch, change a file, merge it back into `main`.
3. Create a merge conflict on purpose with a teammate and resolve it.
4. Add a `.gitignore` that excludes `__pycache__/` and `.env`."""),
    PROGIT,
    [("Which command saves a snapshot of staged changes?", "git add", "git commit", "git push", "git status", "B"),
     ("What is a branch?", "A copy of the internet", "An independent line of development", "A deleted file", "A remote server", "B"),
     ("When does a merge conflict happen?", "Always on merge", "When both branches changed the same lines", "When a file is added", "Never", "B"),
     ("What should never be committed?", "README.md", "Source code", "Passwords and .env files", "Tests", "C")]),
  T("Software Testing",
    ("Testing levels and techniques", """Tests check that software does what it should — and keep doing it after changes (**regression testing**).

## The test pyramid
- **Unit tests** (many, fast) — one function or class in isolation.
- **Integration tests** (fewer) — several parts together, e.g. code + database.
- **End-to-end tests** (few, slow) — the whole system the way a user uses it.

```
def letter(score):
    return "A" if score >= 90 else "B" if score >= 75 else "C"

def test_letter():
    assert letter(95) == "A"
    assert letter(75) == "B"      # boundary value
    assert letter(0) == "C"
```

## Designing test cases
- **Equivalence classes:** one value from each group of inputs that behave the same.
- **Boundary values:** test at and around the limits (74, 75, 76).
- **Negative tests:** invalid input must be rejected with a clear message.
- **Given / When / Then:** the same format as acceptance criteria in user stories.

## Other kinds
Black-box vs white-box testing, performance tests, security tests, usability tests.

**Key idea:** many small fast tests at the bottom, a few end-to-end tests at the top, and run them all after every change."""),
    ("Practice: write tests", """1. Write unit tests for a function that checks whether a password is strong (length, digit, letter).
2. Choose boundary values for "age must be 16–65".
3. Write three Given/When/Then scenarios for logging in (success, wrong password, deactivated account).
4. Look at `test_sprint7.py` of this project: find one unit-level, one integration and one end-to-end check."""),
    PYRAMID,
    [("Which tests should be the most numerous?", "End-to-end", "Unit", "Manual", "Performance", "B"),
     ("Testing at 74, 75 and 76 for a limit of 75 is…", "boundary value analysis", "load testing", "a code review", "debugging", "A"),
     ("Running old tests after a change to catch new bugs is…", "smoke testing", "regression testing", "unit design", "deployment", "B"),
     ("An end-to-end test checks…", "one function", "the whole system as a user uses it", "only the database", "only the CSS", "B")]),
 ]},
]
