"""Tests for monitor/system.py — Z-score anomaly, CORAL heartbeat, trend prediction."""
import pytest

from prometheus_x.monitor.system import (
    Alert,
    AlertLevel,
    CORALHeartbeat,
    MonitorSystem,
    ProactiveAlertManager,
    ZScoreAnomalyDetector,
    TrendPredictor,
)


class TestZScoreAnomaly:
    def test_normal_values_no_alert(self):
        det = ZScoreAnomalyDetector(z_threshold=3.0)
        for _ in range(50):
            alerts = det.update("cpu", 50.0)
        assert len(alerts) == 0

    def test_anomaly_detected(self):
        det = ZScoreAnomalyDetector(z_threshold=2.0)
        for _ in range(50):
            det.update("cpu", 50.0)
        alerts = det.update("cpu", 200.0)
        assert len(alerts) > 0
        assert any(a.level == AlertLevel.CRITICAL for a in alerts)

    def test_monotonic_increase(self):
        det = ZScoreAnomalyDetector()
        for i in range(15):
            alerts = det.update("mem", float(i))
        assert any("Monotonic increase" in a.message for a in alerts)


class TestCORALHeartbeat:
    """Intent: Reflect→Consolidate→Redirect cycle."""

    def test_reflect_stores_note(self):
        coral = CORALHeartbeat(consolidation_interval=100)
        coral.reflect("task1", "success", insights=["insight_a"])
        assert len(coral._notes) == 1

    def test_consolidate_creates_skills(self):
        coral = CORALHeartbeat(consolidation_interval=3)
        for i in range(5):
            coral.reflect(f"task_{i}", "success", insights=["common_insight"])
        assert len(coral._skills) > 0

    def test_redirect_on_low_success(self):
        coral = CORALHeartbeat()
        for _ in range(5):
            coral.reflect("task", "failure")
        result = coral.redirect(0.3)
        assert result is not None
        assert result["action"] == "redirect"


class TestTrendPredictor:
    def test_predict_returns_none_for_few_points(self):
        tp = TrendPredictor()
        tp.record("cpu", 50.0)
        assert tp.predict("cpu") is None

    def test_predict_with_enough_data(self):
        tp = TrendPredictor()
        import time
        for i in range(20):
            tp._history["cpu"] = tp._history.get("cpu", [])
            tp._history["cpu"].append((time.time() + i * 100, 50.0 + i))
        result = tp.predict("cpu")
        assert result is not None
        assert result.predicted_value > 50.0


class TestMonitorSystem:
    def test_record_metric(self):
        ms = MonitorSystem()
        ms.record_metric("test", 1.0)
        health = ms.get_health()
        assert "coral_notes" in health

    def test_alert_callback_receives_alerts(self):
        """ProactiveAlertManager should deliver alerts to callbacks."""
        ms = MonitorSystem()
        received = []
        ms.alerts.register(AlertLevel.CRITICAL, lambda a: received.append(a))
        from prometheus_x.monitor.system import Alert
        ms.alerts.fire(Alert(level=AlertLevel.CRITICAL, message="test", metric="x", value=1.0))
        assert len(received) == 1

    def test_coral_redirect_returns_none_when_healthy(self):
        """CORAL redirect should return None when success rate is high."""
        coral = CORALHeartbeat()
        for i in range(5):
            coral.reflect(f"task_{i}", "success")
        result = coral.redirect(0.8)
        assert result is None


class TestProactiveAlertManager:
    """Intent: Alert callbacks fire correctly, level filtering works."""

    def test_fire_callback_called(self):
        pam = ProactiveAlertManager()
        called = []
        pam.register(AlertLevel.CRITICAL, lambda a: called.append(a))
        alert = Alert(level=AlertLevel.CRITICAL, message="test", metric="cpu", value=99.0)
        pam.fire(alert)
        assert len(called) == 1
        assert called[0].metric == "cpu"

    def test_fire_wrong_level_no_callback(self):
        pam = ProactiveAlertManager()
        called = []
        pam.register(AlertLevel.WARNING, lambda a: called.append(a))
        pam.fire(Alert(level=AlertLevel.CRITICAL, message="test", metric="mem", value=80.0))
        assert len(called) == 0

    def test_get_recent_by_level(self):
        pam = ProactiveAlertManager()
        pam.fire(Alert(level=AlertLevel.CRITICAL, message="c1", metric="a", value=1))
        pam.fire(Alert(level=AlertLevel.WARNING, message="w1", metric="b", value=2))
        pam.fire(Alert(level=AlertLevel.CRITICAL, message="c2", metric="c", value=3))
        criticals = pam.get_recent(level=AlertLevel.CRITICAL)
        assert len(criticals) == 2
        assert all(a.level == AlertLevel.CRITICAL for a in criticals)

    def test_callback_exception_does_not_crash(self):
        pam = ProactiveAlertManager()
        pam.register(AlertLevel.CRITICAL, lambda a: 1 / 0)
        pam.fire(Alert(level=AlertLevel.CRITICAL, message="err", metric="x", value=0))
        assert len(pam._alerts) == 1

    def test_get_recent_limit(self):
        pam = ProactiveAlertManager()
        for i in range(10):
            pam.fire(Alert(level=AlertLevel.INFO, message=f"m{i}", metric="t", value=i))
        recent = pam.get_recent(limit=3)
        assert len(recent) == 3


class TestCORALRedirect:
    """Intent: CORAL redirect detects stagnation and suggests strategies."""

    def test_redirect_returns_none_when_healthy(self):
        coral = CORALHeartbeat()
        for i in range(5):
            coral.reflect(f"task_{i}", "success")
        result = coral.redirect(0.8)
        assert result is None

    def test_redirect_detects_low_success_rate(self):
        coral = CORALHeartbeat()
        for _ in range(5):
            coral.reflect("task", "failure")
        result = coral.redirect(0.5)
        assert result is not None
        assert result["action"] == "redirect"

    def test_redirect_major_rethink_very_low_fitness(self):
        coral = CORALHeartbeat()
        for _ in range(5):
            coral.reflect("task", "failure")
        result = coral.redirect(0.1)
        assert result["strategy"] == "major_rethink"

    def test_redirect_returns_none_with_few_notes(self):
        coral = CORALHeartbeat()
        coral.reflect("task", "failure")
        result = coral.redirect(0.1)
        assert result is None

    def test_redirect_reduce_scope(self):
        coral = CORALHeartbeat()
        for _ in range(4):
            coral.reflect("task", "failure")
        coral.reflect("task", "success")
        result = coral.redirect(0.35)
        assert result is not None
        assert result["strategy"] == "reduce_scope"
