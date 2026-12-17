
import sqlite3
from getpass import getpass
from werkzeug.security import generate_password_hash
from app import DATABASE


def create_admin():
    connection = sqlite3.connect(DATABASE)
    cursor = connection.cursor()

    cursor.execute("SELECT user_id FROM users WHERE role = ?", ("Admin",))

    existing_admin = cursor.fetchone()

    if existing_admin:
        print("Admin account already exists!")
        connection.close()
        return

    print("Create the predefined Admin account")

    name = input("Enter Admin name: ")
    email = input("Enter Admin email: ")
    password = getpass("Enter Admin password: ")

    if not name.strip() or not email.strip() or not password:
        print("All fields are required!")
        connection.close()
        return


    hashed_password = generate_password_hash(password)

    cursor.execute(""" INSERT INTO users (name, email, password, role, is_active) VALUES (?, ?, ?, ?, ?)""", 
     (name, email, hashed_password, "Admin", 1))

    connection.commit()
    connection.close()

    print("Admin account created successfully!")


if __name__ == "__main__":
    create_admin()
