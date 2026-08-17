"""
Tests for restocking API endpoints (demand restock fields, restock orders).
"""
import pytest


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Reset the in-memory restock order list before each test so tests are independent."""
    import main
    main.restock_orders.clear()
    yield
    main.restock_orders.clear()


@pytest.fixture
def sample_restock_request():
    """A valid restock order request that fits within its budget."""
    return {
        "budget": 20000,
        "items": [
            {"sku": "WDG-001", "name": "Industrial Widget Type A", "quantity": 100, "unit_cost": 42.5, "lead_time_days": 10},
            {"sku": "GSK-203", "name": "High-Temperature Gasket", "quantity": 200, "unit_cost": 12.75, "lead_time_days": 7},
        ],
    }


class TestDemandRestockFields:
    """Test suite for the restocking fields on demand forecasts."""

    def test_demand_forecasts_include_restock_fields(self, client):
        """Every forecast exposes unit_cost, lead_time_days and stock_on_hand."""
        response = client.get("/api/demand")
        assert response.status_code == 200

        for forecast in response.json():
            assert forecast["unit_cost"] is not None and forecast["unit_cost"] > 0
            assert forecast["lead_time_days"] is not None and forecast["lead_time_days"] > 0
            assert forecast["stock_on_hand"] is not None and forecast["stock_on_hand"] >= 0


class TestRestockOrderEndpoints:
    """Test suite for restock order endpoints."""

    def test_get_restock_orders_empty(self, client):
        """Test listing restock orders when none have been submitted."""
        response = client.get("/api/restock-orders")
        assert response.status_code == 200
        assert response.json() == []

    def test_create_restock_order(self, client, sample_restock_request):
        """Test submitting a valid restock order."""
        response = client.post("/api/restock-orders", json=sample_restock_request)
        assert response.status_code == 201

        order = response.json()
        assert order["id"] == "1"
        assert order["order_number"].startswith("RST-")
        assert order["order_number"].endswith("-0001")
        assert order["status"] == "Submitted"
        assert order["budget"] == 20000
        # 100 * 42.5 + 200 * 12.75
        assert order["total_value"] == 6800.0
        assert len(order["items"]) == 2
        assert "submitted_at" in order
        assert "expected_delivery" in order

    def test_lead_time_is_longest_item_lead_time(self, client, sample_restock_request):
        """The order lead time is the max of its item lead times, and expected_delivery is offset by it."""
        from datetime import datetime

        response = client.post("/api/restock-orders", json=sample_restock_request)
        assert response.status_code == 201

        order = response.json()
        assert order["lead_time_days"] == 10

        submitted = datetime.fromisoformat(order["submitted_at"])
        expected = datetime.fromisoformat(order["expected_delivery"])
        assert (expected - submitted).days == 10

    def test_created_order_appears_in_list(self, client, sample_restock_request):
        """Submitted orders are returned by the list endpoint."""
        client.post("/api/restock-orders", json=sample_restock_request)
        client.post("/api/restock-orders", json=sample_restock_request)

        response = client.get("/api/restock-orders")
        assert response.status_code == 200

        orders = response.json()
        assert len(orders) == 2
        numbers = {o["order_number"] for o in orders}
        assert len(numbers) == 2

    def test_reject_order_over_budget(self, client, sample_restock_request):
        """An order whose total exceeds the budget is rejected."""
        sample_restock_request["budget"] = 100
        response = client.post("/api/restock-orders", json=sample_restock_request)
        assert response.status_code == 422
        assert "budget" in response.json()["detail"].lower()

    def test_reject_empty_order(self, client):
        """An order with no items is rejected."""
        response = client.post("/api/restock-orders", json={"budget": 1000, "items": []})
        assert response.status_code == 422

    def test_reject_non_positive_quantity(self, client, sample_restock_request):
        """An order with a zero quantity line is rejected."""
        sample_restock_request["items"][0]["quantity"] = 0
        response = client.post("/api/restock-orders", json=sample_restock_request)
        assert response.status_code == 422

    def test_reject_malformed_request(self, client):
        """Missing required fields fail Pydantic validation."""
        response = client.post("/api/restock-orders", json={"items": [{"sku": "X"}]})
        assert response.status_code == 422
