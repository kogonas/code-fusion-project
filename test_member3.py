import unittest

from member3 import (
    RSVP_STATUSES,
    calculate_availability_score,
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

        self.assertEqual(score, 100)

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

        self.assertEqual(score, 0)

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

        self.assertEqual(score, 0)

    def test_valid_time(self):
        self.assertTrue(valid_time("17:30"))
        self.assertFalse(valid_time("29:90"))

    def test_rsvp_statuses(self):
        self.assertIn("Attending", RSVP_STATUSES)
        self.assertIn("Maybe", RSVP_STATUSES)
        self.assertIn(
            "Not Attending",
            RSVP_STATUSES,
        )


if __name__ == "__main__":
    unittest.main()