"""Member 4: Study spaces, reviews, reports, and moderation."""

import os
from functools import wraps

import mysql.connector
from flask import (
    Blueprint,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)


member4_bp = Blueprint("member4", __name__)

FLAGS = {
    "wifi": "Wi-Fi",
    "outlets": "Outlets",
    "quiet": "Quiet",
    "groups": "Group-friendly",
    "food": "Food nearby",
    "reserve": "Reservable rooms",
    "offcampus": "Not owned by GSU",
}

SORT_OPTIONS = {
    "name": "s.name ASC",
    "rating": "average_rating DESC, s.name ASC",
    "reviews": "review_count DESC, s.name ASC",
}


def db_connection():
    return mysql.connector.connect(
        host=os.environ.get("MYSQL_HOST", "localhost"),
        port=int(os.environ.get("MYSQL_PORT", "3306")),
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


def is_admin_user():
    """
    The ADMIN_EMAILS environment variable contains a comma-separated
    list of email addresses that may use Member 4 moderation tools.
    """

    if "user_id" not in session:
        return False

    configured_emails = {
        email.strip().lower()
        for email in os.environ.get(
            "ADMIN_EMAILS",
            "",
        ).split(",")
        if email.strip()
    }

    if not configured_emails:
        return False

    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT email
            FROM users
            WHERE id = %s
            """,
            (session["user_id"],),
        )

        user = cursor.fetchone()

    finally:
        cursor.close()
        connection.close()

    return bool(
        user
        and user["email"].lower() in configured_emails
    )


def admin_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.", "warning")
            return redirect(url_for("login"))

        if not is_admin_user():
            abort(403)

        return view(*args, **kwargs)

    return wrapped


@member4_bp.route("/study-spaces")
def study_spaces():
    search_term = request.args.get(
        "q",
        "",
    ).strip()

    selected_flags = [
        key
        for key in FLAGS
        if request.args.get(key) == "1"
    ]

    sort = request.args.get(
        "sort",
        "rating",
    )

    if sort not in SORT_OPTIONS:
        sort = "rating"

    sql = """
        SELECT
            s.id,
            s.name,
            s.location,
            s.kind,
            s.wifi,
            s.outlets,
            s.quiet,
            s.`groups`,
            s.food,
            s.reserve,
            s.offcampus,
            s.noise,
            s.seating,
            s.hours,
            s.eats,
            s.blurb,
            s.site,
            COALESCE(
                AVG(r.rating),
                0
            ) AS average_rating,
            COUNT(r.id) AS review_count
        FROM study_spaces s
        LEFT JOIN reviews r
          ON r.space_id = s.id
        WHERE 1 = 1
    """

    parameters = []

    if search_term:
        sql += """
            AND (
                s.name LIKE %s
                OR s.location LIKE %s
                OR s.kind LIKE %s
                OR s.blurb LIKE %s
                OR s.noise LIKE %s
            )
        """

        search_value = f"%{search_term}%"
        parameters.extend([search_value] * 5)

    for flag in selected_flags:
        sql += f" AND s.`{flag}` = 1"

    sql += """
        GROUP BY
            s.id,
            s.name,
            s.location,
            s.kind,
            s.wifi,
            s.outlets,
            s.quiet,
            s.`groups`,
            s.food,
            s.reserve,
            s.offcampus,
            s.noise,
            s.seating,
            s.hours,
            s.eats,
            s.blurb,
            s.site
    """

    sql += f" ORDER BY {SORT_OPTIONS[sort]}"

    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            sql,
            tuple(parameters),
        )

        spaces = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "study_spaces.html",
        spaces=spaces,
        search_term=search_term,
        selected_flags=selected_flags,
        sort=sort,
        flags=FLAGS,
        is_admin=is_admin_user(),
    )


@member4_bp.route("/study-spaces/<int:space_id>")
def study_space_detail(space_id):
    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                s.*,
                COALESCE(
                    AVG(r.rating),
                    0
                ) AS average_rating,
                COUNT(r.id) AS review_count
            FROM study_spaces s
            LEFT JOIN reviews r
              ON r.space_id = s.id
            WHERE s.id = %s
            GROUP BY s.id
            """,
            (space_id,),
        )

        space = cursor.fetchone()

        if not space:
            abort(404)

        cursor.execute(
            """
            SELECT
                r.id,
                r.user_id,
                r.author,
                r.rating,
                r.text,
                r.created_at
            FROM reviews r
            WHERE r.space_id = %s
            ORDER BY r.created_at DESC, r.id DESC
            """,
            (space_id,),
        )

        reviews = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "study_space_detail.html",
        space=space,
        reviews=reviews,
        flags=FLAGS,
        is_admin=is_admin_user(),
    )


