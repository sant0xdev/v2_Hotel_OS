import sqlite3

import login
from fastAPI import APIrouter
conn = sqlite3.connect('hotel.db')
cursor = conn.cursor()


def selector():
    print("Select an option:")
    print("1. Add User")
    print("2. Update User")
    print("3. Delete User")
    print("4. Exit")
    print("5. Login")
    print("6. Invalid Choice (for testing)")

    choice = input("Enter your choice (1-6): ")

    if choice == '1':
        login.add_user()
    elif choice == '2':
        login.update_user()
    elif choice == '3':
        login.delete()
    elif choice == '4':
        print("Exiting...")
        exit()
    elif choice == '5':
        print("Logging in...")
        login.login()
    elif choice == '6':
        print("Invalid choice. Please try again.")

# testcases for the login module
while True:
    selector()

