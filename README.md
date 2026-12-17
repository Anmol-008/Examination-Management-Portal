# Examination Management Portal

## 1. Project Overview

The **Examination Management Portal (EMP)** is a web-based application developed using Flask and SQLite to manage examination scheduling, slot booking, examiner assignments and student evaluations.

The application provides three types of users: Admin, Examiner and Student. Each user has access to features based on their role.

## 2. Technologies Used

- **Backend:** Python, Flask
- **Frontend:** HTML, Jinja2
- **Database:** SQLite
- **Authentication:** Werkzeug password hashing
- **Version Control:** Git and GitHub

## 3. User Roles and Features

### Admin

- View the Admin dashboard and overall statistics.
- Manage courses (add, edit, activate and deactivate).
- Manage examinations.
- Create and manage examination rubrics.
- View, approve and reject examiner registrations.
- Assign examinations to examiners.
- View registered students.
- View examination slots and student bookings.
- Reschedule slots and reassign examiners.

### Examiner

- Register and wait for Admin approval.
- Log in after approval.
- View assigned examinations.
- Create examination slots within the permitted period.
- Edit and delete slots subject to booking restrictions.
- View students booked in assigned slots.
- Evaluate students using examination rubrics.
- Submit marks and feedback.

### Student

- Register and log in.
- Browse and search active examinations.
- View available examination slots.
- Book and cancel examination slots within the permitted period.
- View booking history.
- View examination results and feedback.
- View profile information.

## 4. Database Design

The application uses SQLite and creates its database programmatically.

The database contains the following 11 tables:

1. `users`
2. `courses`
3. `examinations`
4. `rubrics`
5. `examiner_profiles`
6. `examiner_examinations`
7. `slots`
8. `bookings`
9. `booking_history`
10. `evaluations`
11. `evaluation_details`

Foreign keys are used to maintain relationships between tables. A unique partial index prevents a student from having multiple active bookings for the same examination.

## 5. Project Structure

```text
examination-management-portal/
│
├── app.py
├── init_db.py
├── create_admin.py
│
├── templates/
│   ├── login.html
│   ├── register_student.html
│   ├── register_examiner.html
│   ├── admin_dashboard.html
│   ├── examiner_dashboard.html
│   ├── student_dashboard.html
│   └── other HTML templates
│
├── requirements.txt
├── README.md
└── .gitignore
```

The database file `emp.db` is generated locally and is not included in the Git repository.

## 6. Installation and Setup

### Step 1: Clone the repository

```bash
git clone https://github.com/23f3000166/examination-management-portal.git
```

### Step 2: Navigate to the project directory

```bash
cd examination-management-portal
```

### Step 3: Create a virtual environment

```bash
python -m venv venv
```

### Step 4: Activate the virtual environment

For Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install dependencies

```bash
pip install -r requirements.txt
```

### Step 6: Initialize the database

```bash
python init_db.py
```

### Step 7: Create the Admin account

```bash
python create_admin.py
```

Follow the prompts to create the Admin account.

### Step 8: Run the application

```bash
python app.py
```

Open the application in your browser:

```text
http://127.0.0.1:5000/
```

## 7. Important Application Rules

- Admin accounts are created separately and cannot be registered through the user registration page.
- Examiners must receive Admin approval before accessing examiner features.
- Students can have only one active booking per examination.
- Booking is permitted only during the configured booking period.
- Examiners can create and modify slots only during the configured slot management period.
- Slot capacity is enforced during booking.
- Examiners can evaluate only students booked in their assigned slots.
- Booking history is maintained when students book, cancel or when Admin reschedules slots.

## 8. Security

- Passwords are stored using Werkzeug password hashing.
- Parameterized SQL queries are used for database operations.
- Role-based access checks restrict access to application features.
- SQLite foreign-key constraints maintain database relationships.

## 9. Version Control

The project is maintained using Git and hosted in a private GitHub repository.

Repository: https://github.com/23f3000166/examination-management-portal

---

**Project:** Examination Management Portal  
**Course:** Modern Application Development - I  
**Database:** SQLite  
**Framework:** Flask