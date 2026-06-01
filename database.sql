CREATE DATABASE IF NOT EXISTS library_management;
USE library_management;

-- Drop tables in correct dependency order
DROP TABLE IF EXISTS borrowed_books;
DROP TABLE IF EXISTS students;
DROP TABLE IF EXISTS books;
DROP TABLE IF EXISTS admins;

-- Admin/Login table
CREATE TABLE admins (
    id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(50) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL
);

-- Default admin: username=admin, password=admin123
INSERT INTO admins (username, password) VALUES ('admin', 'admin123');

-- Books table
CREATE TABLE books (
    id INT PRIMARY KEY AUTO_INCREMENT,
    book_name VARCHAR(100) NOT NULL,
    author VARCHAR(100),
    category VARCHAR(50),
    quantity INT DEFAULT 1,
    available INT DEFAULT 1,
    status VARCHAR(20) DEFAULT 'Available'
);

-- Students table
CREATE TABLE students (
    id INT PRIMARY KEY AUTO_INCREMENT,
    student_name VARCHAR(100) NOT NULL,
    email VARCHAR(100),
    phone VARCHAR(20),
    department VARCHAR(50)
);

-- Borrowed books table (links books + students)
CREATE TABLE borrowed_books (
    id INT PRIMARY KEY AUTO_INCREMENT,
    book_id INT NOT NULL,
    student_id INT NOT NULL,
    borrow_date DATE NOT NULL DEFAULT (CURDATE()),
    due_date DATE NOT NULL,
    return_date DATE DEFAULT NULL,
    status VARCHAR(20) DEFAULT 'Borrowed',
    FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
    FOREIGN KEY (student_id) REFERENCES students(id) ON DELETE CASCADE
);

-- Sample data
INSERT INTO books (book_name, author, category, quantity, available, status) VALUES
('The Great Gatsby', 'F. Scott Fitzgerald', 'Fiction', 3, 3, 'Available'),
('To Kill a Mockingbird', 'Harper Lee', 'Fiction', 2, 2, 'Available'),
('1984', 'George Orwell', 'Dystopian', 4, 4, 'Available'),
('Clean Code', 'Robert C. Martin', 'Technology', 2, 2, 'Available'),
('The Alchemist', 'Paulo Coelho', 'Fiction', 3, 3, 'Available'),
('Introduction to Algorithms', 'Cormen et al.', 'Technology', 2, 2, 'Available'),
('Sapiens', 'Yuval Noah Harari', 'Non-Fiction', 2, 2, 'Available'),
('Atomic Habits', 'James Clear', 'Self-Help', 3, 3, 'Available');

INSERT INTO students (student_name, email, phone, department) VALUES
('Arjun Sharma', 'arjun@example.com', '9876543210', 'Computer Science'),
('Priya Nair', 'priya@example.com', '9876543211', 'Electronics'),
('Rahul Verma', 'rahul@example.com', '9876543212', 'Mechanical'),
('Sneha Iyer', 'sneha@example.com', '9876543213', 'Civil');
