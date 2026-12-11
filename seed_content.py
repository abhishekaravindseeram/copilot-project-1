"""
seed_content.py
---------------
WHAT THIS FILE DOES (say this in your review):
  This file is PURE DATA - no database code here.
  It holds all the teaching content for the DBMS subject:

    - 1 subject  (DBMS)
    - 8 topics   (each has 6 parts: fast definition, kid explanation,
                  real-life example, exam answer, remember box,
                  3 statements to remember)
    - 48 quiz questions  (6 per topic: 2 easy, 2 medium, 2 hard)
    - 3 demo users       (2 students + 1 teacher)

  Nice viva line: "All teaching content is in ONE data file, so a teacher
  can add topics without touching any logic code."
"""

# ---------------------------------------------------------------
# SUBJECT
# ---------------------------------------------------------------
SUBJECT = {
    "name": "DBMS",
    "description": "Database Management Systems - how data is stored, linked and protected.",
}

# ---------------------------------------------------------------
# TOPICS (each topic dict has all 6 required teaching parts)
# ---------------------------------------------------------------
TOPICS = [
    {
        "name": "ER Model",
        "fast_definition": "The ER (Entity-Relationship) Model plans a database as a picture: "
                           "rectangles are Entities, ellipses are Attributes, diamonds are Relationships.",
        "kid_explanation": "Before building a house we draw its map. Before building a database we draw an "
                           "ER diagram. To describe a school: 'Student' and 'Teacher' are things (entities), "
                           "'name' and 'age' are their details (attributes), and 'teaches' is how they are "
                           "connected (relationship). The picture is drawn first, and the real tables are "
                           "built from it later.",
        "example": "A food-delivery app first draws an ER diagram: Customer, Restaurant and Order are "
                   "entities; 'places' and 'serves' are the relationship lines between them.",
        "exam_answer": "The ER Model is a high-level conceptual data model used in database design "
                       "(proposed by Peter Chen, 1976). It describes data as Entities (real-world objects "
                       "such as Student), Attributes (properties such as Roll_No) and Relationships "
                       "(associations such as 'enrolls in'). Cardinality shows how many entities take part: "
                       "1:1, 1:N or M:N. Key symbols: rectangle = entity, ellipse = attribute, "
                       "diamond = relationship, double rectangle = weak entity. The ER diagram is converted "
                       "into relational tables during implementation.",
        "remember_box": "Draw the ER picture first - build the tables later.",
        "statements": [
            "Rectangle = entity, ellipse = attribute, diamond = relationship.",
            "Cardinality types are 1:1, 1:N and M:N.",
            "A weak entity cannot be identified without its owner entity.",
        ],
    },
    {
        "name": "Normalization",
        "fast_definition": "Normalization splits big messy tables into clean small tables (1NF, 2NF, 3NF) "
                           "so that every fact is stored in exactly one place.",
        "kid_explanation": "If you write your best friend's phone number on every page of your diary, then "
                           "one number change means fixing many pages. Normalization says: store the phone "
                           "number once in a contacts page and just refer to it. In databases this stops the "
                           "same data from being repeated, so nothing becomes wrong or wasted.",
        "example": "A school writes the class-teacher's phone number inside every student row. When the "
                   "teacher changes phones, hundreds of rows must be corrected. After normalization the "
                   "phone number lives in ONE Teacher table.",
        "exam_answer": "Normalization is the process of organizing tables to reduce redundancy and avoid "
                       "insertion, update and deletion anomalies. 1NF: every column holds atomic "
                       "(indivisible) values. 2NF: 1NF + no partial dependency, i.e. non-key columns must "
                       "depend on the WHOLE composite key. 3NF: 2NF + no transitive dependency, i.e. "
                       "non-key columns must not depend on other non-key columns. BCNF is a stricter 3NF "
                       "where every determinant must be a super key.",
        "remember_box": "Every fact is stored in exactly one place.",
        "statements": [
            "1NF = atomic values in every column.",
            "2NF removes partial dependency on a composite key.",
            "3NF removes transitive dependency (A to B to C).",
        ],
    },
    {
        "name": "SQL Joins",
        "fast_definition": "A JOIN combines rows from two tables using a common column: INNER (only "
                           "matches), LEFT, RIGHT and FULL (keep everything from one or both sides).",
        "kid_explanation": "You have one list with student names and another list with marks. To build a "
                           "report card you match students by roll number and write both pieces of "
                           "information side by side. JOIN is exactly this matching game, done by SQL on "
                           "two tables.",
        "example": "Joining the Customers table with the Orders table on customer_id answers "
                   "'which customer bought what'.",
        "exam_answer": "A JOIN retrieves rows from two or more tables based on a related column. "
                       "INNER JOIN returns only matching rows. LEFT JOIN returns all rows of the left "
                       "table plus matches (NULL where no match). RIGHT JOIN keeps all rows of the right "
                       "table. FULL OUTER JOIN keeps all rows of both tables. CROSS JOIN pairs every row "
                       "of A with every row of B (Cartesian product, m x n rows).",
        "remember_box": "INNER = only matches; LEFT = all left rows, even without a match.",
        "statements": [
            "The join condition uses a common column like customer_id.",
            "Unmatched rows in a LEFT JOIN get NULL from the other table.",
            "CROSS JOIN gives m x n rows.",
        ],
    },
    {
        "name": "Transactions",
        "fast_definition": "A transaction is a group of database steps that must fully succeed or fully "
                           "fail - summarized by ACID (Atomicity, Consistency, Isolation, Durability).",
        "kid_explanation": "Sending pocket money on UPI has two steps: money leaves your account and money "
                           "reaches your friend. If the phone dies after step one, money must not vanish! "
                           "A transaction is the database's promise: both steps finish together, or nothing "
                           "happens and everything goes back to how it was.",
        "example": "A UPI money transfer is ONE transaction containing a debit and a credit; any error in "
                   "the middle triggers ROLLBACK.",
        "exam_answer": "A transaction is a logical unit of work that must execute completely or not at "
                       "all. ACID properties: Atomicity - all operations happen or none; Consistency - the "
                       "database moves from one valid state to another; Isolation - concurrent "
                       "transactions do not disturb each other; Durability - once committed, changes "
                       "survive power failure. COMMIT makes changes permanent; ROLLBACK undoes all changes "
                       "of the transaction.",
        "remember_box": "All or nothing - that is Atomicity.",
        "statements": [
            "COMMIT saves permanently; ROLLBACK undoes the transaction.",
            "Durability keeps committed data safe even after a crash.",
            "Isolation stops two users from overwriting each other.",
        ],
    },
    {
        "name": "Indexing",
        "fast_definition": "An index is an extra sorted lookup structure (usually a B+ tree) that helps "
                           "the database find rows fast, like the index page of a book.",
        "kid_explanation": "To find 'Tiger' in a 500-page book you do not read every page - you open the "
                           "index at the back, which points to the exact page. A database index keeps the "
                           "searched column sorted with pointers to the rows, so the database jumps "
                           "straight to the answer instead of scanning everything.",
        "example": "With an index on roll_number, finding student number 42 among 10,000 rows becomes "
                   "instant instead of a full scan.",
        "exam_answer": "An index is a data structure, most commonly a B+ tree, that speeds up SELECT "
                       "queries with WHERE or JOIN conditions. Types: primary/clustered index (the rows "
                       "themselves are stored in index order; only one per table) and secondary/"
                       "non-clustered index (a separate structure with pointers). Trade-off: faster reads, "
                       "but extra storage and slightly slower INSERT/UPDATE - so we index only frequently "
                       "searched columns.",
        "remember_box": "Index = fast search, slightly slower saves.",
        "statements": [
            "B+ tree is the standard index structure.",
            "A table can have only ONE clustered index.",
            "Indexes speed up reads but slow down writes a little.",
        ],
    },
    {
        "name": "Keys",
        "fast_definition": "Keys identify rows and connect tables: super key, candidate key, primary key "
                           "(chosen one), alternate keys (the rest), and foreign keys that link tables.",
        "kid_explanation": "In your class, roll number 7 points to exactly one student - no confusion. A "
                           "primary key is that roll number for a table. When the marks table wants to "
                           "talk about you, it also writes your roll number; that copied roll number is "
                           "called a foreign key.",
        "example": "An Aadhaar number identifies a person uniquely; when an order form stores your "
                   "Aadhaar, it acts as a foreign key linking the order to you.",
        "exam_answer": "Super key: any set of columns that uniquely identifies a row. Candidate key: a "
                       "MINIMAL super key (remove any column and it stops being unique). Primary key: the "
                       "candidate key we finally choose - must be UNIQUE and NOT NULL. Alternate keys: the "
                       "candidate keys not chosen. Foreign key: a column that refers to the primary key of "
                       "another table and enforces referential integrity. Composite key: a key made of two "
                       "or more columns together.",
        "remember_box": "Primary key = unique + never NULL; foreign key = a link to another table.",
        "statements": [
            "Every candidate key is a super key, but not every super key is a candidate key.",
            "A primary key can never be NULL or repeated.",
            "A foreign key enforces referential integrity between two tables.",
        ],
    },
    {
        "name": "Relational Algebra",
        "fast_definition": "Relational Algebra is the mathematics behind SQL: pick rows with sigma, pick "
                           "columns with pi, combine tables with join.",
        "kid_explanation": "Think of table recipes: 'keep only the rows where marks > 80' is one step "
                           "(selection sigma), 'show only the name column' is another step (projection pi), "
                           "and 'stick two tables together' is the join step. Every SQL query you write is "
                           "converted by the DBMS into these small steps.",
        "example": "Topper list = sigma(marks > 80) on Students, then pi(name) - first filter the rows, "
                   "then show only names.",
        "exam_answer": "Relational algebra is a procedural query language - it says HOW to get the result "
                       "step by step. Basic operations: Selection sigma (pick rows by condition), "
                       "Projection pi (pick columns), Union, Set Difference, Cartesian Product and Rename. "
                       "Derived operations: Join, Intersection and Division. Division answers queries with "
                       "'for all' (e.g. students who enrolled in ALL courses). SQL is the practical "
                       "version of relational algebra.",
        "remember_box": "Sigma filters rows, pi filters columns.",
        "statements": [
            "Selection works on rows; projection works on columns.",
            "Union and difference need union-compatible tables (same columns).",
            "A join is a Cartesian product followed by a selection.",
        ],
    },
    {
        "name": "Concurrency Control",
        "fast_definition": "Concurrency control lets many users use the database at the same time without "
                           "corrupting data, using locks (shared for reading, exclusive for writing).",
        "kid_explanation": "One sandpit, two kids, one bucket: if both grab it at once there is a fight. "
                           "So the rule is 'take the bucket, use it, give it back'. A database locks a row "
                           "while one user edits it, so other users wait a second instead of destroying "
                           "each other's work.",
        "example": "Two fans book the last movie ticket in the same second. Locking lets one booking "
                   "succeed and shows the other 'seat just sold' instead of selling one seat twice.",
        "exam_answer": "Concurrency control coordinates simultaneous transactions. Problems without it: "
                       "lost update, dirty read, unrepeatable read and phantom read. Solutions: locking "
                       "protocols (Shared lock for reading, Exclusive lock for writing; Two-Phase Locking "
                       "= acquire locks in a growing phase, release in a shrinking phase), timestamp "
                       "ordering and optimistic methods. The correctness goal is serializability - the "
                       "result must equal some serial (one-by-one) execution.",
        "remember_box": "Lock before you write, release after commit.",
        "statements": [
            "Shared lock = many can read; exclusive lock = only one can write.",
            "Two-Phase Locking has a growing phase and a shrinking phase.",
            "The goal of concurrency control is serializability.",
        ],
    },
]

