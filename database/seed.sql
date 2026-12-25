-- Default categories only. No sample transactions. Safe to run repeatedly.
INSERT IGNORE INTO categories (name, type, is_default) VALUES
    ('Salary', 'income', TRUE),
    ('Freelancing', 'income', TRUE),
    ('Business', 'income', TRUE),
    ('Investments', 'income', TRUE),
    ('Other Income', 'income', TRUE),
    ('Food', 'expense', TRUE),
    ('Transportation', 'expense', TRUE),
    ('Shopping', 'expense', TRUE),
    ('Rent', 'expense', TRUE),
    ('Utilities', 'expense', TRUE),
    ('Healthcare', 'expense', TRUE),
    ('Education', 'expense', TRUE),
    ('Entertainment', 'expense', TRUE),
    ('Other Expenses', 'expense', TRUE);
