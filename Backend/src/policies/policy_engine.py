# src/policies/policy_engine.py
# Rôle : appliquer des règles métier (policies) à la sortie du LLM.
# Entrée : un dict "classification" retourné par le LLM.
# Sortie : un dict enrichi avec actions + rétention + timestamp.

from __future__ import annotations  # Permet les types en string sans erreur.
from dataclasses import dataclass  # Pour structurer proprement une policy.
from datetime import datetime, timezone  # Pour un timestamp ISO UTC fiable.
from enum import Enum  # Pour des risques standards lisibles.
from typing import Dict, List, Optional, Any, Set  # Types explicites et robustes.


class RiskLevel(Enum):
    # Niveaux de risque standards (valeurs numériques pour cohérence).
    PUBLIC = 10
    INTERNAL = 40
    CONFIDENTIAL = 75
    RESTRICTED = 95


@dataclass(frozen=True)
class Policy:
    # Structure d'une policy métier.
    sensitivity: str  # Niveau de sensibilité final.
    risk_multiplier: float  # Multiplicateur de risque.
    actions: List[str]  # Actions à appliquer.
    retention_days: Optional[int]  # Durée de rétention (None = pas de rétention).


# Dictionnaire central des policies (modifiable facilement).
POLICIES: Dict[str, Policy] = {
    "PII": Policy(
        sensitivity="restricted",
        risk_multiplier=1.0,
        actions=["ALERT", "QUARANTINE"],
        retention_days=90,
    ),
    "Financial": Policy(
        sensitivity="confidential",
        risk_multiplier=0.9,
        actions=["ENCRYPT"],
        retention_days=2555,  # ~7 ans
    ),
    "Medical": Policy(
        sensitivity="restricted",
        risk_multiplier=1.0,
        actions=["ALERT", "ENCRYPT"],
        retention_days=365,
    ),
    "Public": Policy(
        sensitivity="public",
        risk_multiplier=0.1,
        actions=[],
        retention_days=None,
    ),
}


class PolicyEngine:
    # Moteur principal d'application des règles.

    @staticmethod
    def apply_policies(classification: Dict[str, Any]) -> Dict[str, Any]:
        """
        Applique les policies à une classification LLM.
        - Déduit les actions
        - Déduit la rétention max
        - Recalcule un risk_score final si nécessaire
        """

        # Sécurise l'entrée : si classification est None ou pas dict, on crash proprement.
        if not isinstance(classification, dict):
            raise TypeError("classification must be a dict")

        # Récupère catégories, sinon liste vide.
        categories: List[str] = classification.get("categories", []) or []

        # Récupère risk_score de base, sinon 50 par défaut.
        base_risk: float = float(classification.get("risk_score", 50))

        # Accumulateurs.
        actions: Set[str] = set()  # set pour dédupliquer.
        retention: Optional[int] = None  # max retention_days.
        final_risk: float = base_risk  # on part du risque LLM.

        # Si aucune catégorie, on retourne juste un wrapper neutre.
        if not categories:
            return {
                "original_classification": classification,
                "actions": [],
                "retention_days": None,
                "final_risk_score": int(round(base_risk)),
                "applied_at": PolicyEngine._now_iso(),
            }

        # Parcours des catégories détectées par le LLM.
        for category in categories:
            if category not in POLICIES:
                # Catégorie inconnue → ignorée (pas de règle).
                continue

            policy: Policy = POLICIES[category]  # Policy associée.

            # Ajoute les actions.
            actions.update(policy.actions)

            # Coupe la rétention sur la plus longue règle.
            if policy.retention_days is not None:
                if retention is None or policy.retention_days > retention:
                    retention = policy.retention_days

            # Ajuste le risque avec multiplicateur (on prend le max).
            adjusted_risk = base_risk * policy.risk_multiplier
            if adjusted_risk > final_risk:
                final_risk = adjusted_risk

        # Clamp du risque entre 0 et 100.
        final_risk = max(0, min(100, final_risk))

        # Retour final structuré.
        return {
            "original_classification": classification,  # on garde la sortie LLM brute.
            "actions": sorted(list(actions)),  # trié pour stabilité.
            "retention_days": retention,
            "final_risk_score": int(round(final_risk)),
            "applied_at": PolicyEngine._now_iso(),
        }

    @staticmethod
    def _now_iso() -> str:
        # Timestamp UTC ISO propre.
        return datetime.now(timezone.utc).isoformat()
