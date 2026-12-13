from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
import time
import pytest
from sqlalchemy import select,text,update,delete,event,func
from app.models import Booking,Event
from app.core.database import create_session_factory
from tests.integration.test_booking_creation import (booking_cleanup,creation_data_cleanup,creation_client,customer,persist_user,signing_secret,persist_event,event_payload,database_now)
pytestmark=pytest.mark.usefixtures("user_migrations")

@pytest.mark.parametrize("change",["reschedule","delete"])
def test_waiting_booking_observes_committed_event_changes(database_engine,customer,persist_event,database_now,change):
    from app.services.bookings import book_tickets,BookingConflict,BookingNotFound
    original=persist_event(starts_at=database_now+timedelta(days=1),seats_available=5)
    factory=create_session_factory(database_engine)
    attempts=[]
    def notice(connection,cursor,statement,parameters,context,many):
        if statement.startswith("UPDATE events"):
            attempts.append(connection.scalar(text("SELECT pg_backend_pid()")))
    def reserve():
        try: return book_tickets(factory,customer["id"],original["id"],tickets=1)
        except (BookingConflict,BookingNotFound): return None
    with database_engine.connect() as holder:
        transaction=holder.begin()
        holder.execute(select(Event).where(Event.id==original["id"]).with_for_update())
        event.listen(database_engine,"before_cursor_execute",notice)
        try:
            with ThreadPoolExecutor(max_workers=1) as executor:
                future=executor.submit(reserve)
                try:
                    deadline=time.monotonic()+10
                    while not attempts or not holder.scalar(text("SELECT cardinality(pg_blocking_pids(:pid))"),{"pid":attempts[0]}):
                        assert time.monotonic()<deadline
                        time.sleep(.01)
                    if change=="delete": holder.execute(delete(Event).where(Event.id==original["id"]))
                    else: holder.execute(update(Event).where(Event.id==original["id"]).values(starts_at=text("clock_timestamp() - interval '1 second'")))
                finally: transaction.commit()
                assert future.result(timeout=15) is None
        finally: event.remove(database_engine,"before_cursor_execute",notice)
    with factory() as session:
        assert session.scalar(select(func.count()).select_from(Booking))==0
        if change=="reschedule": assert session.get(Event,original["id"]).seats_available==5
