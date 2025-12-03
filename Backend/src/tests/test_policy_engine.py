# tests/test_policy_engine.py
# Rôle : valider que le moteur de politiques applique bien les règles.

from src.policies.policy_engine import PolicyEngine


def test_pii_policy():
    # Cas PII détecté → actions ALERT + QUARANTINE, retention 90.
    classification = {
        "sensitivity_level": "restricted",
        "categories": ["PII"],
        "risk_score": 90
    }

    result = PolicyEngine.apply_policies(classification)

    assert "ALERT" in result["actions"]
    assert "QUARANTINE" in result["actions"]
    assert result["retention_days"] == 90
    assert result["final_risk_score"] >= 90  # doit rester élevé


def test_financial_policy():
    # Cas Financial → action ENCRYPT + retention 2555.
    classification = {
        "sensitivity_level": "confidential",
        "categories": ["Financial"],
        "risk_score": 80
    }

    result = PolicyEngine.apply_policies(classification)

    assert "ENCRYPT" in result["actions"]
    assert result["retention_days"] == 2555
    assert result["final_risk_score"] <= 80  # multiplier 0.9 peut baisser


def test_public_no_actions():
    # Cas Public → pas d’actions, retention None.
    classification = {
        "sensitivity_level": "public",
        "categories": ["Public"],
        "risk_score": 10
    }

    result = PolicyEngine.apply_policies(classification)

    assert len(result["actions"]) == 0
    assert result["retention_days"] is None
    assert result["final_risk_score"] <= 10
