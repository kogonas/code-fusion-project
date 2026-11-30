from flask import Flask, render_template, request

app = Flask(__name__)

sessions = []
messages = []


@app.route("/")
def home():
    return render_template(
        "study_sessions.html",
        sessions=sessions,
        messages=messages
    )


@app.route("/create_session", methods=["POST"])
def create_session():

    session = {
        "course": request.form.get("course"),
        "date": request.form.get("date"),
        "time": request.form.get("time"),
        "location": request.form.get("location"),
        "availability": request.form.get("availability"),
        "rsvp": request.form.get("rsvp"),
        "notes": request.form.get("notes")
    }

    sessions.append(session)

    return render_template(
        "study_sessions.html",
        sessions=sessions,
        messages=messages
    )


@app.route("/send_message", methods=["POST"])
def send_message():

    message = {
        "name": request.form.get("name"),
        "message": request.form.get("message")
    }

    messages.append(message)

    return render_template(
        "study_sessions.html",
        sessions=sessions,
        messages=messages
    )


if __name__ == "__main__":
    app.run(debug=True)