import unittest
from unittest.mock import patch

from flask import Flask

import member4
from member4_data import (
    SPACES,
    average,
    search,
    space_reviews,
    stars,
)


REVIEWS = [
    {
        "space_id": 1,
        "author": "A",
        "rating": 5,
        "text": "Great",
        "flagged": False,
    },
    {
        "space_id": 1,
        "author": "B",
        "rating": 3,
        "text": "Okay",
        "flagged": False,
    },
    {
        "space_id": 4,
        "author": "C",
        "rating": 2,
        "text": "Loud",
        "flagged": False,
    },
]


class Member4DataTests(unittest.TestCase):

    def test_space_ids_are_unique(self):
        ids = [
            space["id"]
            for space in SPACES
        ]

        self.assertEqual(
            len(ids),
            len(set(ids)),
        )

    def test_every_space_has_required_fields(self):
        required = {
            "id",
            "name",
            "location",
            "kind",
            "noise",
            "seating",
            "hours",
            "eats",
            "blurb",
            "site",
        } | set(member4.FLAGS)

        for space in SPACES:
            self.assertTrue(
                required.issubset(space),
            )

    def test_search_is_case_insensitive(self):
        results = search(
            "LIBRARY SOUTH",
            reviews=REVIEWS,
        )

        names = [
            space["name"]
            for space in results
        ]

        self.assertIn(
            "Library South",
            names,
        )

    def test_multiple_filters_must_match(self):
        results = search(
            "",
            ["offcampus", "quiet"],
            reviews=REVIEWS,
        )

        self.assertEqual(
            [
                space["name"]
                for space in results
            ],
            ["Atlanta-Fulton Central Library"],
        )

    def test_average_rating(self):
        self.assertEqual(
            average(REVIEWS, 1),
            4.0,
        )

        self.assertEqual(
            average(REVIEWS, 99),
            0.0,
        )

    def test_space_reviews_are_filtered(self):
        self.assertEqual(
            len(space_reviews(REVIEWS, 1)),
            2,
        )

        self.assertEqual(
            len(space_reviews(REVIEWS, 4)),
            1,
        )

    def test_stars_output(self):
        self.assertEqual(
            stars(4),
            "★★★★☆",
        )

        self.assertEqual(
            stars(0),
            "☆☆☆☆☆",
        )


class Member4RouteTests(unittest.TestCase):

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
            member4.member4_bp
        )

        self.client = self.app.test_client()

    @patch("member4.db_connection")
    def test_invalid_sort_defaults_to_rating(
        self,
        mocked_connection,
    ):
        cursor = (
            mocked_connection.return_value
            .cursor.return_value
        )

        cursor.fetchall.return_value = []

        response = self.client.get(
            "/study-spaces?sort=invalid"
        )

        self.assertEqual(
            response.status_code,
            200,
        )

    def test_guest_review_redirects_to_login(self):
        response = self.client.post(
            "/study-spaces/1/reviews",
            data={
                "rating": "5",
                "review_text": "Great space",
            },
        )

        self.assertEqual(
            response.status_code,
            302,
        )

    def test_guest_admin_redirects_to_login(self):
        response = self.client.get(
            "/study-spaces/admin"
        )

        self.assertEqual(
            response.status_code,
            302,
        )


if __name__ == "__main__":
    unittest.main()