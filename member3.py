"""Member 3: Study sessions, RSVP, availability, and messaging."""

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

RSVP_STATUSES = (
    "Attending",
    "Maybe",
    "Not Attending",
)


def db_connection():
    return mysql.connector.connect(
        host=os.environ.get(
            "MYSQL_HOST",
            "localhost",
        ),
        port=int(
            os.environ.get(
                "MYSQL_PORT",
                "3306",
            )
        ),
        user=os.environ.get(
            "MYSQL_USER",
            "root",
        ),
        password=os.environ.get(
            "MYSQL_PASSWORD",
            "",
        ),
        database=os.environ.get(
            "MYSQL_DATABASE",
            "campus_study_finder",
        ),
    )


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash(
                "Please log in first.",
                "warning",
            )

            return redirect(
                url_for("login")
            )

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
    Return 100 when the session falls inside one of the
    logged-in user's availability slots.
    """

    for slot in availability_slots:
        slot_day = slot["day"]
        start_time = str(
            slot["start_time"]
        )[:5]

        end_time = str(
            slot["end_time"]
        )[:5]

        if (
            slot_day == session_day
            and start_time
            <= session_time
            <= end_time
        ):
            return 100

    return 0


def is_group_member(
    cursor,
    group_id,
    user_id,
):
    """
    Return True when the user belongs to the study group.
    """

    cursor.execute(
        """
        SELECT id
        FROM group_members
        WHERE group_id = %s
          AND user_id = %s
        """,
        (
            group_id,
            user_id,
        ),
    )

    return cursor.fetchone() is not None


def get_session_record(
    cursor,
    study_session_id,
):
    cursor.execute(
        """
        SELECT
            ss.id,
            ss.group_id,
            ss.creator_id,
            ss.course_code,
            ss.meeting_day,
            ss.meeting_date,
            ss.meeting_time,
            ss.location,
            ss.notes,
            sg.name AS group_name,
            u.name AS creator_name
        FROM study_sessions ss
        JOIN study_groups sg
          ON sg.id = ss.group_id
        JOIN users u
          ON u.id = ss.creator_id
        WHERE ss.id = %s
        """,
        (study_session_id,),
    )

    return cursor.fetchone()


def get_user_groups(
    cursor,
    user_id,
):
    """
    Return the study groups that the current user belongs to.
    """

    cursor.execute(
        """
        SELECT
            sg.id,
            sg.name,
            sg.course_code
        FROM study_groups sg
        JOIN group_members gm
          ON gm.group_id = sg.id
        WHERE gm.user_id = %s
        ORDER BY
            sg.course_code,
            sg.name
        """,
        (user_id,),
    )

    return cursor.fetchall()


@member3_bp.route(
    "/study-sessions",
    methods=["GET", "POST"],
)
@login_required
def study_sessions():
    connection = db_connection()
    cursor = connection.cursor(
        dictionary=True
    )

    try:
        user_groups = get_user_groups(
            cursor,
            session["user_id"],
        )

        if request.method == "POST":
            try:
                group_id = int(
                    request.form.get(
                        "group_id",
                        "0",
                    )
                )
            except ValueError:
                group_id = 0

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

            valid_group_ids = {
                group["id"]
                for group in user_groups
            }

            invalid = (
                group_id
                not in valid_group_ids
                or not course_code
                or len(course_code) > 30
                or meeting_day not in DAYS
                or not meeting_date
                or not valid_time(
                    meeting_time
                )
                or not location
                or len(location) > 255
                or len(notes) > 1000
            )

            if invalid:
                flash(
                    "Enter valid session information and choose one of your study groups.",
                    "danger",
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO study_sessions
                    (
                        group_id,
                        creator_id,
                        course_code,
                        meeting_day,
                        meeting_date,
                        meeting_time,
                        location,
                        notes
                    )
                    VALUES
                    (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        group_id,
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
                    url_for(
                        "member3.study_sessions"
                    )
                )

        cursor.execute(
            """
            SELECT
                ss.id,
                ss.group_id,
                ss.creator_id,
                ss.course_code,
                ss.meeting_day,
                ss.meeting_date,
                ss.meeting_time,
                ss.location,
                ss.notes,
                sg.name AS group_name,
                u.name AS creator_name,

                COALESCE(
                    SUM(
                        sr.status = 'Attending'
                    ),
                    0
                ) AS attending_count,

                COALESCE(
                    SUM(
                        sr.status = 'Maybe'
                    ),
                    0
                ) AS maybe_count,

                COALESCE(
                    SUM(
                        sr.status = 'Not Attending'
                    ),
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

            JOIN study_groups sg
              ON sg.id = ss.group_id

            JOIN group_members current_member
              ON current_member.group_id
                 = ss.group_id
             AND current_member.user_id
                 = %s

            JOIN users u
              ON u.id = ss.creator_id

            LEFT JOIN session_rsvps sr
              ON sr.study_session_id
                 = ss.id

            GROUP BY
                ss.id,
                ss.group_id,
                ss.creator_id,
                ss.course_code,
                ss.meeting_day,
                ss.meeting_date,
                ss.meeting_time,
                ss.location,
                ss.notes,
                sg.name,
                u.name

            ORDER BY
                ss.meeting_date,
                ss.meeting_time
            """,
            (
                session["user_id"],
                session["user_id"],
            ),
        )

        session_items = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                day,
                start_time,
                end_time
            FROM user_availability
            WHERE user_id = %s
            """,
            (session["user_id"],),
        )

        availability_slots = (
            cursor.fetchall()
        )

        for item in session_items:
            item[
                "availability_score"
            ] = calculate_availability_score(
                item["meeting_day"],
                str(
                    item["meeting_time"]
                )[:5],
                availability_slots,
            )

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "study_sessions.html",
        sessions=session_items,
        user_groups=user_groups,
        days=DAYS,
        rsvp_statuses=RSVP_STATUSES,
    )


