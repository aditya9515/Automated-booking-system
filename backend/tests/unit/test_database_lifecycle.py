from fastapi.testclient import TestClient

from app import dependencies, main


def test_one_engine_and_session_factory_are_reused_until_application_shutdown(
    monkeypatch,
):
    monkeypatch.setenv(
        "DATABASE_URL",
        "postgresql+psycopg://booking_test_user:synthetic_unused_password"
        "@127.0.0.1:5432/booking_test",
    )
    monkeypatch.delenv("JWT_SIGNING_SECRET", raising=False)
    engines, factories, disposed = [], [], []
    build_engine = dependencies.create_database_engine
    build_factory = dependencies.create_session_factory

    def record_engine(url):
        engine = build_engine(url)
        dispose = engine.dispose

        def record_disposal(*args, **kwargs):
            disposed.append(engine)
            return dispose(*args, **kwargs)

        monkeypatch.setattr(engine, "dispose", record_disposal)
        engines.append(engine)
        return engine

    def record_factory(engine):
        factory = build_factory(engine)
        factories.append(factory)
        return factory

    monkeypatch.setattr(dependencies, "create_database_engine", record_engine)
    monkeypatch.setattr(dependencies, "create_session_factory", record_factory)
    with TestClient(main.app) as client:
        for _ in range(2):
            response = client.post(
                "/api/auth/register",
                json={"email": "not-an-email", "password": "Synthetic-valid-password!"},
            )
            assert response.status_code == 422
        assert len(engines) == 1
        assert len(factories) == 1
        assert disposed == []

    assert disposed == engines
