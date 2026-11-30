"""Controlled publication boundary for detailed Professor Insights.

A structurally valid report is not evidence of privacy approval.
No detailed report is published until independent contributor
verification and a trusted approval process are implemented.
"""

from insights_approved_schema import validate_approved_report
from insights_privacy import build_private_insights


def publish_approved_report(report, weeks=4):
    """Validate a candidate but do not authorize publication."""

    if type(weeks) is not int or weeks not in (4, 8, 12, 26):
        raise ValueError("Unsupported reporting period")

    if report is not None:
        validated = validate_approved_report(report)

        if validated["weeks_requested"] != weeks:
            raise ValueError("Reporting period mismatch")

    # The trusted approval source is not configured yet.
    # Never return caller-supplied report content.
    return build_private_insights(weeks)
