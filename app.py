from flask import Flask, render_template, request, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import sqlite3
import os

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY", "emp-development-secret-key-change-later")


# Database
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATABASE = os.path.join(BASE_DIR, "emp.db")


def get_db_connection():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection



@app.route("/register/student", methods=["GET", "POST"])
def register_student():
    message = ""

    # Student registration page
    
    if request.method == "POST":

        name = request.form.get("name").strip()
        email = request.form.get("email").strip().lower()
        password = request.form.get("password")

        if not name or not email or not password:
            message = "All fields are required"

        elif len(password) < 8:
            message = "Password must contain at least 8 characters"

        else:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute( "SELECT user_id FROM users WHERE email = ?", (email,) )

            existing_user = cursor.fetchone()

            if existing_user:
                message = "Email already registered"

            else:
                hashed_password = generate_password_hash(password)

                cursor.execute(""" INSERT INTO users (name, email, password, role, is_active) VALUES 
                (?, ?, ?, ?, ?)""", (name, email, hashed_password, "Student", 1 ))

                connection.commit()
                message = "Student registered successfully!"

            connection.close()

    return render_template("register_student.html", message=message )




@app.route("/register/examiner", methods=["GET", "POST"])
def register_examiner():
    # Examiner registration page

    message = ""

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        phone = request.form.get("phone", "").strip()
        department = request.form.get("department", "").strip()
        qualification = request.form.get("qualification", "").strip()

        if not all([name, email, password, phone, department, qualification]):
            message = "All fields are required"

        elif len(password) < 8:
            message = "Password must  contain at least 8 characters "

        else:
            connection = get_db_connection()
            cursor = connection.cursor()

            cursor.execute( "SELECT user_id FROM users WHERE email = ?", (email,) )

            existing_user = cursor.fetchone()

            if existing_user:
                message = "Email already registered "

            else:
                hashed_password = generate_password_hash(password)

                try:
                    cursor.execute("""INSERT INTO users (name, email, password, role, is_active) VALUES
                       (?, ?, ?, ?, ?)""", (name, email, hashed_password, "Examiner", 1 ))

                    examiner_id = cursor.lastrowid

                    cursor.execute(""" INSERT INTO examiner_profiles (user_id, phone, department, qualification,
                    approval_status) VALUES (?, ?, ?, ?, ?)""",   (examiner_id, phone, department, qualification,
                      "Pending" ))

                    connection.commit()
                    message = "Registration successful. Wait for Admin approval."

                except sqlite3.Error:
                    connection.rollback()
                    message = "Registration failed. Please try again."

            connection.close()

    return render_template("register_examiner.html", message=message)




@app.route("/", methods=["GET", "POST"])
def login():
    message = ""

    # Login
   
    if request.method == "POST":

        session.clear()               

        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""SELECT * FROM users WHERE email = ?""", (email,) )

        user = cursor.fetchone()


        if user is None:
            message = "Invalid email or password "

        elif not check_password_hash(user["password"], password):
            message = "Invalid email or password "

        elif user["is_active"] != 1:
            message = "Your account is inactive."

        elif user["role"] == "Examiner":

            cursor.execute("""SELECT approval_status FROM examiner_profiles WHERE user_id = ? """, 
              (user["user_id"],))

            examiner = cursor.fetchone()

            if examiner is None or examiner["approval_status"] != "Approved":
                message = "Your account is awaiting Admin approval "

            else:
                session.clear()
                session["user_id"] = user["user_id"]
                session["name"] = user["name"]
                session["role"] = user["role"]

        else:
            session.clear()
            session["user_id"] = user["user_id"]
            session["name"] = user["name"]
            session["role"] = user["role"]

        connection.close()

        if session.get("user_id"):
            return redirect(url_for("dashboard"))

    return render_template("login.html", message=message)




@app.route("/dashboard")
def dashboard():

    # dashboard 
    # checking whether user is logged in

    if "user_id" not in session:
        return redirect(url_for("login"))

    role = session.get("role")
    name = session.get("name")

    # admin dashboard

    if role == "Admin":

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""SELECT COUNT(*) FROM users WHERE role = 'Student' """)
        total_students = cursor.fetchone()[0]


        cursor.execute(""" SELECT COUNT(*) FROM users WHERE role = 'Examiner' """)
        
        total_examiners = cursor.fetchone()[0]

        
        cursor.execute(""" SELECT COUNT(*) FROM courses""")
        total_courses = cursor.fetchone()[0]

        
        cursor.execute("""SELECT COUNT(*) FROM examinations""")
        
        total_examinations = cursor.fetchone()[0]

        connection.close()

        return render_template("admin_dashboard.html", name=name, total_students=total_students,
        total_examiners=total_examiners, total_courses=total_courses,total_examinations=total_examinations)


    # student dashboard

    elif role == "Student":
        return render_template("student_dashboard.html", name=name )

    # examiner dashboard

    elif role == "Examiner":

        connection = get_db_connection()
        cursor = connection.cursor()

        cursor.execute("""SELECT approval_status FROM examiner_profiles WHERE user_id = ?""", 
        (session["user_id"],))

        examiner = cursor.fetchone()
        connection.close()

        if examiner is None or examiner["approval_status"] != "Approved":
            session.clear()
            return redirect(url_for("login"))

        return render_template("examiner_dashboard.html", name=name)

    session.clear()
    return redirect(url_for("login"))



