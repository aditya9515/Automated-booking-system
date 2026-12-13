from datetime import timedelta
from decimal import Decimal
from concurrent.futures import ThreadPoolExecutor
import time
import pytest
from sqlalchemy import event,select,text,update
from sqlalchemy.orm import Session
from app.models import Booking,Event
from app.core.database import create_session_factory
from tests.integration.test_booking_creation import (booking_cleanup,creation_data_cleanup,creation_client,customer,headers,persist_user,signing_secret,persist_event,event_payload,database_now)
pytestmark=pytest.mark.usefixtures("user_migrations")

@pytest.fixture
def reserved(database_engine,customer,persist_event,database_now):
    original=persist_event(starts_at=database_now+timedelta(days=1),seats_available=3)
    with create_session_factory(database_engine).begin() as session:
        booking=Booking(user_id=customer["id"],event_id=original["id"],ticket_count=2,total_price=Decimal("2501"),status="confirmed")
        session.add(booking);session.flush()
        return original,booking.id


def test_owner_cancellation_restores_once(creation_client,headers,reserved,database_engine):
    original,identifier=reserved
    response=creation_client.post(f"/api/bookings/{identifier}/cancel",headers=headers)
    assert response.status_code==200 and response.json()["status"]=="cancelled"
    assert creation_client.post(f"/api/bookings/{identifier}/cancel",headers=headers).status_code==409
    with create_session_factory(database_engine)() as session:
        assert session.get(Event,original["id"]).seats_available==5
        assert session.get(Booking,identifier).total_price==Decimal("2501")

@pytest.mark.parametrize("failure",["owner","past","rollback"])
def test_cancellation_rejections_preserve_both_records(creation_client,headers,reserved,database_engine,persist_user,database_now,failure):
    original,identifier=reserved
    with database_engine.begin() as connection:
        if failure=="owner": connection.execute(update(Booking).where(Booking.id==identifier).values(user_id=persist_user("customer")["id"]))
        if failure=="past": connection.execute(update(Event).where(Event.id==original["id"]).values(starts_at=database_now-timedelta(days=1)))
    def fail(session): session.execute(text("SELECT 1/0"))
    if failure=="rollback": event.listen(Session,"before_commit",fail)
    try:
        response=creation_client.post(f"/api/bookings/{identifier}/cancel",headers=headers)
    finally:
        if failure=="rollback": event.remove(Session,"before_commit",fail)
    assert response.status_code=={"owner":403,"past":409,"rollback":500}[failure]
    with create_session_factory(database_engine)() as session:
        assert session.get(Booking,identifier).status=="confirmed"
        assert session.get(Event,original["id"]).seats_available==3
    assert creation_client.app.state.database_engine.pool.checkedout()==0


def test_booked_events_cannot_be_deleted_or_rescheduled_and_capacity_is_reserved(creation_client,reserved,persist_user,signing_secret,event_payload,database_engine):
    from app.core.security import create_access_token
    original,identifier=reserved
    admin=persist_user("admin")
    auth={"Authorization":"Bearer "+create_access_token(admin["id"],signing_secret=signing_secret.get_secret_value())}
    assert creation_client.delete(f"/api/events/{original['id']}",headers=auth).status_code==409
    payload={key:value for key,value in event_payload.items() if key!="seats_available"}
    payload["starts_at"]="2040-01-01T00:00:00Z"
    assert creation_client.put(f"/api/events/{original['id']}",json=payload,headers=auth).status_code==409
    assert creation_client.post(f"/api/events/{original['id']}/add-seats",json={"seats":2147483644},headers=auth).status_code==409


@pytest.mark.parametrize("expire",[False,True])
def test_concurrent_cancellation_locks_event_first_and_uses_fresh_time(database_engine,reserved,customer,expire):
    from app.services.bookings import cancel_booking,BookingConflict
    original,identifier=reserved
    factory=create_session_factory(database_engine)
    attempts=[]
    def notice(connection,cursor,statement,parameters,context,many):
        if "FOR UPDATE" in statement and "events" in statement:
            attempts.append(connection.scalar(text("SELECT pg_backend_pid()")))
    def cancel():
        try: return cancel_booking(factory,customer["id"],identifier)
        except BookingConflict: return None
    with database_engine.connect() as holder:
        transaction=holder.begin()
        holder.execute(select(Event).where(Event.id==original["id"]).with_for_update())
        event.listen(database_engine,"before_cursor_execute",notice)
        try:
            with ThreadPoolExecutor(max_workers=2) as executor:
                futures=[executor.submit(cancel) for _ in range(2)]
                try:
                    deadline=time.monotonic()+10
                    while len(set(attempts))<2:
                        assert time.monotonic()<deadline
                        time.sleep(.01)
                    for pid in attempts:
                        assert holder.scalar(text("SELECT cardinality(pg_blocking_pids(:pid))"),{"pid":pid})>0
                    if expire: holder.execute(update(Event).where(Event.id==original["id"]).values(starts_at=text("clock_timestamp() - interval '1 second'")))
                finally: transaction.commit()
                results=[future.result(timeout=15) for future in futures]
        finally: event.remove(database_engine,"before_cursor_execute",notice)
    assert sum(result is not None for result in results)==(0 if expire else 1)
    with factory() as session:
        assert session.get(Event,original["id"]).seats_available==(3 if expire else 5)
