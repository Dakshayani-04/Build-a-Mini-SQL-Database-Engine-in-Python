# Mini SQL Database Engine

Simple in-memory SQL engine to run SELECT, WHERE (single condition), and COUNT() over CSV files.
Run:
    python cli.py

Example queries:
    SELECT * FROM people;
    SELECT name, country FROM people WHERE age > 30;
    SELECT COUNT(*) FROM people WHERE country = 'USA';
