"""Compatibility matching logic for study-group recommendations."""


def normalize(value):
    """
    Convert values to lowercase text so values such as
    'Online' and 'online' are treated as equal.
    """

    if value is None:
        return ""

    return str(value).strip().lower()


def normalize_availability(values):
    """
    Convert availability values into a normalized set.
    """

    if not values:
        return set()

    return {
        normalize(value)
        for value in values
        if normalize(value)
    }


def calculate_compatibility(
    student_preferences,
    group_preferences,
):
    """
    Calculate compatibility using the five factors from
    Member 2's original matching algorithm:

    1. Course
    2. Study style
    3. Meeting format
    4. Preferred group size
    5. Availability

    Each matching factor is worth 20 points.
    """

    matches = 0
    total_factors = 5

    student_course = normalize(
        student_preferences.get("course")
    )

    group_course = normalize(
        group_preferences.get("course")
    )

    if student_course and student_course == group_course:
        matches += 1

    student_style = normalize(
        student_preferences.get("study_style")
    )

    group_style = normalize(
        group_preferences.get("study_style")
    )

    if student_style and student_style == group_style:
        matches += 1

    student_meeting = normalize(
        student_preferences.get("meeting_format")
    )

    group_meeting = normalize(
        group_preferences.get("meeting_format")
    )

    if (
        student_meeting
        and student_meeting == group_meeting
    ):
        matches += 1

    student_size = normalize(
        student_preferences.get(
            "preferred_group_size"
        )
    )

    group_size = normalize(
        group_preferences.get(
            "preferred_group_size"
        )
    )

    if student_size and student_size == group_size:
        matches += 1

    student_availability = normalize_availability(
        student_preferences.get("availability")
    )

    group_availability = normalize_availability(
        group_preferences.get("availability")
    )

    if student_availability.intersection(
        group_availability
    ):
        matches += 1

    return round(
        (matches / total_factors) * 100,
        2,
    )


def has_available_capacity(
    member_count,
    max_capacity,
):
    """
    Return True when another student can join the group.
    """

    try:
        member_count = int(member_count)
        max_capacity = int(max_capacity)
    except (TypeError, ValueError):
        return False

    return (
        max_capacity > 0
        and member_count < max_capacity
    )


def sort_recommendations(groups):
    """
    Return recommendations from highest to lowest
    compatibility score.
    """

    return sorted(
        groups,
        key=lambda group: group.get(
            "compatibility_score",
            0,
        ),
        reverse=True,
    )