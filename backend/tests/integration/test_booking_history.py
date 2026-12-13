from decimal import Decimal
import pytest
from app.models import Booking
from app.core.database import create_session_factory
from tests.integration.test_booking_creation import (booking_cleanup, creation_data_cleanup, creation_client, customer,headers,persist_user,signing_secret,persist_event,event_payload)
pytestmark=pytest.mark.usefixtures("user_migrations")


def test_history_returns_only_owner_and_preserves_both_statuses(creation_client,headers,customer,persist_user,persist_event,database_engine):
    other=persist_user("customer")
    original=persist_event()
    with create_session_factory(database_engine).begin() as session:
        for owner,status in [(customer["id"],"confirmed"),(customer["id"],"cancelled"),(other["id"],"confirmed")]:
            session.add(Booking(user_id=owner,event_id=original["id"],ticket_count=1,total_price=Decimal("100.00"),status=status))
    response=creation_client.get("/api/bookings/me",headers=headers)
    assert response.status_code==200
    assert sorted(item["status"] for item in response.json())==["cancelled","confirmed"]
    for item in response.json():
        assert item["event"]["id"]==original["id"]
        assert item["event"]["name"]==original["name"]
        assert item["total_price"]=="100.00" and item["booked_at"]


def test_history_requires_authentication(creation_client):
    assert creation_client.get("/api/bookings/me").status_code==401