# ---------------------------------------------------------------
# QUESTIONS  (6 per topic = 48 total)
# Each question: difficulty, question text, 4 options, correct letter,
# and a simple explanation shown after answering.
# ---------------------------------------------------------------
QUESTIONS = {
    "ER Model": [
        {
            "difficulty": "easy",
            "question": "In an ER diagram, an entity is drawn as a...",
            "options": {"A": "Rectangle", "B": "Diamond", "C": "Ellipse", "D": "Line"},
            "correct": "A",
            "explanation": "Rectangle = entity, diamond = relationship, ellipse = attribute.",
        },
        {
            "difficulty": "easy",
            "question": "Which of these is shown using an ellipse (oval) in an ER diagram?",
            "options": {"A": "Entity", "B": "Relationship", "C": "Attribute", "D": "Table"},
            "correct": "C",
            "explanation": "Attributes like name and age are drawn as ellipses.",
        },
        {
            "difficulty": "medium",
            "question": "One student can enroll in many courses, and one course can have many students. This relationship is...",
            "options": {"A": "1:1", "B": "1:N", "C": "M:N", "D": "None of these"},
            "correct": "C",
            "explanation": "Many on both sides = many-to-many (M:N).",
        },
        {
            "difficulty": "medium",
            "question": "Which of these is an ATTRIBUTE, not an entity, in a college database?",
            "options": {"A": "Student", "B": "Course", "C": "Roll_Number", "D": "Teacher"},
            "correct": "C",
            "explanation": "Roll_Number is a property of Student, so it is an attribute.",
        },
        {
            "difficulty": "hard",
            "question": "A double ellipse in an ER diagram represents a ______ attribute.",
            "options": {"A": "Key", "B": "Multivalued", "C": "Derived", "D": "Simple"},
            "correct": "B",
            "explanation": "Double ellipse = multivalued (e.g. many phone numbers). A dashed ellipse means derived.",
        },
        {
            "difficulty": "hard",
            "question": "A weak entity is one that...",
            "options": {"A": "Has no attributes", "B": "Cannot be identified without its owner entity",
                        "C": "Has no relationships", "D": "Is always optional"},
            "correct": "B",
            "explanation": "A weak entity depends on an identifying (owner) entity and is drawn as a double rectangle.",
        },
    ],
    "Normalization": [
        {
            "difficulty": "easy",
            "question": "In 1NF, every column must contain...",
            "options": {"A": "Atomic (single) values", "B": "Numbers only",
                        "C": "Sorted data", "D": "Foreign keys"},
            "correct": "A",
            "explanation": "1NF means no lists or groups inside one cell - one value per cell.",
        },
        {
            "difficulty": "easy",
            "question": "The main purpose of normalization is to...",
            "options": {"A": "Remove redundancy and anomalies", "B": "Make the database bigger",
                        "C": "Encrypt the data", "D": "Slow down queries"},
            "correct": "A",
            "explanation": "Less repetition = fewer insert, update and delete problems.",
        },
        {
            "difficulty": "medium",
            "question": "A table has composite key (StudentID, CourseID) and StudentName depends only on StudentID. Which normal form does it violate?",
            "options": {"A": "1NF", "B": "2NF", "C": "3NF", "D": "4NF"},
            "correct": "B",
            "explanation": "A non-key column depending on PART of the key = partial dependency, removed in 2NF.",
        },
        {
            "difficulty": "medium",
            "question": "Transitive dependency (non-key column depending on another non-key column) is removed in...",
            "options": {"A": "1NF", "B": "2NF", "C": "3NF", "D": "None of these"},
            "correct": "C",
            "explanation": "3NF: non-key columns must not depend on other non-key columns.",
        },
        {
            "difficulty": "hard",
            "question": "The UPDATE anomaly means...",
            "options": {"A": "The same data repeated in many rows must be changed in many places",
                        "B": "Data cannot be changed at all",
                        "C": "Updates are always slow",
                        "D": "The primary key changes by itself"},
            "correct": "A",
            "explanation": "Repetition forces multi-row corrections - normalization removes this.",
        },
        {
            "difficulty": "hard",
            "question": "A relation is in BCNF if, for every non-trivial functional dependency X to Y...",
            "options": {"A": "X is a super key", "B": "Y is a super key",
                        "C": "X is a single column", "D": "Y is never NULL"},
            "correct": "A",
            "explanation": "BCNF is a stricter 3NF: every determinant must be a super key.",
        },
    ],
    "SQL Joins": [
        {
            "difficulty": "easy",
            "question": "Which join returns ONLY the rows that have a match in both tables?",
            "options": {"A": "INNER JOIN", "B": "LEFT JOIN", "C": "FULL OUTER JOIN", "D": "CROSS JOIN"},
            "correct": "A",
            "explanation": "INNER = only the matched rows from both tables.",
        },
        {
            "difficulty": "easy",
            "question": "Which join returns ALL rows of the left table plus matching rows of the right table?",
            "options": {"A": "RIGHT JOIN", "B": "LEFT JOIN", "C": "INNER JOIN", "D": "CROSS JOIN"},
            "correct": "B",
            "explanation": "LEFT JOIN keeps left rows even without a match (fills NULLs).",
        },
        {
            "difficulty": "medium",
            "question": "Table A has 3 rows and Table B has 4 rows. A CROSS JOIN returns...",
            "options": {"A": "7 rows", "B": "12 rows", "C": "3 rows", "D": "4 rows"},
            "correct": "B",
            "explanation": "Cartesian product = 3 x 4 = 12 pairs.",
        },
        {
            "difficulty": "medium",
            "question": "In a LEFT JOIN, if a left row has no match in the right table, the result shows...",
            "options": {"A": "The row is dropped", "B": "NULL in the right table's columns",
                        "C": "An error", "D": "Zero instead of NULL"},
            "correct": "B",
            "explanation": "Missing matches appear as NULL values.",
        },
        {
            "difficulty": "hard",
            "question": "Which join can return rows even when ONE of the two tables is completely empty?",
            "options": {"A": "INNER JOIN", "B": "LEFT, RIGHT or FULL OUTER JOIN",
                        "C": "CROSS JOIN", "D": "None - all joins return nothing"},
            "correct": "B",
            "explanation": "Outer joins keep rows from one or both sides; INNER and CROSS return nothing.",
        },
        {
            "difficulty": "hard",
            "question": "For 'A INNER JOIN B ON A.x = B.x', rows where x is NULL are...",
            "options": {"A": "Included, because NULL equals NULL",
                        "B": "Excluded, because NULL never equals NULL in SQL",
                        "C": "Always causing an error", "D": "Counted twice"},
            "correct": "B",
            "explanation": "Any comparison with NULL is 'unknown', so INNER JOIN drops those rows.",
        },
    ],
    "Transactions": [
        {
            "difficulty": "easy",
            "question": "Which ACID property means 'all steps happen or none happen'?",
            "options": {"A": "Atomicity", "B": "Consistency", "C": "Isolation", "D": "Durability"},
            "correct": "A",
            "explanation": "Atomic = indivisible - the transaction cannot be split.",
        },
        {
            "difficulty": "easy",
            "question": "Which command makes a transaction's changes permanent?",
            "options": {"A": "COMMIT", "B": "ROLLBACK", "C": "SAVEPOINT", "D": "UNDO"},
            "correct": "A",
            "explanation": "COMMIT = save forever; ROLLBACK = cancel.",
        },
        {
            "difficulty": "medium",
            "question": "In ACID, the letter D stands for...",
            "options": {"A": "Data", "B": "Durability", "C": "Dependency", "D": "Distribution"},
            "correct": "B",
            "explanation": "Durability: committed data survives crashes and power cuts.",
        },
        {
            "difficulty": "medium",
            "question": "A transaction fails halfway through. Which command restores the old state?",
            "options": {"A": "COMMIT", "B": "ROLLBACK", "C": "GRANT", "D": "LOCK"},
            "correct": "B",
            "explanation": "ROLLBACK undoes all changes made so far in the transaction.",
        },
        {
            "difficulty": "hard",
            "question": "One transaction reads the same row twice and gets two different values because another transaction changed it in between. This problem is called...",
            "options": {"A": "Dirty read", "B": "Unrepeatable read", "C": "Phantom read", "D": "Lost update"},
            "correct": "B",
            "explanation": "Same query, different answers inside one transaction = unrepeatable read.",
        },
        {
            "difficulty": "hard",
            "question": "Reading data that another transaction wrote but has NOT committed yet is called...",
            "options": {"A": "Dirty read", "B": "Phantom read", "C": "Lost update", "D": "Deadlock"},
            "correct": "A",
            "explanation": "The data is 'dirty' because it may still be rolled back.",
        },
    ],
    "Indexing": [
        {
            "difficulty": "easy",
            "question": "The most common data structure used for database indexes is...",
            "options": {"A": "B+ tree", "B": "Stack", "C": "Queue", "D": "Array"},
            "correct": "A",
            "explanation": "B+ trees stay balanced and are designed for disk blocks.",
        },
        {
            "difficulty": "easy",
            "question": "Indexes mainly speed up...",
            "options": {"A": "SELECT (search) queries", "B": "Shutting down the database",
                        "C": "Creating users", "D": "Nothing at all"},
            "correct": "A",
            "explanation": "An index is a quick lookup path to the rows.",
        },
        {
            "difficulty": "medium",
            "question": "What is the cost of having too many indexes?",
            "options": {"A": "Reads become slow", "B": "INSERT/UPDATE become slower and storage increases",
                        "C": "Data gets deleted", "D": "Queries give wrong answers"},
            "correct": "B",
            "explanation": "Every index must also be updated on every write.",
        },
        {
            "difficulty": "medium",
            "question": "In a CLUSTERED index...",
            "options": {"A": "The table rows themselves are stored in index order",
                        "B": "The index is a completely separate copy",
                        "C": "Only one column can be indexed",
                        "D": "No pointers are used"},
            "correct": "A",
            "explanation": "Clustered = data order follows index order, like a dictionary.",
        },
        {
            "difficulty": "hard",
            "question": "How many clustered indexes can a table have?",
            "options": {"A": "Exactly one", "B": "Many", "C": "Zero only", "D": "Unlimited"},
            "correct": "A",
            "explanation": "Rows can be physically sorted only one way, so only one clustered index.",
        },
        {
            "difficulty": "hard",
            "question": "Why do databases prefer B+ trees over simple binary search trees for indexes?",
            "options": {"A": "Fewer, bigger nodes mean fewer disk reads, and linked leaves make range queries fast",
                        "B": "They use zero memory", "C": "They are easier to draw", "D": "They store images"},
            "correct": "A",
            "explanation": "Disk access is slow, so we want the tree as shallow as possible.",
        },
    ],
    "Keys": [
        {
            "difficulty": "easy",
            "question": "Which key uniquely identifies each row and can never be NULL?",
            "options": {"A": "Primary key", "B": "Foreign key", "C": "Alternate key", "D": "Super key"},
            "correct": "A",
            "explanation": "Primary key = UNIQUE + NOT NULL.",
        },
        {
            "difficulty": "easy",
            "question": "A column in one table that refers to the primary key of another table is a...",
            "options": {"A": "Candidate key", "B": "Foreign key", "C": "Composite key", "D": "Unique key"},
            "correct": "B",
            "explanation": "Foreign keys link tables and enforce referential integrity.",
        },
        {
            "difficulty": "medium",
            "question": "RollNo, Email and Aadhaar can each identify a student. The one we finally choose is the ______ and the others become ______.",
            "options": {"A": "Primary key / alternate keys", "B": "Foreign key / candidate keys",
                        "C": "Super key / primary keys", "D": "Composite key / foreign keys"},
            "correct": "A",
            "explanation": "The chosen candidate key is the primary key; the remaining ones are alternate keys.",
        },
        {
            "difficulty": "medium",
            "question": "A key made of TWO or more columns together is called a...",
            "options": {"A": "Composite key", "B": "Simple key", "C": "Weak key", "D": "Short key"},
            "correct": "A",
            "explanation": "Example: (StudentID, CourseID) together identify one enrollment row.",
        },
        {
            "difficulty": "hard",
            "question": "Which statement is TRUE?",
            "options": {"A": "Every candidate key is a super key", "B": "Every super key is a candidate key",
                        "C": "Super keys and candidate keys are unrelated", "D": "Only the primary key can be a super key"},
            "correct": "A",
            "explanation": "Candidate key = MINIMAL super key; super keys may contain extra columns.",
        },
        {
            "difficulty": "hard",
            "question": "The referential integrity rule says...",
            "options": {"A": "Every foreign key value must match an existing primary key value (or be NULL)",
                        "B": "Every column must be a number",
                        "C": "Tables must have the same number of rows",
                        "D": "Primary keys must change daily"},
            "correct": "A",
            "explanation": "This rule stops you from pointing to a row that does not exist.",
        },
    ],
    "Relational Algebra": [
        {
            "difficulty": "easy",
            "question": "Which operator selects ROWS that satisfy a condition?",
            "options": {"A": "Sigma (selection)", "B": "Pi (projection)", "C": "Join", "D": "Rename"},
            "correct": "A",
            "explanation": "Sigma = row filter, like SQL WHERE.",
        },
        {
            "difficulty": "easy",
            "question": "Which operator picks only some COLUMNS?",
            "options": {"A": "Sigma (selection)", "B": "Pi (projection)", "C": "Union", "D": "Difference"},
            "correct": "B",
            "explanation": "Pi = column chooser, like 'SELECT name, marks' in SQL.",
        },
        {
            "difficulty": "medium",
            "question": "In relational algebra, the JOIN operation is used to...",
            "options": {"A": "Combine two tables based on a common column", "B": "Rename a table",
                        "C": "Divide one table by another", "D": "Union two tables"},
            "correct": "A",
            "explanation": "Join combines matching rows of two tables, like SQL JOIN.",
        },
        {
            "difficulty": "medium",
            "question": "The set difference A - B contains...",
            "options": {"A": "Rows in A but not in B", "B": "Rows in B but not in A",
                        "C": "Rows in both A and B", "D": "All rows of A and B"},
            "correct": "A",
            "explanation": "A - B means 'A except B'.",
        },
        {
            "difficulty": "hard",
            "question": "A natural join is equivalent to...",
            "options": {"A": "Cartesian product, then selection on common columns, then removing duplicate columns",
                        "B": "Union of two tables", "C": "Projection of one table", "D": "Division of two tables"},
            "correct": "A",
            "explanation": "Natural join matches rows that have the same value in shared columns.",
        },
        {
            "difficulty": "hard",
            "question": "To answer 'students who enrolled in ALL courses', relational algebra uses...",
            "options": {"A": "Division", "B": "Selection", "C": "Rename", "D": "Intersection"},
            "correct": "A",
            "explanation": "Division handles queries with 'for all'.",
        },
    ],
    "Concurrency Control": [
        {
            "difficulty": "easy",
            "question": "Which lock allows many users to READ at the same time?",
            "options": {"A": "Shared lock", "B": "Exclusive lock", "C": "Deadlock", "D": "Save lock"},
            "correct": "A",
            "explanation": "Shared (S) lock = read-only, and many readers can hold it together.",
        },
        {
            "difficulty": "easy",
            "question": "Which lock is required to WRITE or update a row?",
            "options": {"A": "Shared lock", "B": "Exclusive lock", "C": "Read lock", "D": "Soft lock"},
            "correct": "B",
            "explanation": "Exclusive (X) lock = only one user, and nobody else can even read while it is held.",
        },
        {
            "difficulty": "medium",
            "question": "Transaction 1 holds a lock and waits for Transaction 2's lock, while Transaction 2 waits for Transaction 1's. This is...",
            "options": {"A": "A deadlock", "B": "A rollback", "C": "A commit", "D": "Serialization"},
            "correct": "A",
            "explanation": "Two users blocking each other forever - the DBMS must detect and break it.",
        },
        {
            "difficulty": "medium",
            "question": "The lost update problem happens when...",
            "options": {"A": "Two transactions update the same data and one change overwrites the other",
                        "B": "A file is deleted", "C": "A lock expires", "D": "A query is slow"},
            "correct": "A",
            "explanation": "Classic example: two simultaneous bookings of the same seat.",
        },
        {
            "difficulty": "hard",
            "question": "Two-Phase Locking (2PL) consists of which two phases?",
            "options": {"A": "Growing (only acquire locks) and shrinking (only release locks)",
                        "B": "Reading and writing", "C": "Opening and closing", "D": "Start and commit"},
            "correct": "A",
            "explanation": "Once you release a lock you can never take a new one - this guarantees serializability.",
        },
        {
            "difficulty": "hard",
            "question": "The correctness goal where a concurrent schedule must give the same result as some serial (one-by-one) order is called...",
            "options": {"A": "Serializability", "B": "Atomicity", "C": "Indexing", "D": "Hashing"},
            "correct": "A",
            "explanation": "Serializable = 'as if the transactions ran one after another'.",
        },
    ],
}

# ---------------------------------------------------------------
# DEMO USERS (passwords are hashed before storing - see seed_data.py)
# ---------------------------------------------------------------
USERS = [
    {"username": "student1", "password": "student123",
     "full_name": "Aarav (demo student)", "role": "student"},
    {"username": "student2", "password": "student123",
     "full_name": "Diya (demo student)", "role": "student"},
    {"username": "teacher1", "password": "teacher123",
     "full_name": "Prof. Rao (demo teacher)", "role": "teacher"},
]
