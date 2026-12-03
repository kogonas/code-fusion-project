# Campus Study Group Finder

Campus Study Group Finder is a Flask and MySQL web application that helps students manage their study profiles, find compatible study groups, schedule study sessions, communicate with group members, and locate study spaces.

## Main Features

### Member 1: Accounts and Profiles

- Register and log in
- Secure password hashing
- Edit name and email
- Add and remove courses
- Save study preferences
- Save weekly availability
- Protected dashboard and logout

### Member 2: Study Groups and Matching

- Create persistent study groups
- Search groups by course
- Filter groups with available space
- Join and leave groups
- Enforce maximum group capacity
- Calculate compatibility percentages
- Rank study-group recommendations
- Submit Interested or Pass responses
- Store group membership in MySQL

Compatibility is based on five factors:

1. Course
2. Study style
3. Meeting format
4. Preferred group size
5. Availability

### Member 3: Study Sessions and Messaging

- Create sessions for study groups
- Set course, day, date, time, location, and notes
- View sessions for joined groups
- Compare sessions with saved availability
- Submit or update RSVP status
- Display RSVP totals
- Send and view session messages
- Restrict RSVPs and messaging to actual study-group members

### Member 4: Study Spaces and Reviews

- View campus and nearby study spaces
- Search and filter study spaces
- Sort by rating, name, or review count
- View study-space details
- Submit ratings and reviews
- Report inappropriate reviews
- Moderate reported reviews
- Suspend and restore users
- Restrict moderation tools to configured admin emails

## Technology Stack

- Python
- Flask
- MySQL
- MySQL Connector/Python
- HTML
- Bootstrap
- Jinja templates
- Git and GitHub
- Python `unittest`

## Project Structure

```text
app.py
member2.py
member2_matching.py
member2_schema.sql
member3.py
member3_schema.sql
member4.py
member4_data.py
member4_schema.sql
seed_member4.py
schema.sql
requirements.txt
templates/
tests
```

## Setup Instructions

### 1. Clone the repository

```powershell
git clone https://github.com/kogonas/code-fusion-project.git
cd code-fusion-project
git switch final-integration
```

### 2. Install dependencies

```powershell
py -m pip install -r requirements.txt
```

### 3. Create `.env`

Create a file named:

```text
.env
```

Use this structure:

```text
MYSQL_HOST=localhost
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=YOUR_MYSQL_PASSWORD
MYSQL_DATABASE=campus_study_finder
SECRET_KEY=YOUR_RANDOM_SECRET_KEY
ADMIN_EMAILS=YOUR_ADMIN_ACCOUNT_EMAIL
FLASK_DEBUG=1
```

Do not commit `.env`.

The email listed under `ADMIN_EMAILS` must match the email used to register the moderation account.

### 4. Generate a secret key

```powershell
py -c "import secrets; print(secrets.token_hex(32))"
```

Copy the result into `SECRET_KEY` in `.env`.

## Database Setup

Log in to MySQL:

```powershell
& "C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -u root -p
```

Run the schema files in this order:

```sql
source C:/Users/YOUR_NAME/Desktop/code-fusion-project/schema.sql;
source C:/Users/YOUR_NAME/Desktop/code-fusion-project/member2_schema.sql;
source C:/Users/YOUR_NAME/Desktop/code-fusion-project/member3_schema.sql;
source C:/Users/YOUR_NAME/Desktop/code-fusion-project/member4_schema.sql;
```

The order matters because later tables use foreign keys that reference tables created earlier.

Exit MySQL:

```sql
exit;
```

Load the study-space data:

```powershell
py seed_member4.py
```

Expected result:

```text
Loaded 10 study spaces.
```

## Run the Application

```powershell
py app.py
```

Open the local address displayed in the terminal:

```text
http://127.0.0.1:5000
```

## Run Automated Tests

```powershell
py -m unittest -v test_accounts.py test_final_features.py test_member2.py test_member3.py test_member4.py
```

Current verified result:

```text
Ran 39 tests
OK
```

Run Python syntax checks:

```powershell
py -m py_compile app.py member2.py member2_matching.py member3.py member4.py member4_data.py seed_member4.py
```

No output means the syntax check passed.

## Manual Testing Completed

The following flows were tested manually:

- Registration and login
- Profile updates
- Course management
- Study preferences
- Weekly availability
- Study-group creation
- Group recommendations
- Session creation
- RSVP updates
- Group messaging
- Study-space search and filters
- Ratings and reviews
- Review reporting
- Admin moderation
- Database persistence after refreshing pages

## Database Tables

The complete MySQL database contains 15 tables:

```text
users
user_courses
study_preferences
user_availability
study_groups
group_members
group_availability
recommendation_responses
study_sessions
session_rsvps
session_messages
study_spaces
reviews
reports
suspended_users
```

## Security Notes

- Passwords are stored as hashes.
- Protected pages require login.
- Session messages are restricted to study-group members.
- SQL queries use parameterized values.
- Admin moderation is limited to configured email addresses.
- `.env` is excluded through `.gitignore`.
- Flask debug mode is intended only for local development.

## Final Integration

The complete tested application is stored on:

```text
final-integration
```

The final version combines the work of all four members and is ready for team review before merging into `main`.