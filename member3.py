"""Member 3: Study Sessions, RSVP, availability matching, and messaging."""

import os
import re
from functools import wraps

import mysql.connector
from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


member3_bp = Blueprint("member3", __name__)

DAYS = (
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
)

RSVP_STATUSES = ("Attending", "Maybe", "Not Attending")


def db_connection():
    return mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        user=os.environ.get("MYSQL_USER", "root"),
        password=os.environ.get("MYSQL_PASSWORD", ""),
        database=os.environ.get(
            "MYSQL_DATABASE",
            "campus_study_finder",
        ),
    )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))

        return view(*args, **kwargs)

    return wrapped


def valid_time(value):
    return bool(
        re.fullmatch(
            r"(?:[01]\d|2[0-3]):[0-5]\d",
            value or "",
        )
    )


def calculate_availability_score(
    session_day,
    session_time,
    availability_slots,
):
    """
    Return 100 when the session falls inside one of the user's
    availability slots. Otherwise, return 0.
    """

    for slot in availability_slots:
        slot_day = slot["day"]
        start_time = str(slot["start_time"])
        end_time = str(slot["end_time"])

        if len(start_time) > 5:
            start_time = start_time[:5]

        if len(end_time) > 5:
            end_time = end_time[:5]

        if (
            slot_day == session_day
            and start_time <= session_time <= end_time
        ):
            return 100

    return 0


def get_session_access(cursor, study_session_id, user_id):
    """
    A user may access messages when the user created the session
    or has submitted an RSVP for that session.
    """

    cursor.execute(
        """
        SELECT
            ss.creator_id,
            EXISTS(
                SELECT 1
                FROM session_rsvps sr
                WHERE sr.study_session_id = ss.id
                  AND sr.user_id = %s
            ) AS has_rsvp
        FROM study_sessions ss
        WHERE ss.id = %s
        """,
        (user_id, study_session_id),
    )

    result = cursor.fetchone()

    if not result:
        return False

    return (
        result["creator_id"] == user_id
        or bool(result["has_rsvp"])
    )


@member3_bp.route(
    "/study-sessions",
    methods=["GET", "POST"],
)
@login_required
def study_sessions():
    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        if request.method == "POST":
            course_code = request.form.get(
                "course_code",
                "",
            ).strip().upper()

            meeting_day = request.form.get(
                "meeting_day",
                "",
            )

            meeting_date = request.form.get(
                "meeting_date",
                "",
            )

            meeting_time = request.form.get(
                "meeting_time",
                "",
            )

            location = request.form.get(
                "location",
                "",
            ).strip()

            notes = request.form.get(
                "notes",
                "",
            ).strip()

            if (
                not course_code
                or len(course_code) > 30
                or meeting_day not in DAYS
                or not meeting_date
                or not valid_time(meeting_time)
                or not location
                or len(location) > 255
                or len(notes) > 1000
            ):
                flash(
                    "Enter valid session information.",
                    "danger",
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO study_sessions
                    (
                        creator_id,
                        course_code,
                        meeting_day,
                        meeting_date,
                        meeting_time,
                        location,
                        notes
                    )
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        session["user_id"],
                        course_code,
                        meeting_day,
                        meeting_date,
                        meeting_time,
                        location,
                        notes,
                    ),
                )

                connection.commit()

                flash(
                    "Study session created.",
                    "success",
                )

                return redirect(
                    url_for("member3.study_sessions")
                )

        cursor.execute(
            """
            SELECT
                ss.id,
                ss.creator_id,
                ss.course_code,
                ss.meeting_day,
                ss.meeting_date,
                ss.meeting_time,
                ss.location,
                ss.notes,
                u.name AS creator_name,
                COALESCE(
                    SUM(sr.status = 'Attending'),
                    0
                ) AS attending_count,
                COALESCE(
                    SUM(sr.status = 'Maybe'),
                    0
                ) AS maybe_count,
                COALESCE(
                    SUM(sr.status = 'Not Attending'),
                    0
                ) AS not_attending_count,
                MAX(
                    CASE
                        WHEN sr.user_id = %s
                        THEN sr.status
                        ELSE NULL
                    END
                ) AS current_user_rsvp
            FROM study_sessions ss
            JOIN users u
              ON u.id = ss.creator_id
            LEFT JOIN session_rsvps sr
              ON sr.study_session_id = ss.id
            GROUP BY
                ss.id,
                ss.creator_id,
                ss.course_code,
                ss.meeting_day,
                ss.meeting_date,
                ss.meeting_time,
                ss.location,
                ss.notes,
                u.name
            ORDER BY
                ss.meeting_date,
                ss.meeting_time
            """,
            (session["user_id"],),
        )

        session_items = cursor.fetchall()

        cursor.execute(
            """
            SELECT day, start_time, end_time
            FROM user_availability
            WHERE user_id = %s
            """,
            (session["user_id"],),
        )

        availability_slots = cursor.fetchall()

        for item in session_items:
            item["availability_score"] = (
                calculate_availability_score(
                    item["meeting_day"],
                    str(item["meeting_time"])[:5],
                    availability_slots,
                )
            )

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "study_sessions.html",
        sessions=session_items,
        days=DAYS,
        rsvp_statuses=RSVP_STATUSES,
    )


