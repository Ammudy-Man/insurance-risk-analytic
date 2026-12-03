"""Basic insurance metrics used by the project."""


def loss_ratio(total_claims: float, total_premium: float) -> float:
    """Calculate claims divided by premium.

    A zero premium has no valid loss ratio, so raise an error for that case.
    """
    if total_premium == 0:
        raise ValueError("TotalPremium must not be zero.")

    return total_claims / total_premium


def margin(total_premium: float, total_claims: float) -> float:
    """Calculate premium minus claims."""
    return total_premium - total_claims
