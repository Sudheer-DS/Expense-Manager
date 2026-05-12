-- Demo data for expense_manager
-- Users: Alice (heavy dataset), Bob (light dataset), Charlie (empty state)

USE expense_manager;

-- Insert sample users
INSERT INTO users (username, password) VALUES
('alice', 'password123'),   -- User 1
('bob', 'securepass'),      -- User 2
('charlie', 'charliepwd');  -- User 3 (no expenses)

-- Insert sample expenses for User 1 (30+ rows)
INSERT INTO expenses (expense_date, amount, category, notes, user_id) VALUES
('2026-04-01', 1200.00, 'Rent', 'April rent payment', 1),
('2026-04-02', 250.50, 'Groceries', 'Weekly grocery shopping', 1),
('2026-04-03', 75.00, 'Entertainment', 'Movie night', 1),
('2026-04-04', 60.00, 'Transport', 'Monthly bus pass', 1),
('2026-04-05', 300.00, 'Utilities', 'Electricity bill', 1),
('2026-04-06', 150.00, 'Dining', 'Dinner with friends', 1),
('2026-04-07', 45.00, 'Groceries', 'Fresh produce', 1),
('2026-04-08', 90.00, 'Entertainment', 'Concert ticket', 1),
('2026-04-09', 200.00, 'Shopping', 'Clothes purchase', 1),
('2026-04-10', 50.00, 'Transport', 'Taxi fare', 1),
('2026-04-11', 25.00, 'Groceries', 'Snacks', 1),
('2026-04-12', 400.00, 'Utilities', 'Water + Gas bill', 1),
('2026-04-13', 100.00, 'Dining', 'Lunch outing', 1),
('2026-04-14', 80.00, 'Entertainment', 'Streaming subscription', 1),
('2026-04-15', 500.00, 'Shopping', 'Electronics', 1),
('2026-04-16', 60.00, 'Transport', 'Train ticket', 1),
('2026-04-17', 35.00, 'Groceries', 'Weekly essentials', 1),
('2026-04-18', 250.00, 'Dining', 'Family dinner', 1),
('2026-04-19', 120.00, 'Entertainment', 'Sports event', 1),
('2026-04-20', 75.00, 'Shopping', 'Books', 1),
('2026-04-21', 40.00, 'Transport', 'Fuel', 1),
('2026-04-22', 90.00, 'Groceries', 'Weekly shopping', 1),
('2026-04-23', 300.00, 'Utilities', 'Internet bill', 1),
('2026-04-24', 60.00, 'Dining', 'Cafe visit', 1),
('2026-04-25', 100.00, 'Entertainment', 'Arcade games', 1),
('2026-04-26', 200.00, 'Shopping', 'Shoes', 1),
('2026-04-27', 45.00, 'Transport', 'Bus tickets', 1),
('2026-04-28', 30.00, 'Groceries', 'Snacks + drinks', 1),
('2026-04-29', 150.00, 'Dining', 'Weekend dinner', 1),
('2026-04-30', 500.00, 'Rent', 'Advance payment', 1);

-- Insert sample expenses for User 2 (5 rows)
INSERT INTO expenses (expense_date, amount, category, notes, user_id) VALUES
('2026-04-01', 800.00, 'Rent', 'April rent', 2),
('2026-04-03', 120.00, 'Groceries', 'Weekly shopping', 2),
('2026-04-05', 60.00, 'Transport', 'Bus pass', 2),
('2026-04-07', 90.00, 'Dining', 'Dinner out', 2),
('2026-04-09', 150.00, 'Utilities', 'Electricity bill', 2);

-- User 3 has no expenses to demonstrate empty dashboard state
