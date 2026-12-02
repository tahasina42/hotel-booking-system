# Hotel Booking System

A runnable university Software Engineering project built with Python, Flask, SQLite, HTML, CSS and JavaScript.

## Features
- Customer registration, login and logout
- Hotel and room search by destination, dates and guest count
- Room details and live availability checks
- Booking creation, price calculation and booking history
- Customer cancellation of eligible pending/confirmed bookings
- Administrator dashboard, hotel/room management and booking status management
- Password hashing, session authentication, role checks, CSRF protection and parameterised SQL
- Unit tests for core booking rules

## Requirements
- Python 3.10 or newer
- pip

## Run locally
```bash
# 1. Extract the ZIP and open the project folder
# 2. Create a virtual environment
python -m venv .venv

# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the application
python run.py
```
Open http://127.0.0.1:5000

The SQLite database is created automatically at `instance/hotel_booking.db` and sample hotels/rooms are inserted on first run.

## Demo administrator
- Email: `admin@hotelbooking.local`
- Password: `Admin123!`

Change this password before any real deployment. The application is a class prototype and is not configured for production hosting.

## Customer demo
Register a new customer account using the Register page.

## Main workflow
1. Search for a destination, check-in/check-out dates and guest count.
2. Select an available room.
3. Sign in or register.
4. Confirm the booking.
5. View the booking reference in My Bookings.
6. Sign in as the administrator to manage hotels, rooms and booking statuses.

## Project structure
```text
hotel_booking_system/
├── app/
│   ├── __init__.py
│   ├── auth.py
│   ├── customer.py
│   ├── admin.py
│   ├── db.py
│   ├── services.py
│   ├── templates/
│   └── static/
├── tests/
│   └── test_services.py
├── instance/
├── run.py
├── requirements.txt
└── README.md
```

## Security and limitations
- Passwords are stored as Werkzeug password hashes, not plaintext.
- SQL queries use placeholders.
- Admin pages require an administrator session.
- Forms use a session-based CSRF token.
- Availability is checked again when the booking is submitted. SQLite transactions and a database constraint are used to reduce conflicting bookings.
- Payment is simulated as a booking payment status. No real card details are collected or stored.
- For production, add HTTPS, secure deployment configuration, rate limiting, email verification, backups, monitoring and a real payment provider's hosted/tokenised checkout.

## Course alignment
The implementation demonstrates software process planning, Agile user stories, requirements, UML-oriented object modelling, layered/MVC structure, implementation, development testing, security and maintainability. The diagrams and written project report should be kept consistent with the final implementation.
