CREATE DATABASE IF NOT EXISTS exam_portal;
USE exam_portal;

CREATE TABLE students (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usn VARCHAR(20) UNIQUE,
    name VARCHAR(100),
    password VARCHAR(100)
);

CREATE TABLE questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    paper VARCHAR(50),
    question TEXT,
    option_a TEXT,
    option_b TEXT,
    option_c TEXT,
    option_d TEXT,
    answer CHAR(1)
);

CREATE TABLE exam_slots (
    id INT AUTO_INCREMENT PRIMARY KEY,
    paper VARCHAR(50),
    exam_date DATE,
    start_time TIME,
    end_time TIME
);

CREATE TABLE exam_progress (
    student_usn VARCHAR(20),
    paper VARCHAR(50),
    answers TEXT,
    current_q INT,
    PRIMARY KEY (student_usn, paper)
);

INSERT INTO students (usn, name, password)
VALUES ('USN001', 'Test User', '123');

INSERT INTO exam_slots (paper, exam_date, start_time, end_time)
VALUES ('paper_A', CURDATE(), '00:00:00', '23:59:59');
