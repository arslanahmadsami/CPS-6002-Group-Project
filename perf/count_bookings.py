"""Count active bookings for one piece of equipment at one time tomorrow.

Used after the double-booking test: R2.4 allows at most one.
Run from the project folder:  python -m perf.count_bookings [ASSET_TAG] [START]
"""

import sys
from datetime import date, datetime, timedelta

from app import create_app
from app.models import Booking, Equipment


def count_active(asset_tag, start):
    return (
        Booking.query.join(Booking.equipment)
        .filter(
            Equipment.asset_tag == asset_tag,
            Booking.start_time == start,
            Booking.status == "active",
        )
        .count()
    )


if __name__ == "__main__":
    tag = sys.argv[1] if len(sys.argv) > 1 else "PSU-001"
    start_text = sys.argv[2] if len(sys.argv) > 2 else "14:00"
    hour, minute = (int(part) for part in start_text.split(":"))
    tomorrow = date.today() + timedelta(days=1)
    start = datetime(tomorrow.year, tomorrow.month, tomorrow.day, hour, minute)
    app = create_app()
    with app.app_context():
        count = count_active(tag, start)
        print(f"{tag} on {start:%Y-%m-%d} at {start:%H:%M}: {count} active booking(s)")
