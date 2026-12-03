"""Member 2: Study groups, membership, and recommendations."""

import os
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
from mysql.connector import IntegrityError

from member2_matching import (
    calculate_compatibility,
    has_available_capacity,
    sort_recommendations,
)


member2_bp = Blueprint("member2", __name__)

STUDY_STYLES = (
    "Quiet",
    "Discussion",
    "Problem-solving",
)

MEETING_FORMATS = (
    "In-person",
    "Online",
    "Either",
)

GROUP_SIZES = (
    "Small",
    "Medium",
    "Large",
)

RECOMMENDATION_RESPONSES = (
    "Interested",
    "Pass",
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


def availability_text(day, start_time, end_time):
    """
    Convert a saved availability record into readable text.
    """

    start = str(start_time)[:5]
    end = str(end_time)[:5]

    return f"{day} {start}-{end}"


def get_group(cursor, group_id):
    cursor.execute(
        """
        SELECT
            sg.id,
            sg.creator_id,
            sg.name,
            sg.course_code,
            sg.description,
            sg.study_style,
            sg.meeting_format,
            sg.preferred_group_size,
            sg.max_capacity,
            sg.created_at,
            u.name AS creator_name,
            COUNT(gm.id) AS member_count
        FROM study_groups sg
        JOIN users u
          ON u.id = sg.creator_id
        LEFT JOIN group_members gm
          ON gm.group_id = sg.id
        WHERE sg.id = %s
        GROUP BY
            sg.id,
            sg.creator_id,
            sg.name,
            sg.course_code,
            sg.description,
            sg.study_style,
            sg.meeting_format,
            sg.preferred_group_size,
            sg.max_capacity,
            sg.created_at,
            u.name
        """,
        (group_id,),
    )

    return cursor.fetchone()


def get_group_availability(
    cursor,
    group_id,
):
    cursor.execute(
        """
        SELECT availability_text
        FROM group_availability
        WHERE group_id = %s
        ORDER BY availability_text
        """,
        (group_id,),
    )

    return [
        item["availability_text"]
        for item in cursor.fetchall()
    ]


def get_student_preferences(
    cursor,
    user_id,
):
    cursor.execute(
        """
        SELECT
            study_style,
            meeting_type,
            group_size
        FROM study_preferences
        WHERE user_id = %s
        """,
        (user_id,),
    )

    saved = cursor.fetchone() or {}

    cursor.execute(
        """
        SELECT
            day,
            start_time,
            end_time
        FROM user_availability
        WHERE user_id = %s
        ORDER BY day, start_time
        """,
        (user_id,),
    )

    availability = [
        availability_text(
            item["day"],
            item["start_time"],
            item["end_time"],
        )
        for item in cursor.fetchall()
    ]

    return {
        "study_style": saved.get(
            "study_style"
        ),
        "meeting_format": saved.get(
            "meeting_type"
        ),
        "preferred_group_size": saved.get(
            "group_size"
        ),
        "availability": availability,
    }


@member2_bp.route(
    "/study-groups",
    methods=["GET", "POST"],
)
@login_required
def study_groups():
    connection = db_connection()
    cursor = connection.cursor(
        dictionary=True
    )

    try:
        if request.method == "POST":
            name = request.form.get(
                "name",
                "",
            ).strip()

            course_code = request.form.get(
                "course_code",
                "",
            ).strip().upper()

            description = request.form.get(
                "description",
                "",
            ).strip()

            study_style = request.form.get(
                "study_style",
                "",
            )

            meeting_format = request.form.get(
                "meeting_format",
                "",
            )

            preferred_group_size = (
                request.form.get(
                    "preferred_group_size",
                    "",
                )
            )

            availability_values = [
                value.strip()
                for value in request.form.getlist(
                    "availability"
                )
                if value.strip()
            ]

            try:
                max_capacity = int(
                    request.form.get(
                        "max_capacity",
                        "0",
                    )
                )
            except ValueError:
                max_capacity = 0

            invalid = (
                not name
                or len(name) > 150
                or not course_code
                or len(course_code) > 30
                or len(description) > 1000
                or study_style
                not in STUDY_STYLES
                or meeting_format
                not in MEETING_FORMATS
                or preferred_group_size
                not in GROUP_SIZES
                or not 2 <= max_capacity <= 50
                or not availability_values
                or any(
                    len(value) > 100
                    for value
                    in availability_values
                )
            )

            if invalid:
                flash(
                    "Enter valid information for every group field.",
                    "danger",
                )
            else:
                cursor.execute(
                    """
                    INSERT INTO study_groups
                    (
                        creator_id,
                        name,
                        course_code,
                        description,
                        study_style,
                        meeting_format,
                        preferred_group_size,
                        max_capacity
                    )
                    VALUES
                    (%s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        session["user_id"],
                        name,
                        course_code,
                        description,
                        study_style,
                        meeting_format,
                        preferred_group_size,
                        max_capacity,
                    ),
                )

                group_id = cursor.lastrowid

                cursor.execute(
                    """
                    INSERT INTO group_members
                    (
                        group_id,
                        user_id
                    )
                    VALUES (%s, %s)
                    """,
                    (
                        group_id,
                        session["user_id"],
                    ),
                )

                for value in availability_values:
                    cursor.execute(
                        """
                        INSERT INTO group_availability
                        (
                            group_id,
                            availability_text
                        )
                        VALUES (%s, %s)
                        """,
                        (
                            group_id,
                            value,
                        ),
                    )

                connection.commit()

                flash(
                    "Study group created.",
                    "success",
                )

                return redirect(
                    url_for(
                        "member2.study_groups"
                    )
                )

        search_course = request.args.get(
            "course",
            "",
        ).strip().upper()

        available_only = (
            request.args.get(
                "available_only"
            )
            == "1"
        )

        sql = """
            SELECT
                sg.id,
                sg.creator_id,
                sg.name,
                sg.course_code,
                sg.description,
                sg.study_style,
                sg.meeting_format,
                sg.preferred_group_size,
                sg.max_capacity,
                sg.created_at,
                u.name AS creator_name,
                COUNT(gm.id) AS member_count,
                MAX(
                    CASE
                        WHEN gm.user_id = %s
                        THEN 1
                        ELSE 0
                    END
                ) AS current_user_member
            FROM study_groups sg
            JOIN users u
              ON u.id = sg.creator_id
            LEFT JOIN group_members gm
              ON gm.group_id = sg.id
            WHERE 1 = 1
        """

        parameters = [
            session["user_id"]
        ]

        if search_course:
            sql += """
                AND sg.course_code LIKE %s
            """

            parameters.append(
                f"%{search_course}%"
            )

        sql += """
            GROUP BY
                sg.id,
                sg.creator_id,
                sg.name,
                sg.course_code,
                sg.description,
                sg.study_style,
                sg.meeting_format,
                sg.preferred_group_size,
                sg.max_capacity,
                sg.created_at,
                u.name
        """

        if available_only:
            sql += """
                HAVING COUNT(gm.id)
                    < sg.max_capacity
            """

        sql += """
            ORDER BY
                sg.course_code,
                sg.name
        """

        cursor.execute(
            sql,
            tuple(parameters),
        )

        groups = cursor.fetchall()

        for group in groups:
            group["has_space"] = (
                has_available_capacity(
                    group["member_count"],
                    group["max_capacity"],
                )
            )

            group["availability"] = (
                get_group_availability(
                    cursor,
                    group["id"],
                )
            )

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "study_groups.html",
        groups=groups,
        search_course=search_course,
        available_only=available_only,
        study_styles=STUDY_STYLES,
        meeting_formats=MEETING_FORMATS,
        group_sizes=GROUP_SIZES,
    )


@member2_bp.route(
    "/study-groups/<int:group_id>/join",
    methods=["POST"],
)
@login_required
def join_group(group_id):
    connection = db_connection()
    cursor = connection.cursor(
        dictionary=True
    )

    try:
        group = get_group(
            cursor,
            group_id,
        )

        if not group:
            flash(
                "Study group not found.",
                "danger",
            )

            return redirect(
                url_for(
                    "member2.study_groups"
                )
            )

        cursor.execute(
            """
            SELECT id
            FROM group_members
            WHERE group_id = %s
              AND user_id = %s
            """,
            (
                group_id,
                session["user_id"],
            ),
        )

        if cursor.fetchone():
            flash(
                "You are already a member of this group.",
                "warning",
            )

        elif not has_available_capacity(
            group["member_count"],
            group["max_capacity"],
        ):
            flash(
                "This study group is full.",
                "danger",
            )

        else:
            cursor.execute(
                """
                INSERT INTO group_members
                (
                    group_id,
                    user_id
                )
                VALUES (%s, %s)
                """,
                (
                    group_id,
                    session["user_id"],
                ),
            )

            connection.commit()

            flash(
                "You joined the study group.",
                "success",
            )

    finally:
        cursor.close()
        connection.close()

    return redirect(
        url_for("member2.study_groups")
    )


@member2_bp.route(
    "/study-groups/<int:group_id>/leave",
    methods=["POST"],
)
@login_required
def leave_group(group_id):
    connection = db_connection()
    cursor = connection.cursor(
        dictionary=True
    )

    try:
        group = get_group(
            cursor,
            group_id,
        )

        if not group:
            flash(
                "Study group not found.",
                "danger",
            )

        elif (
            group["creator_id"]
            == session["user_id"]
        ):
            flash(
                "The group creator cannot leave the group.",
                "warning",
            )

        else:
            cursor.execute(
                """
                DELETE FROM group_members
                WHERE group_id = %s
                  AND user_id = %s
                """,
                (
                    group_id,
                    session["user_id"],
                ),
            )

            connection.commit()

            if cursor.rowcount:
                flash(
                    "You left the study group.",
                    "success",
                )
            else:
                flash(
                    "You were not a member of this group.",
                    "warning",
                )

    finally:
        cursor.close()
        connection.close()

    return redirect(
        url_for("member2.study_groups")
    )


@member2_bp.route(
    "/study-groups/recommendations",
)
@login_required
def recommendations():
    connection = db_connection()
    cursor = connection.cursor(
        dictionary=True
    )

    try:
        student = get_student_preferences(
            cursor,
            session["user_id"],
        )

        search_course = request.args.get(
            "course",
            "",
        ).strip().upper()

        cursor.execute(
            """
            SELECT course_code
            FROM user_courses
            WHERE user_id = %s
            ORDER BY course_code
            """,
            (session["user_id"],),
        )

        student_courses = [
            item["course_code"]
            for item in cursor.fetchall()
        ]

        if search_course:
            selected_courses = [
                search_course
            ]
        else:
            selected_courses = (
                student_courses
            )

        if selected_courses:
            placeholders = ", ".join(
                ["%s"]
                * len(selected_courses)
            )

            sql = f"""
                SELECT
                    sg.id,
                    sg.creator_id,
                    sg.name,
                    sg.course_code,
                    sg.description,
                    sg.study_style,
                    sg.meeting_format,
                    sg.preferred_group_size,
                    sg.max_capacity,
                    u.name AS creator_name,
                    COUNT(gm.id)
                        AS member_count,
                    MAX(
                        CASE
                            WHEN gm.user_id = %s
                            THEN 1
                            ELSE 0
                        END
                    ) AS current_user_member,
                    MAX(
                        CASE
                            WHEN rr.user_id = %s
                            THEN rr.response
                            ELSE NULL
                        END
                    ) AS current_response
                FROM study_groups sg
                JOIN users u
                  ON u.id = sg.creator_id
                LEFT JOIN group_members gm
                  ON gm.group_id = sg.id
                LEFT JOIN recommendation_responses rr
                  ON rr.group_id = sg.id
                WHERE sg.course_code IN
                    ({placeholders})
                GROUP BY
                    sg.id,
                    sg.creator_id,
                    sg.name,
                    sg.course_code,
                    sg.description,
                    sg.study_style,
                    sg.meeting_format,
                    sg.preferred_group_size,
                    sg.max_capacity,
                    u.name
            """

            cursor.execute(
                sql,
                tuple(
                    [
                        session["user_id"],
                        session["user_id"],
                    ]
                    + selected_courses
                ),
            )

            groups = cursor.fetchall()

        else:
            groups = []

        recommendations_list = []

        for group in groups:
            group_preferences = {
                "course": (
                    group["course_code"]
                ),
                "study_style": (
                    group["study_style"]
                ),
                "meeting_format": (
                    group["meeting_format"]
                ),
                "preferred_group_size": (
                    group[
                        "preferred_group_size"
                    ]
                ),
                "availability": (
                    get_group_availability(
                        cursor,
                        group["id"],
                    )
                ),
            }

            student_preferences = {
                **student,
                "course": (
                    group["course_code"]
                    if group["course_code"]
                    in selected_courses
                    else ""
                ),
            }

            group[
                "compatibility_score"
            ] = calculate_compatibility(
                student_preferences,
                group_preferences,
            )

            group["has_space"] = (
                has_available_capacity(
                    group["member_count"],
                    group["max_capacity"],
                )
            )

            group["availability"] = (
                group_preferences[
                    "availability"
                ]
            )

            recommendations_list.append(
                group
            )

        recommendations_list = (
            sort_recommendations(
                recommendations_list
            )
        )

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "group_recommendations.html",
        recommendations=(
            recommendations_list
        ),
        student_courses=student_courses,
        search_course=search_course,
    )


@member2_bp.route(
    "/study-groups/<int:group_id>/response",
    methods=["POST"],
)
@login_required
def recommendation_response(group_id):
    response = request.form.get(
        "response",
        "",
    )

    if (
        response
        not in RECOMMENDATION_RESPONSES
    ):
        flash(
            "Choose Interested or Pass.",
            "danger",
        )

        return redirect(
            url_for(
                "member2.recommendations"
            )
        )

    connection = db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            SELECT id
            FROM study_groups
            WHERE id = %s
            """,
            (group_id,),
        )

        if not cursor.fetchone():
            flash(
                "Study group not found.",
                "danger",
            )

            return redirect(
                url_for(
                    "member2.recommendations"
                )
            )

        try:
            cursor.execute(
                """
                INSERT INTO recommendation_responses
                (
                    group_id,
                    user_id,
                    response
                )
                VALUES (%s, %s, %s)
                ON DUPLICATE KEY UPDATE
                    response = VALUES(response),
                    updated_at = CURRENT_TIMESTAMP
                """,
                (
                    group_id,
                    session["user_id"],
                    response,
                ),
            )

            connection.commit()

        except IntegrityError:
            connection.rollback()
            raise

    finally:
        cursor.close()
        connection.close()

    flash(
        f"Recommendation marked as {response}.",
        "success",
    )

    return redirect(
        url_for("member2.recommendations")
    )