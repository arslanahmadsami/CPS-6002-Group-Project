"""Print a booking as JSON for the end-to-end tests.

Usage: python cypress/support/find_booking.py ASSET_TAG ["User name"]
Prints null if there is no such booking.
"""

import json
import sys

from app import create_app
from app.models import Booking, Equipment, User


def find_booking(asset_tag, user_name=""):
    query = Booking.query.join(Booking.equipment).filter(Equipment.asset_tag == asset_tag)
    if user_name:
        query = query.join(Booking.user).filter(User.name == user_name)
    booking = query.order_by(Booking.id).first()
    if booking is None:
        return None
    return {
        "id": booking.id,
        "status": booking.status,
        "date": booking.start_time.date().isoformat(),
        "start": booking.start_time.strftime("%H:%M"),
        "end": booking.end_time.strftime("%H:%M"),
    }


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        print(json.dumps(find_booking(*sys.argv[1:3])))
