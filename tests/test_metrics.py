"""Tests for the project's basic insurance metrics."""

import pytest

from src.metrics import loss_ratio, margin


def test_loss_ratio_calculates_claims_over_premium():
    assert loss_ratio(25, 100) == 0.25


def test_loss_ratio_rejects_zero_premium():
    with pytest.raises(ValueError, match="TotalPremium"):
        loss_ratio(25, 0)


def test_margin_calculates_premium_minus_claims():
    assert margin(100, 25) == 75
