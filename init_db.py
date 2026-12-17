import sqlite3
from app import DATABASE

def create_tables():
    connection = sqlite3.connect(DATABASE)
    connection.execute("PRAGMA foreign_keys = ON")
    cursor = connection.cursor()

    # users table
    cursor.execute("""CREATE TABLE IF NOT EXISTS users  (user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,  email TEXT UNIQUE NOT NULL,  password TEXT NOT NULL,  role TEXT NOT NULL,
     is_active INTEGER DEFAULT 1)""")

    # courses table
    cursor.execute("""CREATE TABLE IF NOT EXISTS courses  (course_id INTEGER PRIMARY KEY AUTOINCREMENT,
     course_code TEXT UNIQUE NOT NULL, course_name TEXT NOT NULL,  description TEXT, is_active INTEGER DEFAULT 1)""")

    # examinations table
    cursor.execute("""CREATE TABLE IF NOT EXISTS examinations  (examination_id INTEGER PRIMARY KEY AUTOINCREMENT,
     course_id INTEGER NOT NULL, exam_name TEXT NOT NULL, exam_type TEXT NOT NULL,  description TEXT,
    duration INTEGER NOT NULL, max_marks INTEGER NOT NULL, slot_creation_start TEXT, slot_creation_end TEXT,
    booking_start TEXT, booking_end TEXT, status TEXT DEFAULT 'Active',
    FOREIGN KEY (course_id) REFERENCES courses(course_id))""")

    # rubrics table
    cursor.execute("""CREATE TABLE IF NOT EXISTS rubrics  (rubric_id INTEGER PRIMARY KEY AUTOINCREMENT,
    examination_id INTEGER NOT NULL,  criteria_name TEXT NOT NULL,  description TEXT, max_marks INTEGER NOT NULL,
     weightage REAL DEFAULT 0, 
    FOREIGN KEY (examination_id) REFERENCES examinations(examination_id))""")

    # examiner profiles table
    cursor.execute("""CREATE TABLE IF NOT EXISTS examiner_profiles (user_id INTEGER PRIMARY KEY, phone TEXT,
     department TEXT, qualification TEXT, approval_status TEXT DEFAULT 'Pending',
    FOREIGN KEY (user_id) REFERENCES users(user_id))""")
    
    
    # examiner exam assignment table

    cursor.execute("""CREATE TABLE IF NOT EXISTS examiner_examinations 
    (assignment_id INTEGER PRIMARY KEY AUTOINCREMENT, examiner_id INTEGER NOT NULL,examination_id INTEGER NOT NULL,
     assigned_at TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE (examiner_id, examination_id),
    FOREIGN KEY (examiner_id) REFERENCES examiner_profiles(user_id),
    FOREIGN KEY (examination_id) REFERENCES examinations(examination_id))""")


    # exam slots 
    cursor.execute("""CREATE TABLE IF NOT EXISTS slots (slot_id INTEGER PRIMARY KEY AUTOINCREMENT,
     examination_id INTEGER NOT NULL, examiner_id INTEGER NOT NULL, slot_date TEXT NOT NULL,
    start_time TEXT NOT NULL, end_time TEXT NOT NULL, capacity INTEGER NOT NULL CHECK (capacity > 0),
    status TEXT DEFAULT 'Open',
     FOREIGN KEY (examination_id) REFERENCES examinations(examination_id),
     FOREIGN KEY (examiner_id) REFERENCES examiner_profiles(user_id),
     UNIQUE (examination_id, examiner_id, slot_date, start_time, end_time))""")

    # student bookings
    cursor.execute("""CREATE TABLE IF NOT EXISTS bookings (booking_id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_id INTEGER NOT NULL, examination_id INTEGER NOT NULL, slot_id INTEGER NOT NULL,
    booking_date TEXT DEFAULT CURRENT_TIMESTAMP, status TEXT DEFAULT 'Booked',
     FOREIGN KEY (student_id) REFERENCES users(user_id),
    FOREIGN KEY (examination_id) REFERENCES examinations(examination_id),
    FOREIGN KEY (slot_id) REFERENCES slots(slot_id))""")

    
    cursor.execute("""CREATE UNIQUE INDEX IF NOT EXISTS unique_active_student_exam
            ON bookings(student_id, examination_id) WHERE status = 'Booked'""")


    # booking history 
    cursor.execute("""CREATE TABLE IF NOT EXISTS booking_history (history_id INTEGER PRIMARY KEY AUTOINCREMENT,
     booking_id INTEGER NOT NULL, previous_slot_id INTEGER,  new_slot_id INTEGER, action TEXT NOT NULL,
    changed_by INTEGER NOT NULL, changed_at TEXT DEFAULT CURRENT_TIMESTAMP, remarks TEXT,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY (previous_slot_id) REFERENCES slots(slot_id),
    FOREIGN KEY (new_slot_id) REFERENCES slots(slot_id),
    FOREIGN KEY (changed_by) REFERENCES users(user_id))""")

    # evaluations
    cursor.execute("""CREATE TABLE IF NOT EXISTS evaluations (evaluation_id INTEGER PRIMARY KEY AUTOINCREMENT,
    booking_id INTEGER UNIQUE NOT NULL, examiner_id INTEGER NOT NULL, total_marks REAL DEFAULT 0,
    remarks TEXT, status TEXT DEFAULT 'Draft', evaluated_at TEXT DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (booking_id) REFERENCES bookings(booking_id),
    FOREIGN KEY (examiner_id) REFERENCES examiner_profiles(user_id))""")


    # individual evaluation 
    cursor.execute("""CREATE TABLE IF NOT EXISTS evaluation_details (detail_id INTEGER PRIMARY KEY AUTOINCREMENT,
     evaluation_id INTEGER NOT NULL, rubric_id INTEGER NOT NULL,marks_awarded REAL NOT NULL CHECK (marks_awarded >= 0),
    remarks TEXT, UNIQUE (evaluation_id, rubric_id),
    FOREIGN KEY (evaluation_id) REFERENCES evaluations(evaluation_id),
    FOREIGN KEY (rubric_id) REFERENCES rubrics(rubric_id))""")

    connection.commit()
    connection.close()

    print("All 11 database tables created successfully")

if __name__ == "__main__":
    create_tables()