@member4_bp.route(
    "/study-spaces/<int:space_id>/reviews",
    methods=["POST"],
)
@login_required
def add_review(space_id):
    rating = request.form.get(
        "rating",
        "",
    )

    review_text = request.form.get(
        "review_text",
        "",
    ).strip()

    if (
        rating not in {"1", "2", "3", "4", "5"}
        or not review_text
        or len(review_text) > 2000
    ):
        flash(
            "Enter a rating from 1 to 5 and a review.",
            "danger",
        )

        return redirect(
            url_for(
                "member4.study_space_detail",
                space_id=space_id,
            )
        )

    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT id
            FROM study_spaces
            WHERE id = %s
            """,
            (space_id,),
        )

        if not cursor.fetchone():
            abort(404)

        cursor.execute(
            """
            SELECT name
            FROM users
            WHERE id = %s
            """,
            (session["user_id"],),
        )

        user = cursor.fetchone()

        if not user:
            session.clear()
            flash(
                "Please log in again.",
                "warning",
            )

            return redirect(url_for("login"))

        cursor.execute(
            """
            INSERT INTO reviews
            (
                space_id,
                user_id,
                author,
                rating,
                text
            )
            VALUES (%s, %s, %s, %s, %s)
            """,
            (
                space_id,
                session["user_id"],
                user["name"],
                int(rating),
                review_text,
            ),
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    flash("Review submitted.", "success")

    return redirect(
        url_for(
            "member4.study_space_detail",
            space_id=space_id,
        )
    )


@member4_bp.route(
    "/reviews/<int:review_id>/report",
    methods=["POST"],
)
@login_required
def report_review(review_id):
    reason = request.form.get(
        "reason",
        "",
    ).strip()

    if not reason or len(reason) > 500:
        flash(
            "Enter a report reason up to 500 characters.",
            "danger",
        )

        return redirect(
            request.referrer
            or url_for("member4.study_spaces")
        )

    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT id, space_id
            FROM reviews
            WHERE id = %s
            """,
            (review_id,),
        )

        review = cursor.fetchone()

        if not review:
            abort(404)

        cursor.execute(
            """
            INSERT INTO reports
            (
                review_id,
                reporter_id,
                reason
            )
            VALUES (%s, %s, %s)
            ON DUPLICATE KEY UPDATE
                reason = VALUES(reason),
                status = 'open'
            """,
            (
                review_id,
                session["user_id"],
                reason,
            ),
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    flash(
        "The review was reported for moderation.",
        "success",
    )

    return redirect(
        url_for(
            "member4.study_space_detail",
            space_id=review["space_id"],
        )
    )


@member4_bp.route("/study-spaces/admin")
@admin_required
def study_space_admin():
    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT
                p.id,
                p.review_id,
                p.reason,
                p.reporter_id,
                p.created_at,
                r.space_id,
                r.author,
                r.user_id AS review_author_id,
                r.rating,
                r.text,
                s.name AS space_name
            FROM reports p
            JOIN reviews r
              ON r.id = p.review_id
            JOIN study_spaces s
              ON s.id = r.space_id
            WHERE p.status = 'open'
            ORDER BY p.created_at DESC
            """
        )

        reports = cursor.fetchall()

        cursor.execute(
            """
            SELECT
                su.user_id,
                su.reason,
                su.suspended_at,
                u.name,
                u.email
            FROM suspended_users su
            JOIN users u
              ON u.id = su.user_id
            ORDER BY su.suspended_at DESC
            """
        )

        suspended_users = cursor.fetchall()

    finally:
        cursor.close()
        connection.close()

    return render_template(
        "study_space_admin.html",
        reports=reports,
        suspended_users=suspended_users,
    )


@member4_bp.route(
    "/study-spaces/admin/reports/<int:report_id>/<action>",
    methods=["POST"],
)
@admin_required
def moderate_report(report_id, action):
    if action not in {"dismiss", "remove"}:
        abort(404)

    connection = db_connection()
    cursor = connection.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT review_id
            FROM reports
            WHERE id = %s
              AND status = 'open'
            """,
            (report_id,),
        )

        report = cursor.fetchone()

        if not report:
            abort(404)

        if action == "remove":
            cursor.execute(
                """
                DELETE FROM reviews
                WHERE id = %s
                """,
                (report["review_id"],),
            )
        else:
            cursor.execute(
                """
                UPDATE reports
                SET status = 'dismissed'
                WHERE id = %s
                """,
                (report_id,),
            )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    flash("Report handled.", "success")

    return redirect(
        url_for("member4.study_space_admin")
    )


@member4_bp.route(
    "/study-spaces/admin/suspend",
    methods=["POST"],
)
@admin_required
def suspend_user():
    user_id = request.form.get(
        "user_id",
        "",
    ).strip()

    reason = request.form.get(
        "reason",
        "",
    ).strip()

    if (
        not user_id.isdigit()
        or not reason
        or len(reason) > 500
        or int(user_id) == session["user_id"]
    ):
        abort(400)

    connection = db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            INSERT INTO suspended_users
            (
                user_id,
                reason
            )
            VALUES (%s, %s)
            ON DUPLICATE KEY UPDATE
                reason = VALUES(reason),
                suspended_at = CURRENT_TIMESTAMP
            """,
            (
                int(user_id),
                reason,
            ),
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    flash("User suspended.", "success")

    return redirect(
        url_for("member4.study_space_admin")
    )


@member4_bp.route(
    "/study-spaces/admin/unsuspend",
    methods=["POST"],
)
@admin_required
def unsuspend_user():
    user_id = request.form.get(
        "user_id",
        "",
    ).strip()

    if not user_id.isdigit():
        abort(400)

    connection = db_connection()
    cursor = connection.cursor()

    try:
        cursor.execute(
            """
            DELETE FROM suspended_users
            WHERE user_id = %s
            """,
            (int(user_id),),
        )

        connection.commit()

    finally:
        cursor.close()
        connection.close()

    flash("User restored.", "success")

    return redirect(
        url_for("member4.study_space_admin")
    )