# Student
@app.route("/student/examinations")
def student_examinations():

    if "user_id" not in session or session.get("role") != "Student":
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()

    connection = get_db_connection()
    cursor = connection.cursor()

    if search:
        cursor.execute("""SELECT e.*, c.course_code, c.course_name FROM examinations e JOIN 
        courses c ON e.course_id = c.course_id  WHERE e.status = 'Active' AND c.is_active = 1
         AND (  e.exam_name LIKE ?  OR e.exam_type LIKE ?  OR c.course_code LIKE ?
        OR c.course_name LIKE ? ) ORDER BY e.examination_id DESC""", 
        (f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"))

    else:
        cursor.execute(""" SELECT e.*, c.course_code, c.course_name FROM examinations e JOIN courses c
        ON e.course_id = c.course_id  WHERE e.status = 'Active' AND c.is_active = 1
         ORDER BY e.examination_id DESC""")

    examinations = cursor.fetchall()

    connection.close()

    return render_template( "student_examinations.html", examinations=examinations, search=search )




@app.route("/student/examinations/<int:examination_id>/slots")
def student_slots(examination_id):
    
    # student view available exam slots 

    if "user_id" not in session or session.get("role") != "Student":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(""" SELECT e.examination_id, e.exam_name, e.booking_start, e.booking_end, e.status
      FROM examinations e WHERE e.examination_id = ? AND e.status = 'Active' """, (examination_id,))

    exam = cursor.fetchone()

    if exam is None:
        connection.close()
        return "Examination not found!", 404

    cursor.execute(""" SELECT s.*, u.name AS examiner_name, COUNT(CASE WHEN b.status = 'Booked' THEN 1 END)
        AS booked_count  FROM slots s JOIN users u ON s.examiner_id = u.user_id LEFT JOIN bookings b
         ON s.slot_id = b.slot_id  WHERE s.examination_id = ? AND s.status = 'Open' 
          GROUP BY s.slot_id HAVING booked_count < s.capacity  ORDER BY s.slot_date, s.start_time""", 
        (examination_id,))

    slots = cursor.fetchall()

    cursor.execute(""" SELECT booking_id FROM bookings WHERE student_id = ? AND examination_id = ?
        AND status = 'Booked' """, (session["user_id"], examination_id))

    existing_booking = cursor.fetchone()

    connection.close()

    return render_template( "student_slots.html",  exam=exam,  slots=slots,  existing_booking=existing_booking )




@app.route("/student/book/<int:slot_id>", methods=["POST"])
def book_slot(slot_id):

    # student book a slot

    if "user_id" not in session or session.get("role") != "Student":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(""" SELECT s.*, e.booking_start, e.booking_end, e.status AS exam_status, e.examination_id
        FROM slots s JOIN examinations e ON s.examination_id = e.examination_id
         WHERE s.slot_id = ?""", (slot_id,))

        slot = cursor.fetchone()

        if slot is None or slot["exam_status"] != "Active":
            connection.rollback()
            connection.close()
            return "Slot or examination not found ", 404

        now = datetime.now()

        booking_start = datetime.fromisoformat(slot["booking_start"])
        booking_end = datetime.fromisoformat(slot["booking_end"])

        if not booking_start <= now <= booking_end:
            connection.rollback()
            connection.close()
            return "Student booking period is closed ", 400

        cursor.execute(""" SELECT booking_id FROM bookings  WHERE student_id = ? AND examination_id = ?
         AND status = 'Booked' """, (session["user_id"], slot["examination_id"]))

        if cursor.fetchone():
            connection.rollback()
            connection.close()
            return "You already have a booking for this examination ", 400

        cursor.execute(""" SELECT COUNT(*) AS total FROM bookings WHERE slot_id = ?
         AND status = 'Booked'  """, (slot_id,))

        booked_count = cursor.fetchone()["total"]

        if booked_count >= slot["capacity"] or slot["status"] == "Full":
            connection.rollback()
            connection.close()
            return "This slot is already full ", 400

        cursor.execute(""" INSERT INTO bookings (student_id, examination_id, slot_id, booking_date, status)
         VALUES (?, ?, ?, ?, 'Booked') """, ( session["user_id"],  slot["examination_id"],
         slot_id,  now.isoformat(timespec="seconds") ))

        booking_id = cursor.lastrowid

        cursor.execute(""" INSERT INTO booking_history  (booking_id, previous_slot_id, new_slot_id,
        action, changed_by, changed_at, remarks)  VALUES (?, NULL, ?, 'Booked', ?, ?, ?)""", 
        (booking_id,  slot_id,  session["user_id"],  now.isoformat(timespec="seconds"),
            "Student booked examination slot" ))


        cursor.execute("""  UPDATE slots  SET status = 
        CASE
        WHEN capacity <= ( SELECT COUNT(*) FROM bookings  WHERE slot_id = ? AND status = 'Booked')
         THEN 'Full'
          ELSE 'Open'
         END
        WHERE slot_id = ? """, (slot_id, slot_id))

        connection.commit()

        return redirect(url_for( "student_slots", examination_id=slot["examination_id"] ))

    except sqlite3.IntegrityError:
        connection.rollback()
        return "Booking could not be completed. You may already have a booking ", 400

    finally:
        connection.close()





@app.route("/student/cancel/<int:booking_id>", methods=["POST"])
def cancel_booking(booking_id):
    
    # student cancel booking

    if "user_id" not in session or session.get("role") != "Student":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute("BEGIN IMMEDIATE")

        cursor.execute(""" SELECT b.*, e.booking_start, e.booking_end FROM bookings b  
         JOIN examinations e ON b.examination_id = e.examination_id
        WHERE b.booking_id = ? AND b.student_id = ? AND b.status = 'Booked'""", (booking_id, session["user_id"]))

        booking = cursor.fetchone()

        if booking is None:
            connection.rollback()
            return "Active booking not found", 404

        cursor.execute(""" SELECT evaluation_id FROM evaluations WHERE booking_id = ? """, (booking_id,))

        if cursor.fetchone():
            connection.rollback()
            return 'Cannot cancel an evaluated booking', 400

        now = datetime.now()

        booking_start = datetime.fromisoformat(booking["booking_start"])
        booking_end = datetime.fromisoformat(booking["booking_end"])

        if not booking_start <= now <= booking_end:
            connection.rollback()
            return "Booking cancellation period is closed ", 400

    
        cursor.execute("""  UPDATE bookings  SET status = 'Cancelled' WHERE booking_id = ? """, (booking_id,))

        
        cursor.execute(""" INSERT INTO booking_history (booking_id, previous_slot_id, new_slot_id,
        action, changed_by, changed_at, remarks) VALUES (?, ?, NULL, 'Cancelled', ?, ?, ?)""", 
         (booking_id, booking["slot_id"], session["user_id"], now.isoformat(timespec="seconds"),
         "Student cancelled the booking"))

        
        cursor.execute(""" UPDATE slots  SET status = 'Open'  WHERE slot_id = ? """, (booking["slot_id"],))

        connection.commit()

        return redirect(url_for("student_booking_history"))

    except sqlite3.Error:
        connection.rollback()
        return "Unable to cancel booking. Please try again.", 400

    finally:
        connection.close()




@app.route("/student/booking-history")
def student_booking_history():
    # student booking history

    if "user_id" not in session or session.get("role") != "Student":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(""" SELECT b.booking_id, b.booking_date, b.status,  e.exam_name, c.course_code, 
     s.slot_date, s.start_time, s.end_time FROM bookings b
    JOIN examinations e  ON b.examination_id = e.examination_id
    JOIN courses c ON e.course_id = c.course_id
     JOIN slots s   ON b.slot_id = s.slot_id
      WHERE b.student_id = ? ORDER BY b.booking_id DESC """, (session["user_id"],))

    bookings = cursor.fetchall()

    connection.close()

    return render_template( "student_booking_history.html", bookings=bookings)





@app.route("/student/results")
def student_results():

    # student view result and feedback

    if "user_id" not in session or session.get("role") != "Student":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()


    cursor.execute(""" SELECT ev.evaluation_id, ev.total_marks, ev.remarks,ev.status, ev.evaluated_at,
     e.exam_name, e.max_marks, c.course_code, c.course_name FROM evaluations ev
     JOIN bookings b ON ev.booking_id = b.booking_id
    JOIN examinations e ON b.examination_id = e.examination_id JOIN courses c ON e.course_id = c.course_id
    WHERE b.student_id = ?  AND ev.status = 'Completed' ORDER BY ev.evaluated_at DESC""", (session["user_id"],))

    evaluations = cursor.fetchall()

    results = []

    
    for evaluation in evaluations:

        cursor.execute("""SELECT r.criteria_name, r.max_marks, ed.marks_awarded, ed.remarks
        FROM evaluation_details ed JOIN rubrics r ON ed.rubric_id = r.rubric_id WHERE ed.evaluation_id = ?
         ORDER BY r.rubric_id """, (evaluation["evaluation_id"],))

        details = cursor.fetchall()

        results.append({ "evaluation": evaluation, "details": details })

    connection.close()

    return render_template("student_results.html", results=results)




@app.route("/student/profile")
def student_profile():

    # student view profile

    if "user_id" not in session or session.get("role") != "Student":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(""" SELECT user_id, name, email, role, is_active  FROM users
     WHERE user_id = ? AND role = 'Student'""", (session["user_id"],))

    student = cursor.fetchone()

    connection.close()

    if student is None:
        session.clear()
        return redirect(url_for("login"))

    return render_template( "student_profile.html",  student=student)


@app.route("/logout")
def logout():
    # logout 

    session.clear()

    return redirect(url_for("login"))



# Admin

@app.route("/admin/examiners", methods=["GET", "POST"])
def manage_examiners():
    # admin manage examiners
    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":
        examiner_id = request.form.get("examiner_id")
        action = request.form.get("action")

        if action == "approve":
            cursor.execute(""" UPDATE examiner_profiles SET approval_status = 'Approved' WHERE user_id = ?
            """, (examiner_id,))

            cursor.execute("""UPDATE users   SET is_active = 1 WHERE user_id = ? AND role = 'Examiner'""",
             (examiner_id,))

            message = "Examiner approved successfully."

        elif action == "reject":
            cursor.execute(""" UPDATE examiner_profiles SET approval_status = 'Rejected' WHERE user_id = ?
            """, (examiner_id,))

            cursor.execute("""UPDATE users SET is_active = 0 WHERE user_id = ? AND role = 'Examiner' """,
            (examiner_id,))

            message = "Examiner rejected successfully."

        else:
            connection.close()
            return "Invalid action", 400

        connection.commit()
        connection.close()

        return redirect(url_for("manage_examiners"))

    cursor.execute(""" SELECT u.user_id, u.name, u.email,  u.is_active,ep.phone,ep.department, ep.qualification,
     ep.approval_status FROM users u JOIN examiner_profiles ep ON u.user_id = ep.user_id
    WHERE u.role = 'Examiner' ORDER BY  CASE ep.approval_status WHEN 'Pending' THEN 1
     WHEN 'Approved' THEN 2 WHEN 'Rejected' THEN 3 ELSE 4 END, u.name""")

    examiners = cursor.fetchall()
    connection.close()

    return render_template( "manage_examiners.html", examiners=examiners)
 



@app.route("/admin/courses", methods=["GET", "POST"])
def manage_courses():
    
    # admin course management

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    message = ""

    connection = get_db_connection()
    cursor = connection.cursor()

    if request.method == "POST":

        action = request.form.get("action")
        course_id = request.form.get("course_id")

        try:
            if action == "add":

                course_code = request.form.get("course_code", "").strip().upper()
                course_name = request.form.get("course_name", "").strip()
                description = request.form.get("description", "").strip()

                if not course_code or not course_name:
                    message = "Course code and name are required"
                else:
                    cursor.execute("""INSERT INTO courses (course_code, course_name, description)
                    VALUES (?, ?, ?)""", (course_code, course_name, description))

                    connection.commit()
                    message = "Course added successfully!"

            elif action == "edit":

                course_code = request.form.get("course_code", "").strip().upper()
                course_name = request.form.get("course_name", "").strip()
                description = request.form.get("description", "").strip()

                if not course_code or not course_name:
                    message = "Course code and name are required "
                else:
                    cursor.execute("""UPDATE courses SET course_code = ?, course_name = ?, description = ?
                    WHERE course_id = ?""", (course_code, course_name, description, course_id))

                    connection.commit()
                    message = "Course updated successfully"

            elif action == "toggle":

                cursor.execute("""UPDATE courses SET is_active =  CASE
                 WHEN is_active = 1 THEN 0
                 ELSE 1
                END
                WHERE course_id = ?""", (course_id,))

                connection.commit()
                message = "Course status updated successfully!"

        except sqlite3.IntegrityError:
            connection.rollback()
            message = "Course code already exists"

    cursor.execute("SELECT * FROM courses ORDER BY course_id DESC")
    courses = cursor.fetchall()

    connection.close()

    return render_template("manage_courses.html", courses=courses, message=message)





@app.route("/admin/examinations", methods=["GET", "POST"])
def manage_examinations():
    
    # admin exms 

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    message = ""

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            course_id = request.form.get("course_id")
            exam_name = request.form.get("exam_name", "").strip()
            exam_type = request.form.get("exam_type", "").strip()
            description = request.form.get("description", "").strip()
            duration = request.form.get("duration")
            max_marks = request.form.get("max_marks")
            slot_start = request.form.get("slot_creation_start")
            slot_end = request.form.get("slot_creation_end")
            booking_start = request.form.get("booking_start")
            booking_end = request.form.get("booking_end")

            if not all([course_id, exam_name, exam_type, duration, max_marks, slot_start, slot_end,
                        booking_start, booking_end]):
                message = "Please fill all required fields"
            elif slot_start >= slot_end or booking_start >= booking_end:
                message = "End date must be after start date"
            else:
                cursor.execute("""SELECT course_id FROM courses WHERE course_id = ? AND is_active = 1""",
                  (course_id,))

                if cursor.fetchone() is None:
                    message = "Please select an active course"
                else:
                    cursor.execute("""INSERT INTO examinations (course_id, exam_name, exam_type, description,
                         duration, max_marks, slot_creation_start,slot_creation_end, booking_start, booking_end)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""", (
                        course_id, exam_name, exam_type, description,duration, max_marks, slot_start, slot_end,
                        booking_start, booking_end ) )

                    connection.commit()
                    message = "Examination added successfully!"

        elif action == "toggle":
            examination_id = request.form.get("examination_id")

            cursor.execute(""" UPDATE examinations SET status = CASE
             WHEN status = 'Active' THEN 'Inactive'
             ELSE 'Active'
            END
            WHERE examination_id = ?""", (examination_id,))

            connection.commit()
            message = "Examination status updated!"

    cursor.execute("""SELECT * FROM courses WHERE is_active = 1 ORDER BY course_code""")
    courses = cursor.fetchall()

    cursor.execute("""SELECT e.*, c.course_code FROM examinations e JOIN courses c ON e.course_id = c.course_id
    ORDER BY e.examination_id DESC""")
    examinations = cursor.fetchall()

    connection.close()

    return render_template("manage_examinations.html", courses=courses, examinations=examinations,
    message=message)




@app.route("/admin/examinations/<int:examination_id>/edit",methods=["GET", "POST"])
def edit_examination(examination_id):

        # admin exam edit

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""SELECT * FROM examinations WHERE examination_id = ?""", (examination_id,))
    exam = cursor.fetchone()

    if exam is None:
        connection.close()
        return redirect(url_for("manage_examinations"))

    if request.method == "POST":
        course_id = request.form.get("course_id")
        exam_name = request.form.get("exam_name", "").strip()
        exam_type = request.form.get("exam_type", "").strip()
        description = request.form.get("description", "").strip()
        duration = request.form.get("duration")
        max_marks = request.form.get("max_marks")
        slot_start = request.form.get("slot_creation_start")
        slot_end = request.form.get("slot_creation_end")
        booking_start = request.form.get("booking_start")
        booking_end = request.form.get("booking_end")

        if not all([course_id, exam_name, exam_type, duration, max_marks, slot_start, slot_end,
         booking_start, booking_end]):
            message = "Please fill all required fields "
        elif slot_start >= slot_end or booking_start >= booking_end:
            message = "End date must be after start date!"
        else:
            cursor.execute("""UPDATE examinations SET course_id = ?, exam_name = ?, exam_type = ?,
            description = ?, duration = ?, max_marks = ?, slot_creation_start = ?, slot_creation_end = ?,
            booking_start = ?, booking_end = ? WHERE examination_id = ? """, 
              (course_id, exam_name, exam_type, description,duration, max_marks, slot_start, slot_end,
                booking_start, booking_end, examination_id ))

            connection.commit()
            connection.close()
            return redirect(url_for("manage_examinations"))

    cursor.execute("""SELECT * FROM courses WHERE is_active = 1 OR course_id = ?""", (exam["course_id"],))
    courses = cursor.fetchall()

    connection.close()

    return render_template("edit_examination.html", exam=exam, courses=courses, 
    message=message if request.method == "POST" else "")





@app.route("/admin/rubrics", methods=["GET", "POST"])
def manage_rubrics():
    
    # admin rubrics

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    message = ""

    if request.method == "POST":
        action = request.form.get("action")

        if action == "add":
            examination_id = request.form.get("examination_id")
            criteria_name = request.form.get("criteria_name", "").strip()
            description = request.form.get("description", "").strip()
            max_marks = request.form.get("max_marks")
            weightage = request.form.get("weightage")

            if not all([examination_id, criteria_name, max_marks, weightage]):
                message = "Please fill all required fields"

            elif int(max_marks) <= 0 or not 0 <= float(weightage) <= 100:
                message = "Enter valid marks and weightage"

            else:
                cursor.execute(""" INSERT INTO rubrics
                    (examination_id, criteria_name, description, max_marks, weightage)
                    VALUES (?, ?, ?, ?, ?)""", (examination_id, criteria_name, description,
                    max_marks, weightage ) )

                connection.commit()
                message = "Rubric added successfully "

        elif action == "delete":
            rubric_id = request.form.get("rubric_id")

            try:
                cursor.execute("""DELETE FROM rubrics WHERE rubric_id = ? """, (rubric_id,))

                connection.commit()
                message = "Rubric deleted successfully"

            except sqlite3.IntegrityError:
                connection.rollback()
                message = "Cannot delete this rubric because it is already used in an evaluation!"

    cursor.execute("""SELECT e.examination_id, e.exam_name, c.course_code FROM examinations e
     JOIN courses c ON e.course_id = c.course_id
    WHERE e.status = 'Active' ORDER BY e.exam_name""")
    examinations = cursor.fetchall()

    cursor.execute("""SELECT r.*, e.exam_name FROM rubrics r
    JOIN examinations e ON r.examination_id = e.examination_id ORDER BY r.rubric_id DESC """)
    rubrics = cursor.fetchall()

    connection.close()

    return render_template( "manage_rubrics.html", examinations=examinations, rubrics=rubrics, message=message)





@app.route("/admin/assign-examiners", methods=["GET", "POST"])
def assign_examiners():
    
    # admin assign examiners

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    message = ""

    if request.method == "POST":

        action = request.form.get("action")

        if action == "assign":
            examiner_id = request.form.get("examiner_id")
            examination_id = request.form.get("examination_id")

            cursor.execute(""" SELECT user_id FROM users JOIN examiner_profiles USING(user_id)
             WHERE user_id = ? AND role = 'Examiner' AND is_active = 1 AND approval_status = 'Approved'""",
               (examiner_id,))

            examiner = cursor.fetchone()

            cursor.execute(""" SELECT examination_id FROM examinations WHERE examination_id = ?
                AND status = 'Active' """, (examination_id,))

            exam = cursor.fetchone()

            if not examiner:
                message = "Please select an approved examiner"

            elif not exam:
                message = "Please select an active examination"

            else:
                try:
                    cursor.execute(""" INSERT INTO examiner_examinations (examiner_id, examination_id,
                     assigned_at) VALUES (?, ?, datetime('now')) """, (examiner_id, examination_id,))

                    connection.commit()
                    message = "Examination assigned successfully"

                except sqlite3.IntegrityError:
                    connection.rollback()
                    message = "This examination is already assigned to this examiner"

        elif action == "remove":
            assignment_id = request.form.get("assignment_id")

            cursor.execute(""" SELECT examiner_id, examination_id FROM examiner_examinations
              WHERE assignment_id = ? """, (assignment_id,))
            assignment = cursor.fetchone()

            if assignment:
                cursor.execute("""SELECT COUNT(*) AS total FROM bookings b JOIN slots s ON b.slot_id = s.slot_id
                 WHERE s.examiner_id = ? AND s.examination_id = ? AND b.status = 'Booked' """,
                    (assignment["examiner_id"], assignment["examination_id"]))

                if cursor.fetchone()["total"] > 0:
                    message = " Cannot remove assignment while active bookings exist "
                else:
                    cursor.execute("""DELETE FROM examiner_examinations WHERE assignment_id = ?""", 
                            (assignment_id,))
                    connection.commit()
                    message = "Assignment removed successfully"

    cursor.execute("""SELECT u.user_id, u.name, u.email FROM users u JOIN examiner_profiles ep
      ON u.user_id = ep.user_id WHERE u.role = 'Examiner' AND u.is_active = 1 
    AND ep.approval_status = 'Approved' """)
    examiners = cursor.fetchall()

    cursor.execute("""SELECT e.examination_id, e.exam_name, c.course_code FROM examinations e
    JOIN courses c ON e.course_id = c.course_id WHERE e.status = 'Active'""")
    examinations = cursor.fetchall()

    cursor.execute("""SELECT ee.assignment_id, u.name AS examiner_name, e.exam_name FROM examiner_examinations ee
     JOIN users u ON ee.examiner_id = u.user_id JOIN examinations e ON ee.examination_id = e.examination_id
    ORDER BY ee.assignment_id DESC """)
    assignments = cursor.fetchall()

    connection.close()

    return render_template("assign_examiners.html", examiners=examiners, examinations=examinations,
        assignments=assignments, message=message)





@app.route("/admin/students")
def view_students():

    # admin view all students 

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    search = request.args.get("search", "").strip()

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(""" SELECT u.user_id, u.name, u.email, u.is_active, 
    COUNT(CASE WHEN b.status = 'Booked' THEN 1 END) AS total_bookings FROM users u
     LEFT JOIN bookings b ON u.user_id = b.student_id WHERE u.role = 'Student' AND
    (u.name LIKE ? OR u.email LIKE ?)  GROUP BY u.user_id
    ORDER BY u.user_id DESC""", (f"%{search}%", f"%{search}%"))

    students = cursor.fetchall()

    connection.close()

    return render_template( "view_students.html", students=students, search=search )




@app.route("/admin/slots-bookings")
def view_slots_bookings():

    # admin view all slots and bookings 

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute(""" SELECT s.slot_id, e.exam_name, c.course_code, s.slot_date, s.start_time,  s.end_time,
     s.capacity,  s.status AS slot_status,  examiner.name AS examiner_name,  student.name AS student_name,
    student.email AS student_email, b.booking_id, b.status AS booking_status,
     (SELECT COUNT(*)  FROM bookings b2  WHERE b2.slot_id = s.slot_id  AND b2.status = 'Booked') 
    AS booked_count FROM slots s JOIN examinations e ON s.examination_id = e.examination_id
    JOIN courses c ON e.course_id = c.course_id JOIN users examiner ON s.examiner_id = examiner.user_id
    LEFT JOIN bookings b ON s.slot_id = b.slot_id  LEFT JOIN users student ON b.student_id = student.user_id
     ORDER BY s.slot_date DESC, s.start_time""")

    slots = cursor.fetchall()

    connection.close()

    return render_template( "view_slots_bookings.html", slots=slots )





@app.route("/admin/slots/<int:slot_id>/manage", methods=["GET", "POST"])
def admin_manage_slot(slot_id):

    # admin slots and examiners change

    if "user_id" not in session or session.get("role") != "Admin":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    message = ""

    # Get slot details
    cursor.execute(""" SELECT s.*, e.exam_name, e.examination_id FROM slots s
     JOIN examinations e ON s.examination_id = e.examination_id WHERE s.slot_id = ? """, (slot_id,))

    slot = cursor.fetchone()

    if slot is None:
        connection.close()
        return "Slot not found", 404

    if request.method == "POST":

        slot_date = request.form.get("slot_date", "").strip()
        start_time = request.form.get("start_time", "").strip()
        end_time = request.form.get("end_time", "").strip()
        examiner_id = request.form.get("examiner_id", "").strip()

        try:
            if not all([slot_date, start_time, end_time, examiner_id]):
                message = "Please fill all fields "

            elif start_time >= end_time:
                message = "End time must be after start time"

            else:
                
                cursor.execute("""  SELECT u.user_id FROM users u JOIN examiner_profiles ep
                 ON u.user_id = ep.user_id  WHERE u.user_id = ? AND u.role = 'Examiner'
                AND u.is_active = 1 AND ep.approval_status = 'Approved' """, (examiner_id,))

                examiner = cursor.fetchone()

                if examiner is None:
                    message = "Please select an approved examiner"

                else:
                    cursor.execute(""" SELECT COUNT(*) AS total FROM bookings WHERE slot_id = ? 
                     AND status = 'Booked' """, (slot_id,))

                    booked_count = cursor.fetchone()["total"]

                    
                    cursor.execute("BEGIN IMMEDIATE")

                
                    cursor.execute(""" SELECT slot_id FROM slots WHERE examiner_id = ?  AND slot_date = ?
                    AND slot_id != ? AND start_time < ? AND end_time > ? """, 
                    ( examiner_id, slot_date, slot_id, end_time, start_time ))

                    if cursor.fetchone():
                        connection.rollback()
                        message = "This examiner already has an overlapping slot"

                    else:
                        old_examiner_id = slot["examiner_id"]

                        old_slot_details = (f"Date: {slot['slot_date']}, "
                                            f"Time: {slot['start_time']}-{slot['end_time']}, " 
                                            f"Examiner ID: {old_examiner_id}")

                        
                        cursor.execute(""" SELECT assignment_id FROM examiner_examinations WHERE examiner_id = ?
                         AND examination_id = ? """, (examiner_id, slot["examination_id"]))

                        assignment = cursor.fetchone()

                        if assignment is None:
                            cursor.execute(""" INSERT INTO examiner_examinations
                             (examiner_id, examination_id, assigned_at) VALUES (?, ?, datetime('now'))""",
                            (examiner_id, slot["examination_id"]))

                        
                        cursor.execute(""" UPDATE slots SET examiner_id = ?, slot_date = ?, start_time = ?,
                         end_time = ? WHERE slot_id = ?  """, ( examiner_id, slot_date, start_time, end_time,
                         slot_id ))

                        
                        cursor.execute(""" SELECT booking_id FROM bookings  WHERE slot_id = ? AND status = 'Booked'
                        """, (slot_id,))

                        active_bookings = cursor.fetchall()

                        action = "Rescheduled"

                        if str(old_examiner_id) != str(examiner_id):
                            action = "Rescheduled and Examiner Reassigned"

                        new_slot_details = ( f"Date: {slot_date}, " f"Time: {start_time}-{end_time}, "
                            f"Examiner ID: {examiner_id}")

                        remarks = (f"Previous: {old_slot_details}. " f"New: {new_slot_details}.")

                        for booking in active_bookings:
                            cursor.execute("""INSERT INTO booking_history(booking_id, previous_slot_id, new_slot_id, action,
                             changed_by, changed_at, remarks) VALUES (?, ?, ?, ?, ?, datetime('now'), ?)
                            """, (booking["booking_id"], slot_id, slot_id, action, session["user_id"], remarks))

                        connection.commit()

                        connection.close()

                        return redirect(url_for("view_slots_bookings"))

        except sqlite3.IntegrityError:
            connection.rollback()
            message = "Unable to update slot because of a database conflict"

        except sqlite3.Error:
            connection.rollback()
            message = "Unable to update slot. Please try again"

    
    cursor.execute("""SELECT u.user_id, u.name, u.email  FROM users u JOIN examiner_profiles ep 
    ON u.user_id = ep.user_id WHERE u.role = 'Examiner'  AND u.is_active = 1
    AND ep.approval_status = 'Approved'  ORDER BY u.name """)

    examiners = cursor.fetchall()

    connection.close()

    return render_template( "admin_manage_slot.html",slot=slot,   examiners=examiners, message=message )




# Examiner
@app.route("/examiner/assigned-examinations")
def assigned_examinations():

    # assigned exam for examiner

    if "user_id" not in session or session.get("role") != "Examiner":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""SELECT approval_status FROM examiner_profiles WHERE user_id = ? """, (session["user_id"],))

    profile = cursor.fetchone()

    if profile is None or profile["approval_status"] != "Approved":
        session.clear()
        connection.close()
        return redirect(url_for("login"))

    cursor.execute(""" SELECT e.*, c.course_code, c.course_name FROM examiner_examinations ee JOIN examinations e 
     ON ee.examination_id = e.examination_id JOIN courses c ON e.course_id = c.course_id 
    WHERE ee.examiner_id = ? ORDER BY e.examination_id DESC """, (session["user_id"],))

    examinations = cursor.fetchall()

    connection.close()

    return render_template( "assigned_examinations.html", examinations=examinations )






@app.route("/examiner/booked-students")
def booked_students():

    # examiner booked students

    if "user_id" not in session or session.get("role") != "Examiner":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""SELECT approval_status FROM examiner_profiles WHERE user_id = ? """, (session["user_id"],))

    profile = cursor.fetchone()

    if profile is None or profile["approval_status"] != "Approved":
        session.clear()
        connection.close()
        return redirect(url_for("login"))

    cursor.execute("""SELECT b.booking_id, b.status,  u.name AS student_name,  u.email, e.exam_name, s.slot_date,
     s.start_time, s.end_time FROM bookings b JOIN users u ON b.student_id = u.user_id
    JOIN slots s ON b.slot_id = s.slot_id
    JOIN examinations e ON s.examination_id = e.examination_id WHERE s.examiner_id = ? AND b.status = 'Booked'
      ORDER BY s.slot_date, s.start_time """, (session["user_id"],))

    bookings = cursor.fetchall()
    connection.close()

    return render_template("booked_students.html", bookings=bookings    )




@app.route("/examiner/evaluate")
def evaluate_students():

    # examiner evaluate students

    if "user_id" not in session or session.get("role") != "Examiner":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()

    cursor.execute("""SELECT approval_status FROM examiner_profiles WHERE user_id = ? """, (session["user_id"],))

    profile = cursor.fetchone()

    if profile is None or profile["approval_status"] != "Approved":
        session.clear()
        connection.close()
        return redirect(url_for("login"))

    cursor.execute("""SELECT b.booking_id, u.name AS student_name, e.exam_name, s.slot_date FROM bookings b
    JOIN users u ON b.student_id = u.user_id JOIN slots s ON b.slot_id = s.slot_id
    JOIN examinations e ON s.examination_id = e.examination_id 
     LEFT JOIN evaluations ev ON b.booking_id = ev.booking_id
    WHERE s.examiner_id = ? AND b.status = 'Booked' AND ev.evaluation_id IS NULL 
    ORDER BY s.slot_date """, (session["user_id"],))

    bookings = cursor.fetchall()
    connection.close()

    return render_template("evaluate_students.html", bookings=bookings)


@app.route("/examiner/evaluate/<int:booking_id>", methods=["GET", "POST"])
def evaluate_student(booking_id):

    # examiner evaluate students

    if "user_id" not in session or session.get("role") != "Examiner":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    examiner_id = session["user_id"]

    cursor.execute(""" SELECT approval_status FROM examiner_profiles WHERE user_id = ? """, (examiner_id,))
    
    profile = cursor.fetchone()

    if profile is None or profile["approval_status"] != "Approved":
        connection.close()
        session.clear()
        return redirect(url_for("login"))
   
    message = ""

    cursor.execute(""" SELECT b.booking_id, b.student_id, u.name AS student_name,
    e.examination_id, e.exam_name, e.max_marks FROM bookings b
      JOIN users u ON b.student_id = u.user_id
     JOIN slots s ON b.slot_id = s.slot_id
     JOIN examinations e ON s.examination_id = e.examination_id
     WHERE b.booking_id = ? AND s.examiner_id = ? AND b.status = 'Booked' """, (booking_id, examiner_id))

    booking = cursor.fetchone()

    if booking is None:
        connection.close()
        return "Booking not found or not assigned to you", 404

    cursor.execute(""" SELECT * FROM rubrics WHERE examination_id = ? ORDER BY rubric_id""",
    (booking["examination_id"],))

    rubrics = cursor.fetchall()

    if not rubrics:
        connection.close()
        return "No rubrics have been created for this examination", 400

    if request.method == "POST":

        marks_list = []
        valid = True
        total_marks = 0

        for rubric in rubrics:
            try:
                marks = float(request.form.get( f"marks_{rubric['rubric_id']}", ""))

                if marks < 0 or marks > rubric["max_marks"]:
                    valid = False
                    break

                marks_list.append(( rubric["rubric_id"], marks,
                    request.form.get(f"remarks_{rubric['rubric_id']}", "").strip()))

                total_marks += marks

            except ValueError:
                valid = False
                break

        if not valid:
            message = "Please enter valid marks for every criteria"

        elif total_marks > booking["max_marks"]:
            message = "Total marks cannot exceed examination maximum marks"

        else:
            try:
                cursor.execute("""INSERT INTO evaluations (booking_id, examiner_id, total_marks, remarks,
                 status, evaluated_at) VALUES (?, ?, ?, ?, 'Completed', datetime('now'))""",
                (booking_id, examiner_id, total_marks,request.form.get("overall_remarks", "").strip()))

                evaluation_id = cursor.lastrowid

                for rubric_id, marks, remarks in marks_list:
                    cursor.execute("""INSERT INTO evaluation_details
                    (evaluation_id, rubric_id, marks_awarded, remarks) VALUES (?, ?, ?, ?)""",
                     (evaluation_id, rubric_id, marks, remarks))

                connection.commit()
                connection.close()

                return redirect(url_for("evaluate_students"))

            except sqlite3.IntegrityError:
                connection.rollback()
                message = "This student has already been evaluated"

    connection.close()

    return render_template( "evaluate_student.html",booking=booking, rubrics=rubrics, message=message)




@app.route("/examiner/slots", methods=["GET", "POST"])
def examiner_slots():

    # examiner slots

    if "user_id" not in session or session.get("role") != "Examiner":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    examiner_id = session["user_id"]
    message = ""

    # Check that the examiner is still approved and active
    cursor.execute("""SELECT approval_status FROM examiner_profiles WHERE user_id = ?""", (examiner_id,))
    profile = cursor.fetchone()

    if profile is None or profile["approval_status"] != "Approved":
        session.clear()
        connection.close()
        return redirect(url_for("login"))

    if request.method == "POST":

        examination_id = request.form.get("examination_id")
        slot_date = request.form.get("slot_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")
        capacity = request.form.get("capacity")

        try:
            if not all([examination_id, slot_date, start_time,  end_time, capacity]):
                message = "Please fill all fields"

            elif start_time >= end_time:
                message = "End time must be after start time"

            elif int(capacity) <= 0:
                message = "Capacity must be greater than zero"

            else:
                cursor.execute("""SELECT e.* FROM examinations e JOIN examiner_examinations ee
                 ON e.examination_id = ee.examination_id WHERE e.examination_id = ?
                AND ee.examiner_id = ? AND e.status = 'Active' """, (examination_id, examiner_id))

                exam = cursor.fetchone()

                if exam is None:
                    message = "This examination is not assigned to you"

                else:
                    now = datetime.now()
                    period_start = datetime.fromisoformat(exam["slot_creation_start"])
                    
                    period_end = datetime.fromisoformat(exam["slot_creation_end"])

                    if not period_start <= now <= period_end:
                        message = "Slot creation is currently closed!"

                    else:
                        cursor.execute("""SELECT slot_id FROM slots WHERE examiner_id = ? AND slot_date = ?
                         AND start_time < ? AND end_time > ? """, (examiner_id, slot_date, end_time, start_time))

                        overlapping_slot = cursor.fetchone()

                        if overlapping_slot:
                            message = "You already have another slot during this time."
                        
                        else:
                            cursor.execute(""" INSERT INTO slots (examination_id, examiner_id, slot_date,
                             start_time, end_time, capacity, status) VALUES (?, ?, ?, ?, ?, ?, 'Open') """, 
                            (examination_id, examiner_id, slot_date, start_time, end_time, capacity))

                            connection.commit()
                            message = "Slot created successfully"

        except ValueError:
            connection.rollback()
            message = "Please enter valid dates, times and capacity"

        except sqlite3.IntegrityError:
            connection.rollback()
            message = "A slot with these details already exists!"

    
    cursor.execute("""SELECT e.examination_id, e.exam_name, c.course_code FROM examinations e
    JOIN examiner_examinations ee ON e.examination_id = ee.examination_id
     JOIN courses c ON e.course_id = c.course_id WHERE ee.examiner_id = ? AND e.status = 'Active' """,
     (examiner_id,))
    examinations = cursor.fetchall()

    
    cursor.execute("""SELECT s.*, e.exam_name, COUNT(CASE WHEN b.status = 'Booked' THEN 1 END) AS booked_count
     FROM slots s JOIN examinations e ON s.examination_id = e.examination_id
    LEFT JOIN bookings b ON s.slot_id = b.slot_id
    WHERE s.examiner_id = ? GROUP BY s.slot_id ORDER BY s.slot_date, s.start_time """, (examiner_id,))
    slots = cursor.fetchall()

    connection.close()

    return render_template("examiner_slots.html", examinations=examinations, slots=slots, message=message)

@app.route("/examiner/slots/<int:slot_id>/edit", methods=["GET", "POST"])
def edit_slot(slot_id):

    if "user_id" not in session or session.get("role") != "Examiner":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    examiner_id = session["user_id"]

    cursor.execute("""SELECT * FROM examiner_profiles WHERE user_id = ? AND approval_status = 'Approved' """, 
         (examiner_id,))

    if cursor.fetchone() is None:
        session.clear()
        connection.close()
        return redirect(url_for("login"))

    cursor.execute(""" SELECT s.*, e.slot_creation_start, e.slot_creation_end FROM slots s
     JOIN examinations e ON s.examination_id = e.examination_id WHERE s.slot_id = ? AND s.examiner_id = ?
    """, (slot_id, examiner_id))

    slot = cursor.fetchone()

    if slot is None:
        connection.close()
        return "Slot not found", 404

    message = ""

    if request.method == "POST":

        slot_date = request.form.get("slot_date")
        start_time = request.form.get("start_time")
        end_time = request.form.get("end_time")

        try:
            capacity = int(request.form.get("capacity"))

            cursor.execute(""" SELECT COUNT(*) AS total FROM bookings WHERE slot_id = ? AND status = 'Booked'""",
             (slot_id,))

            booked_count = cursor.fetchone()["total"]

            now = datetime.now()
            start = datetime.fromisoformat(slot["slot_creation_start"])
            end = datetime.fromisoformat(slot["slot_creation_end"])

            if not start <= now <= end:
                message = "Slot modification period is closed"

            elif not all([slot_date, start_time, end_time]):
                message = "Please fill all fields"

            elif start_time >= end_time:
                message = "End time must be after start time"

            elif capacity < booked_count or capacity <= 0:
                message = "Capacity cannot be less than existing bookings"

            else:
                cursor.execute(""" SELECT slot_id FROM slots WHERE examiner_id = ? AND slot_date = ?
                 AND slot_id != ? AND start_time < ? AND end_time > ? """,
                (examiner_id, slot_date, slot_id, end_time, start_time))

                overlapping_slot = cursor.fetchone()

                if overlapping_slot:
                    message = "You already have another slot during this time."
                else:
                    cursor.execute(""" UPDATE slots SET slot_date = ?, start_time = ?, end_time = ?, capacity = ?,
                    status = CASE
                    WHEN ? <= ( SELECT COUNT(*) FROM bookings WHERE slot_id = ? AND status = 'Booked') THEN 'Full'
                    ELSE 'Open' END
                    WHERE slot_id = ? AND examiner_id = ? """, ( slot_date, start_time, end_time, capacity,
                     capacity, slot_id, slot_id, examiner_id))

                    connection.commit()
                    connection.close()
                    return redirect(url_for("examiner_slots"))

        except (ValueError, TypeError):
            message = "Please enter a valid capacity "

        except sqlite3.IntegrityError:
            connection.rollback()
            message = "A conflicting slot already exists"

    connection.close()

    return render_template("edit_slot.html", slot=slot,message=message )




@app.route("/examiner/slots/<int:slot_id>/delete", methods=["POST"])
def delete_slot(slot_id):

    # examiner edit slots

    if "user_id" not in session or session.get("role") != "Examiner":
        return redirect(url_for("login"))

    connection = get_db_connection()
    cursor = connection.cursor()
    examiner_id = session["user_id"]

    cursor.execute(""" SELECT approval_status  FROM examiner_profiles  WHERE user_id = ?""", (examiner_id,))

    profile = cursor.fetchone()

    if profile is None or profile["approval_status"] != "Approved":
        connection.close()
        session.clear()
        return redirect(url_for("login"))

    cursor.execute("""SELECT s.slot_id, e.slot_creation_start, e.slot_creation_end FROM slots s
     JOIN examinations e ON s.examination_id = e.examination_id
    WHERE s.slot_id = ? AND s.examiner_id = ?""", (slot_id, examiner_id))

    slot = cursor.fetchone()

    if slot is None:
        connection.close()
        return "Slot not found!", 404

    now = datetime.now()

    if not (datetime.fromisoformat(slot["slot_creation_start"]) <= now <=
        datetime.fromisoformat(slot["slot_creation_end"])):
        connection.close()
        return "Slot modification period is closed", 403

    cursor.execute(""" SELECT COUNT(*) AS total FROM bookings WHERE slot_id = ? AND status = 'Booked'""",
     (slot_id,))

    if cursor.fetchone()["total"] > 0:
        connection.close()
        return "Cannot delete a slot with active bookings", 400

    cursor.execute(""" DELETE FROM slots WHERE slot_id = ? AND examiner_id = ? """, (slot_id, examiner_id))

    connection.commit()
    connection.close()

    return redirect(url_for("examiner_slots"))


if __name__ == "__main__":
    app.run(debug=True)