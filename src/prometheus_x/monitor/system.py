"""Prometheus X — Monitor System

Z-score anomaly + trend prediction + CORAL heartbeat + proactive alerting.
Sources: CIP_Hermes_v2 monitor/ + Prometheus V8 coral_heartbeat.py.
"""

from __future__ import annotations

import math
import time
from collections import Counter
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable

from prometheus_x.core.constants import (
    ANOMALY_WINDOW_SIZE,
    ANOMALY_Z_THRESHOLD,
    MONOTONIC_WINDOW,
    TREND_MIN_SAMPLES,
)


# ---------------------------------------------------------------------------
# Z-Score Anomaly Detection (from CIP_Hermes_v2 monitor/anomaly_detector.py:75-90)
# ---------------------------------------------------------------------------

class AlertLevel(Enum):
    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"
    EMERGENCY = "emergency"


@dataclass
class Alert:
    level: AlertLevel
    message: str
    metric: str
    value: float
    timestamp: float = field(default_factory=time.time)


class ZScoreAnomalyDetector:
    """Z-score statistical anomaly + monotonic pattern detection."""

    def __init__(self, z_threshold: float = ANOMALY_Z_THRESHOLD, window_size: int = ANOMALY_WINDOW_SIZE) -> None:
        self._z_threshold = z_threshold
        self._window_size = window_size
        self._values: dict[str, list[float]] = {}

    def update(self, metric: str, value: float) -> list[Alert]:
        """Update a metric value and return any anomaly alerts."""
        if metric not in self._values:
            self._values[metric] = []
        self._values[metric].append(value)
        if len(self._values[metric]) > self._window_size:
            self._values[metric] = self._values[metric][-self._window_size:]

        alerts = []
        vals = self._values[metric]
        if len(vals) < 10:
            return alerts

        # Use historical values EXCLUDING current to avoid self-pollution
        historical = vals[:-1]
        mean = sum(historical) / len(historical)
        std = math.sqrt(sum((v - mean) ** 2 for v in historical) / len(historical))
        if std == 0:
            # All historical values identical — any different value is anomalous
            if abs(value - mean) > 0:
                alerts.append(Alert(
                    level=AlertLevel.CRITICAL,
                    message=f"Z-score anomaly: {metric}={value:.3f} (constant baseline={mean:.3f})",
                    metric=metric, value=value,
                ))
            return alerts

        z = abs(value - mean) / std
        if z > self._z_threshold:
            alerts.append(Alert(
                level=AlertLevel.CRITICAL,
                message=f"Z-score anomaly: {metric}={value:.3f} (z={z:.2f})",
                metric=metric, value=value,
            ))

        # Monotonic pattern detection (10-point window)
        if len(vals) >= MONOTONIC_WINDOW:
            last10 = vals[-MONOTONIC_WINDOW:]
            increasing = all(last10[i] < last10[i + 1] for i in range(MONOTONIC_WINDOW - 1))
            decreasing = all(last10[i] > last10[i + 1] for i in range(MONOTONIC_WINDOW - 1))
            if increasing:
                alerts.append(Alert(
                    level=AlertLevel.WARNING,
                    message=f"Monotonic increase detected in {metric}",
                    metric=metric, value=value,
                ))
            elif decreasing:
                alerts.append(Alert(
                    level=AlertLevel.WARNING,
                    message=f"Monotonic decrease detected in {metric}",
                    metric=metric, value=value,
                ))

        return alerts


# ---------------------------------------------------------------------------
# Trend Extrapolation Predictor (from CIP_Hermes_v2 monitor/predictor.py:134-142)
# ---------------------------------------------------------------------------

@dataclass
class TrendPrediction:
    metric: str
    current_value: float
    predicted_value: float
    confidence: float
    time_horizon_hours: float
    recommended_action: str


class TrendPredictor:
    """Linear trend extrapolation with confidence estimation."""

    def __init__(self) -> None:
        self._history: dict[str, list[tuple[float, float]]] = {}  # metric → [(timestamp, value)]

    def record(self, metric: str, value: float) -> None:
        """Record a metric data point for trend prediction."""
        if metric not in self._history:
            self._history[metric] = []
        self._history[metric].append((time.time(), value))
        # Keep last 1000 points
        if len(self._history[metric]) > 1000:
            self._history[metric] = self._history[metric][-1000:]

    def predict(self, metric: str, horizon_hours: float = 1.0) -> TrendPrediction | None:
        """Predict future metric value using linear trend extrapolation."""
        history = self._history.get(metric, [])
        if len(history) < TREND_MIN_SAMPLES:
            return None

        # Simple linear regression
        n = len(history)
        sum_x = sum(t for t, _ in history)
        sum_y = sum(v for _, v in history)
        sum_xy = sum(t * v for t, v in history)
        sum_x2 = sum(t * t for t, _ in history)

        denom = n * sum_x2 - sum_x * sum_x
        if denom == 0:
            return None

        slope = (n * sum_xy - sum_x * sum_y) / denom
        intercept = (sum_y - slope * sum_x) / n

        current_time = history[-1][0]
        predicted = slope * (current_time + horizon_hours * 3600) + intercept

        # R² confidence
        mean_y = sum_y / n
        ss_res = sum((v - (slope * t + intercept)) ** 2 for t, v in history)
        ss_tot = sum((v - mean_y) ** 2 for _, v in history)
        r_squared = 1 - ss_res / ss_tot if ss_tot > 0 else 0

        # Recommended action
        current = history[-1][1]
        if predicted < current * 0.7:
            action = "investigate_decline"
        elif predicted > current * 1.3:
            action = "investigate_spike"
        else:
            action = "normal"

        return TrendPrediction(
            metric=metric,
            current_value=current,
            predicted_value=predicted,
            confidence=max(0, r_squared),
            time_horizon_hours=horizon_hours,
            recommended_action=action,
        )