@member3_bp.route(
    "/study-sessions/<int:study_session_id>/rsvp",
    methods=["POST"],
)
@login_required
def submit_rsvp(study_session_id):
    status = request.form.get(
        "status",
        "",
    )

    if status not in RSVP_STATUSES:
        flash(
            "Choose a valid RSVP status.",
            "danger",
        )

        return redirect(
            url_for(
                "member3.study_sessions"
            )
        )

    connection = db_connection()
    cursor = connection.cursor(
        dictionary=True
    )

    try:
        study_session = get_session_record(
            cursor,
            study_session_id,
        )

        if not study_session:
            flash(
                "Study session not found.",
                "danger",
            )

            return redirect(
                url_for(
                    "member3.study_sessions"
                )
            )

        if not is_group_member(
            cursor,
            study_session["group_id"],
            session["user_id"],
        ):
            flash(
                "Only members of this study group may RSVP.",
                "danger",
            )

            return redirect(
                url_for(
                    "member3.study_sessions"
                )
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
                updated_at
                    = CURRENT_TIMESTAMP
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

    flash(
        "RSVP updated.",
        "success",
    )

    return redirect(
        url_for(
            "member3.study_sessions"
        )
    )


@member3_bp.route(
    "/study-sessions/<int:study_session_id>/messages",
    methods=["GET", "POST"],
)
@login_required
def session_messages(study_session_id):
    connection = db_connection()
    cursor = connection.cursor(
        dictionary=True
    )

    try:
        study_session = get_session_record(
            cursor,
            study_session_id,
        )

        if not study_session:
            flash(
                "Study session not found.",
                "danger",
            )

            return redirect(
                url_for(
                    "member3.study_sessions"
                )
            )

        if not is_group_member(
            cursor,
            study_session["group_id"],
            session["user_id"],
        ):
            flash(
                "Only members of this study group may access its messages.",
                "danger",
            )

            return redirect(
                url_for(
                    "member3.study_sessions"
                )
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

                flash(
                    "Message sent.",
                    "success",
                )

                return redirect(
                    url_for(
                        "member3.session_messages",
                        study_session_id=(
                            study_session_id
                        ),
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
            ORDER BY
                sm.created_at ASC,
                sm.id ASC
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