@member3_bp.route(
    "/study-sessions/<int:study_session_id>/rsvp",
    methods=["POST"],
)
@login_required
def submit_rsvp(study_session_id):
    status = request.form.get("status", "")

    if status not in RSVP_STATUSES:
        flash("Choose a valid RSVP status.", "danger")
        return redirect(
            url_for("member3.study_sessions")
        )

    connection = db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id
            FROM study_sessions
            WHERE id = %s
            """,
            (study_session_id,),
        )

        if not cursor.fetchone():
            flash("Study session not found.", "danger")
            return redirect(
                url_for("member3.study_sessions")
            )

        cursor.execute(
            """
            INSERT INTO session_rsvps
            (
                study_session_id,
                user_id,
                status
            )
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                status = VALUES(status),
                updated_at = CURRENT_TIMESTAMP
            """,
            (
                study_session_id,
                session["user_id"],
                status,
            ),
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    flash("RSVP updated.", "success")

    return redirect(
        url_for("member3.study_sessions")
    )


@member3_bp.route(
    "/study-sessions/<int:study_session_id>/messages",
    methods=["GET", "POST"],
)
@login_required
def session_messages(study_session_id):
    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                ss.id,
                ss.course_code,
                ss.meeting_date,
                ss.meeting_time,
                ss.location,
                ss.creator_id,
                u.name AS creator_name
            FROM study_sessions ss
            JOIN users u
              ON u.id = ss.creator_id
            WHERE ss.id = %s
            """,
            (study_session_id,),
        )

        study_session = cursor.fetchone()

        if not study_session:
            flash("Study session not found.", "danger")
            return redirect(
                url_for("member3.study_sessions")
            )

        if not get_session_access(
            cursor,
            study_session_id,
            session["user_id"],
        ):
            flash(
                "RSVP to this session before using its messages.",
                "warning",
            )
            return redirect(
                url_for("member3.study_sessions")
            )

        if request.method == "POST":
            message_text = request.form.get(
                "message_text",
                "",
            ).strip()

            if (
                not message_text
                or len(message_text) > 1000
            ):
                flash(
                    "Enter a message up to 1000 characters.",
                    "danger",
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO session_messages
                    (
                        study_session_id,
                        user_id,
                        message_text
                    )
                    VALUES (%s, %s, %s)
                    """,
                    (
                        study_session_id,
                        session["user_id"],
                        message_text,
                    ),
                )

                connection.commit()

                flash("Message sent.", "success")

                return redirect(
                    url_for(
                        "member3.session_messages",
                        study_session_id=study_session_id,
                    )
                )

        cursor.execute(
            """
            SELECT
                sm.id,
                sm.message_text,
                sm.created_at,
                u.name AS sender_name
            FROM session_messages sm
            JOIN users u
              ON u.id = sm.user_id
            WHERE sm.study_session_id = %s
            ORDER BY sm.created_at ASC, sm.id ASC
            """,
            (study_session_id,),
        )

        messages = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "session_messages.html",
        study_session=study_session,
        messages=messages,
    )
