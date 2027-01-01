import pytest
from httpx import ASGITransport, AsyncClient

from forgeops.api import create_app
from forgeops.config import Settings


@pytest.fixture
def anyio_backend() -> str:
    return "asyncio"


@pytest.mark.anyio
async def test_api_inventory_lifecycle_and_validation(tmp_path):
    database_path = tmp_path / "api.sqlite3"
    app = create_app(Settings(database_path=database_path))
    assert not database_path.exists()

    async with app.router.lifespan_context(app):
        assert database_path.exists()
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            health = await client.get("/health")
            environment = await client.post("/environments", json={"name": "demo"})
            service = await client.post(
                "/services",
                json={"name": "sample-api", "environment": "demo"},
            )

            assert health.status_code == 200
            assert environment.status_code == 201
            assert service.status_code == 201
            assert service.json()["state"] == "stopped"

            duplicate = await client.post(
                "/services",
                json={"name": "sample-api", "environment": "demo"},
            )
            missing_environment = await client.post(
                "/services",
                json={"name": "worker", "environment": "unknown"},
            )
            invalid_state = await client.patch(
                f"/services/{service.json()['id']}/status",
                json={"state": "unknown"},
            )

            assert duplicate.status_code == 409
            assert missing_environment.status_code == 404
            assert invalid_state.status_code == 422

            changed = await client.patch(
                f"/services/{service.json()['id']}/status",
                json={"state": "running"},
            )
            exported = await client.get("/inventory")

            assert changed.status_code == 200
            assert changed.json()["state"] == "running"
            assert exported.json()["services"][0]["state"] == "running"


@pytest.mark.anyio
async def test_api_returns_not_found_for_unknown_service(tmp_path):
    app = create_app(Settings(database_path=tmp_path / "api.sqlite3"))

    async with app.router.lifespan_context(app):
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            response = await client.patch(
                "/services/00000000-0000-0000-0000-000000000001/status",
                json={"state": "failed"},
            )

    assert response.status_code == 404
