import unittest
from unittest.mock import Mock

from member3 import (
    RSVP_STATUSES,
    calculate_availability_score,
    is_group_member,
    valid_time,
)


class Member3Tests(unittest.TestCase):

    def test_exact_availability_match(self):
        slots = [
            {
                "day": "Wednesday",
                "start_time": "16:00:00",
                "end_time": "18:00:00",
            }
        ]

        score = calculate_availability_score(
            "Wednesday",
            "17:00",
            slots,
        )

        self.assertEqual(
            score,
            100,
        )

    def test_availability_does_not_match_day(self):
        slots = [
            {
                "day": "Tuesday",
                "start_time": "16:00:00",
                "end_time": "18:00:00",
            }
        ]

        score = calculate_availability_score(
            "Wednesday",
            "17:00",
            slots,
        )

        self.assertEqual(
            score,
            0,
        )

    def test_availability_does_not_match_time(self):
        slots = [
            {
                "day": "Wednesday",
                "start_time": "08:00:00",
                "end_time": "10:00:00",
            }
        ]

        score = calculate_availability_score(
            "Wednesday",
            "17:00",
            slots,
        )

        self.assertEqual(
            score,
            0,
        )

    def test_valid_time(self):
        self.assertTrue(
            valid_time("17:30")
        )

        self.assertFalse(
            valid_time("29:90")
        )

        self.assertFalse(
            valid_time("")
        )

    def test_rsvp_statuses(self):
        self.assertEqual(
            RSVP_STATUSES,
            (
                "Attending",
                "Maybe",
                "Not Attending",
            ),
        )

    def test_group_member_is_allowed(self):
        cursor = Mock()

        cursor.fetchone.return_value = {
            "id": 1,
        }

        result = is_group_member(
            cursor,
            group_id=7,
            user_id=12,
        )

        self.assertTrue(result)

        cursor.execute.assert_called_once_with(
            """
        SELECT id
        FROM group_members
        WHERE group_id = %s
          AND user_id = %s
        """,
            (
                7,
                12,
            ),
        )

    def test_nonmember_is_blocked(self):
        cursor = Mock()

        cursor.fetchone.return_value = None

        result = is_group_member(
            cursor,
            group_id=7,
            user_id=99,
        )

        self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()