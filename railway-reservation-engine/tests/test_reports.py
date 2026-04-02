import pytest
from unittest.mock import patch, MagicMock
from decimal import Decimal
from app.services.report_service import ReportService

@patch("app.services.report_service.db.session.execute")
def test_dashboard_aggregates(mock_execute, app):
    """Test dashboard aggregates logic"""
    mock_result = MagicMock()
    mock_result.mappings().fetchone.return_value = {
        "bookings_today": 10,
        "revenue_today": 500.0,
        "total_trains": 5,
        "total_passengers": 20
    }
    mock_execute.return_value = mock_result

    with app.app_context():
        stats = ReportService.get_dashboard_stats()
        assert stats["bookings_today"] == 10
        assert stats["revenue_today"] == 500.0
        assert stats["total_trains"] == 5
        assert stats["total_passengers"] == 20

@patch("app.services.report_service.db.session.execute")
def test_occupancy_arithmetic(mock_execute, app):
    """Test occupancy report correctness"""
    mock_result = MagicMock()
    mock_result.mappings().fetchall.return_value = [
        {"train_number": "123", "train_name": "Test", "class_name": "Sleeper", "departure_date": "2026-05-01", "total_seats": 100, "confirmed_bookings": 50, "occupancy_pct": 50.0}
    ]
    mock_execute.return_value = mock_result

    with app.app_context():
        results = ReportService.get_occupancy_report()
        assert isinstance(results, list)
        assert len(results) == 1
        assert results[0]["occupancy_pct"] == 50.0

@patch("app.services.report_service.db.session.execute")
def test_revenue_grouping(mock_execute, app):
    """Test revenue grouping correctness"""
    mock_result = MagicMock()
    mock_result.mappings().fetchall.return_value = [
        {"class_name": "Sleeper", "booking_count": 5, "total_revenue": 1000.0}
    ]
    mock_execute.return_value = mock_result

    with app.app_context():
        results = ReportService.get_revenue_report()
        assert isinstance(results, list)
        assert len(results) == 1
        assert results[0]["class_name"] == "Sleeper"
        assert results[0]["total_revenue"] == 1000.0

@patch("app.services.report_service.db.session.execute")
def test_booking_report_filter(mock_execute, app):
    """Test booking report filter correctness"""
    mock_result = MagicMock()
    mock_result.mappings().fetchall.return_value = [
        {"booking_id": 1, "class_id": 1, "train_id": 1}
    ]
    mock_execute.return_value = mock_result

    with app.app_context():
        results = ReportService.get_booking_report(class_id=1)
        assert isinstance(results, list)
        assert results[0]["class_id"] == 1
        
        # Verify the where clause builder
        args, kwargs = mock_execute.call_args
        sql_query = str(args[0])
        assert "cc.class_id = :class_id" in sql_query