# ---------------------------------------------------------------------------
# CORAL Heartbeat (from Prometheus V8 coral_heartbeat.py)
# Based on arXiv 2604.01658
# ---------------------------------------------------------------------------

@dataclass
class ReflectionNote:
    task: str
    outcome: str  # "success" | "failure"
    insights: list[str] = field(default_factory=list)
    mistakes: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)


@dataclass
class ConsolidatedSkill:
    name: str
    description: str
    source_notes: list[str] = field(default_factory=list)
    confidence: float = 0.5


class CORALHeartbeat:
    """3-step self-reflection cycle: Reflect → Consolidate → Redirect."""

    def __init__(self, consolidation_interval: int = 10) -> None:
        self._consolidation_interval = consolidation_interval
        self._notes: list[ReflectionNote] = []
        self._skills: list[ConsolidatedSkill] = []
        self._task_count = 0
        self._last_consolidation = 0

    def reflect(self, task: str, outcome: str, insights: list[str] | None = None,
                mistakes: list[str] | None = None, improvements: list[str] | None = None) -> None:
        """Heartbeat 1: Write reflection note."""
        note = ReflectionNote(
            task=task, outcome=outcome,
            insights=insights or [], mistakes=mistakes or [], improvements=improvements or [],
        )
        self._notes.append(note)
        self._task_count += 1

        if self._task_count - self._last_consolidation >= self._consolidation_interval:
            self.consolidate()

    def consolidate(self) -> list[ConsolidatedSkill]:
        """Heartbeat 2: Merge notes into reusable skills."""
        success_notes = [n for n in self._notes if n.outcome == "success"]
        if len(success_notes) < 3:
            return []

        # Extract common insights
        all_insights = [i for n in success_notes for i in n.insights]
        common = Counter(all_insights).most_common(3)

        new_skills = []
        for insight, count in common:
            if count >= 2:
                skill = ConsolidatedSkill(
                    name=f"insight_{len(self._skills)}",
                    description=insight,
                    source_notes=[n.task for n in success_notes],
                    confidence=min(1.0, count / len(success_notes)),
                )
                self._skills.append(skill)
                new_skills.append(skill)

        self._last_consolidation = self._task_count
        return new_skills

    def redirect(self, current_fitness: float) -> dict | None:
        """Heartbeat 3: Detect stagnation → strategy shift based on fitness trend."""
        if len(self._notes) < 5:
            return None

        recent = self._notes[-5:]
        success_rate = sum(1 for n in recent if n.outcome == "success") / len(recent)

        # Stagnation: low success rate OR fitness below threshold
        is_stagnant = success_rate < 0.4 or current_fitness < 0.3

        if is_stagnant:
            # Choose strategy based on fitness level
            if current_fitness < 0.2:
                strategy = "major_rethink"  # Very low fitness: fundamental change needed
            elif success_rate < 0.2:
                strategy = "seek_help"  # Very low success: get external input
            elif current_fitness < 0.4:
                strategy = "reduce_scope"  # Moderate: try simpler approach
            else:
                strategy = "try_alternative"  # Mild stagnation: explore alternatives
            return {
                "action": "redirect",
                "strategy": strategy,
                "reason": f"Stagnation detected: success={success_rate:.1%}, fitness={current_fitness:.2f}",
            }
        return None


# ---------------------------------------------------------------------------
# Proactive Alert Manager
# ---------------------------------------------------------------------------

class ProactiveAlertManager:
    """4-level alerting with callback system."""

    def __init__(self) -> None:
        self._callbacks: dict[AlertLevel, list[Callable[[Alert], None]]] = {level: [] for level in AlertLevel}
        self._alerts: list[Alert] = []

    def register(self, level: AlertLevel, callback: Callable[[Alert], None]) -> None:
        """Register a callback for a specific alert level."""
        self._callbacks[level].append(callback)

    def fire(self, alert: Alert) -> None:
        """Fire an alert and notify all registered callbacks."""
        self._alerts.append(alert)
        for cb in self._callbacks.get(alert.level, []):
            try:
                cb(alert)
            except Exception as e:
                import logging
                logging.warning(f"Alert callback failed: {e}")

    def get_recent(self, level: AlertLevel | None = None, limit: int = 50) -> list[Alert]:
        """Return recent alerts, optionally filtered by level."""
        alerts = self._alerts
        if level:
            alerts = [a for a in alerts if a.level == level]
        return alerts[-limit:]


# ---------------------------------------------------------------------------
# Unified Monitor
# ---------------------------------------------------------------------------

class MonitorSystem:
    """Unified monitoring: anomaly + prediction + CORAL + alerting."""

    def __init__(self) -> None:
        self.anomaly = ZScoreAnomalyDetector()
        self.predictor = TrendPredictor()
        self.coral = CORALHeartbeat()
        self.alerts = ProactiveAlertManager()

    def record_metric(self, metric: str, value: float) -> None:
        """Record a metric and check for anomalies."""
        self.predictor.record(metric, value)
        anomaly_alerts = self.anomaly.update(metric, value)
        for alert in anomaly_alerts:
            self.alerts.fire(alert)

    def get_health(self) -> dict[str, Any]:
        """Return a health summary across all monitoring subsystems."""
        return {
            "alerts_count": len(self.alerts._alerts),
            "recent_critical": len(self.alerts.get_recent(AlertLevel.CRITICAL)),
            "recent_warnings": len(self.alerts.get_recent(AlertLevel.WARNING)),
            "coral_notes": len(self.coral._notes),
            "coral_skills": len(self.coral._skills),
        }
