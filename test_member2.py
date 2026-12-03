import unittest

from flask import Flask

import member2
from member2_matching import (
    calculate_compatibility,
    has_available_capacity,
    normalize,
    normalize_availability,
    sort_recommendations,
)


class Member2MatchingTests(unittest.TestCase):

    def test_all_five_factors_match(self):
        student = {
            "course": "CSC 4350",
            "study_style": "Discussion",
            "meeting_format": "Online",
            "preferred_group_size": "Small",
            "availability": [
                "Monday 15:00-17:00",
            ],
        }

        group = {
            "course": "CSC 4350",
            "study_style": "Discussion",
            "meeting_format": "Online",
            "preferred_group_size": "Small",
            "availability": [
                "Monday 15:00-17:00",
            ],
        }

        self.assertEqual(
            calculate_compatibility(
                student,
                group,
            ),
            100.0,
        )

    def test_three_of_five_factors_match(self):
        student = {
            "course": "CSC 4350",
            "study_style": "Quiet",
            "meeting_format": "Online",
            "preferred_group_size": "Small",
            "availability": [
                "Monday 15:00-17:00",
            ],
        }

        group = {
            "course": "CSC 4350",
            "study_style": "Discussion",
            "meeting_format": "In-person",
            "preferred_group_size": "Small",
            "availability": [
                "Monday 15:00-17:00",
            ],
        }

        self.assertEqual(
            calculate_compatibility(
                student,
                group,
            ),
            60.0,
        )

    def test_no_preferences_match(self):
        student = {
            "course": "CSC 4350",
            "study_style": "Quiet",
            "meeting_format": "Online",
            "preferred_group_size": "Small",
            "availability": [
                "Monday 15:00-17:00",
            ],
        }

        group = {
            "course": "CSC 4220",
            "study_style": "Discussion",
            "meeting_format": "In-person",
            "preferred_group_size": "Large",
            "availability": [
                "Tuesday 14:00-16:00",
            ],
        }

        self.assertEqual(
            calculate_compatibility(
                student,
                group,
            ),
            0.0,
        )

    def test_values_are_case_insensitive(self):
        self.assertEqual(
            normalize(" Online "),
            "online",
        )

        self.assertEqual(
            normalize_availability(
                [
                    "Monday 15:00-17:00",
                    "MONDAY 15:00-17:00",
                ]
            ),
            {
                "monday 15:00-17:00",
            },
        )

    def test_group_with_space_has_capacity(self):
        self.assertTrue(
            has_available_capacity(
                3,
                5,
            )
        )

    def test_full_group_has_no_capacity(self):
        self.assertFalse(
            has_available_capacity(
                5,
                5,
            )
        )

    def test_invalid_capacity_returns_false(self):
        self.assertFalse(
            has_available_capacity(
                "invalid",
                5,
            )
        )

    def test_recommendations_sort_highest_first(self):
        groups = [
            {
                "name": "Low Match",
                "compatibility_score": 40,
            },
            {
                "name": "High Match",
                "compatibility_score": 100,
            },
            {
                "name": "Medium Match",
                "compatibility_score": 60,
            },
        ]

        sorted_groups = sort_recommendations(
            groups
        )

        self.assertEqual(
            [
                group["name"]
                for group in sorted_groups
            ],
            [
                "High Match",
                "Medium Match",
                "Low Match",
            ],
        )


class Member2RouteTests(unittest.TestCase):

    def setUp(self):
        self.app = Flask(__name__)

        self.app.config.update(
            TESTING=True,
            SECRET_KEY="test-key",
        )

        @self.app.route("/login")
        def login():
            return "Login"

        @self.app.route("/dashboard")
        def dashboard():
            return "Dashboard"

        self.app.register_blueprint(
            member2.member2_bp
        )

        self.client = self.app.test_client()

    def test_guest_cannot_open_study_groups(self):
        response = self.client.get(
            "/study-groups"
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertIn(
            "/login",
            response.headers["Location"],
        )

    def test_guest_cannot_open_recommendations(self):
        response = self.client.get(
            "/study-groups/recommendations"
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertIn(
            "/login",
            response.headers["Location"],
        )

    def test_guest_cannot_join_group(self):
        response = self.client.post(
            "/study-groups/1/join"
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertIn(
            "/login",
            response.headers["Location"],
        )

    def test_guest_cannot_leave_group(self):
        response = self.client.post(
            "/study-groups/1/leave"
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertIn(
            "/login",
            response.headers["Location"],
        )

    def test_guest_cannot_submit_response(self):
        response = self.client.post(
            "/study-groups/1/response",
            data={
                "response": "Interested",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

        self.assertIn(
            "/login",
            response.headers["Location"],
        )


if __name__ == "__main__":
    unittest.main()