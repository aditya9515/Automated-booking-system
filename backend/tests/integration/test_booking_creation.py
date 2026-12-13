from datetime import timedelta
import pytest
from sqlalchemy import select, event, text, func
from sqlalchemy.orm import Session
from app.models import Event, Booking
from app.core.database import create_session_factory
from app.core.security import create_access_token
from tests.integration.test_event_listing import (creation_client, creation_data_cleanup, persist_user, signing_secret, persist_event, event_payload, database_now)
from tests.integration.event_concurrency import run_contending_updates

pytestmark = pytest.mark.usefixtures("user_migrations")

@pytest.fixture(autouse=True)
def booking_cleanup(database_engine, creation_data_cleanup):
    yield
    with database_engine.begin() as connection:
        connection.execute(Booking.__table__.delete())

@pytest.fixture
def customer(persist_user):
    return persist_user("customer")

@pytest.fixture
def headers(customer, signing_secret):
    return {"Authorization":"Bearer " + create_access_token(customer["id"], signing_secret=signing_secret.get_secret_value())}


def test_booking_persists_price_and_deducts_seats(creation_client, headers, customer, persist_event, database_now, database_engine):
    original = persist_event(starts_at=database_now+timedelta(days=1), seats_available=5)
    response=creation_client.post(f"/api/events/{original['id']}/book",json={"tickets":2},headers=headers)
    assert response.status_code==201
    body=response.json()
    assert body["ticket_count"]==2 and body["total_price"]=="2501.00" and body["status"]=="confirmed"
    with create_session_factory(database_engine)() as session:
        assert session.get(Event,original["id"]).seats_available==3
        assert session.get(Booking,body["id"]).user_id==customer["id"]

@pytest.mark.parametrize("quantity",[0,True,1.5,2147483648])
def test_invalid_quantities(creation_client, headers, persist_event, quantity):
    original=persist_event()
    assert creation_client.post(f"/api/events/{original['id']}/book",json={"tickets":quantity},headers=headers).status_code==422

@pytest.mark.parametrize("past",[False,True])
def test_booking_rejects_unavailable_or_past(creation_client, headers, persist_event,database_now,database_engine,past):
    original=persist_event(seats_available=1,starts_at=database_now+timedelta(days=-1 if past else 1))
    response=creation_client.post(f"/api/events/{original['id']}/book",json={"tickets":2},headers=headers)
    assert response.status_code==409
    with create_session_factory(database_engine)() as session:
        assert session.get(Event,original["id"]).seats_available==1


def test_booking_requires_authentication(creation_client,persist_event):
    original=persist_event()
    assert creation_client.post(f"/api/events/{original['id']}/book",json={"tickets":1}).status_code==401


def test_booking_failure_rolls_back_seats(creation_client,headers,persist_event,database_now,database_engine):
    original=persist_event(starts_at=database_now+timedelta(days=1),seats_available=5)
    def fail(session):
        session.execute(text("SELECT 1/0"))
    event.listen(Session,"before_commit",fail)
    try:
        response=creation_client.post(f"/api/events/{original['id']}/book",json={"tickets":2},headers=headers)
    finally:
        event.remove(Session,"before_commit",fail)
    assert response.status_code==500
    with create_session_factory(database_engine)() as session:
        assert session.get(Event,original["id"]).seats_available==5
        assert session.scalar(select(func.count()).select_from(Booking))==0


def test_concurrent_booking_cannot_oversell(database_engine,customer,persist_event,database_now):
    from app.services.bookings import book_tickets, BookingConflict
    original=persist_event(starts_at=database_now+timedelta(days=1),seats_available=5)
    factory=create_session_factory(database_engine)
    def reserve():
        try:
            return book_tickets(factory,customer["id"],original["id"],tickets=4)
        except BookingConflict:
            return None
    results=run_contending_updates(database_engine,reserve,reserve)
    assert sum(result is not None for result in results)==1
    with factory() as session:
        assert session.get(Event,original["id"]).seats_available==1
        assert session.scalar(select(func.count()).select_from(Booking))==1
