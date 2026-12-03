"""Load Member 4 study-space data into MySQL."""

from dotenv import load_dotenv

load_dotenv()

from member4 import db_connection
from member4_data import SPACES


SPACE_FIELDS = (
    "id",
    "name",
    "location",
    "kind",
    "wifi",
    "outlets",
    "quiet",
    "groups",
    "food",
    "reserve",
    "offcampus",
    "noise",
    "seating",
    "hours",
    "eats",
    "blurb",
    "site",
)


def seed_study_spaces():
    connection = db_connection()
    cursor = connection.cursor()

    fields = ", ".join(
        f"`{field}`"
        for field in SPACE_FIELDS
    )

    placeholders = ", ".join(
        ["%s"] * len(SPACE_FIELDS)
    )

    updates = ", ".join(
        f"`{field}` = VALUES(`{field}`)"
        for field in SPACE_FIELDS
        if field != "id"
    )

    sql = f"""
        INSERT INTO study_spaces
        ({fields})
        VALUES ({placeholders})
        ON DUPLICATE KEY UPDATE
        {updates}
    """

    try:
        for space in SPACES:
            values = tuple(
                space[field]
                for field in SPACE_FIELDS
            )

            cursor.execute(
                sql,
                values,
            )

        connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        cursor.close()
        connection.close()

    print(
        f"Loaded {len(SPACES)} study spaces."
    )


if __name__ == "__main__":
    seed_study_spaces()