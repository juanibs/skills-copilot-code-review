# Mergington High School Activities API

A super simple FastAPI application that allows students to view and sign up for extracurricular activities.

## Features

- View all available extracurricular activities
- Sign up for activities
- Show school-wide announcements (stored in the database) as banners
- Signed-in teachers can add, edit, and delete announcements from the header's **Announcements** dialog

## Getting Started

1. Install the dependencies:

   ```
   pip install fastapi uvicorn
   ```

2. Run the application:

   ```
   python app.py
   ```

3. Open your browser and go to:
   - API documentation: http://localhost:8000/docs
   - Alternative documentation: http://localhost:8000/redoc

## API Endpoints

| Method | Endpoint                                                          | Description                                                         |
| ------ | ----------------------------------------------------------------- | ------------------------------------------------------------------- |
| GET    | `/activities`                                                     | Get all activities with their details and current participant count |
| POST   | `/activities/{activity_name}/signup?email=student@mergington.edu` | Sign up for an activity                                             |
| GET    | `/announcements`                                                  | Get currently active announcements (started and not yet expired)    |
| GET    | `/announcements/all?teacher_username=...`                         | Get all announcements, including expired/scheduled (teachers only)  |
| POST   | `/announcements?teacher_username=...`                             | Create an announcement (teachers only)                              |
| PUT    | `/announcements/{id}?teacher_username=...`                        | Update an announcement (teachers only)                              |
| DELETE | `/announcements/{id}?teacher_username=...`                        | Delete an announcement (teachers only)                              |

Announcement request body (POST/PUT): `{"message": "text (max 500 chars)", "start_date": "YYYY-MM-DD" | null, "expiration_date": "YYYY-MM-DD"}`.
`expiration_date` is required, `start_date` is optional and must not be after the expiration date.

## Data Model

The application uses a simple data model with meaningful identifiers:

1. **Activities** - Uses activity name as identifier:

   - Description
   - Schedule
   - Maximum number of participants allowed
   - List of student emails who are signed up

2. **Announcements** - Uses a generated id as identifier:

   - Message
   - Start date (optional)
   - Expiration date (required)

3. **Students** - Uses email as identifier:
   - Name
   - Grade level

All data is stored in memory, which means data will be reset when the server restarts.
