from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
import time

from sqlalchemy import event, text
from sqlalchemy.sql.dml import Update


def run_contending_updates(engine, first, second):
    rendezvous = Barrier(2)
    first_updated = Event()
    release_update = Event()
    backend_ids = {}
    winners = []

    def is_event_update(context):
        return (
            context.compiled is not None
            and isinstance(context.compiled.statement, Update)
            and context.compiled.statement.table.name == "events"
        )

    def before(connection, cursor, statement, parameters, context, many):
        if is_event_update(context):
            backend_ids[connection] = connection.scalar(text("SELECT pg_backend_pid()"))
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            rendezvous.wait(timeout=10)

    def after(connection, cursor, statement, parameters, context, many):
        if is_event_update(context):
            winners.append(backend_ids[connection])
            first_updated.set()
            assert release_update.wait(timeout=15), "Timed out releasing first update"

    event.listen(engine, "before_cursor_execute", before)
    event.listen(engine, "after_cursor_execute", after)
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(operation) for operation in (first, second)]
            try:
                assert first_updated.wait(timeout=10), "Neither update reached PostgreSQL"
                assert len(set(backend_ids.values())) == 2
                winner = winners[0]
                loser = next(pid for pid in backend_ids.values() if pid != winner)
                deadline = time.monotonic() + 5
                with engine.connect() as observer:
                    while winner not in observer.scalar(
                        text("SELECT pg_blocking_pids(:pid)"), {"pid": loser}
                    ):
                        assert time.monotonic() < deadline, "No PostgreSQL lock wait observed"
                        time.sleep(0.01)
            finally:
                release_update.set()
            return [future.result(timeout=10) for future in futures]
    finally:
        release_update.set()
        event.remove(engine, "before_cursor_execute", before)
        event.remove(engine, "after_cursor_execute", after)
