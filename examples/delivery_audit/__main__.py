"""Offline pilot: compare a direct checker with the SACP deployment projection."""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

from sacp_verify import Claim, DeploymentGate, EventStore, ProviderObservation, Verifier


def direct_deployment(events: list[dict], revision: str) -> bool:
    """Strong baseline for one provider: current execution, same revision, no terminal failure."""
    starts = [e for e in events if e["event"] == "accepted"]
    if not starts or len({e["provider"] for e in starts}) != 1:
        return False
    latest = max(datetime.fromisoformat(e["time"]) for e in starts)
    current = {(e["id"], e["revision"]) for e in starts if datetime.fromisoformat(e["time"]) == latest}
    if len(current) != 1:
        return False
    receipt, current_revision = current.pop()
    if current_revision != revision:
        return False
    provider = starts[0]["provider"]
    outcomes = {e["event"] for e in events if (e["provider"],e["id"],e["revision"]) == (provider,receipt,revision)}
    return "healthy" in outcomes and not outcomes.intersection({"failed","rolled_back"})


def sacp_deployment(events: list[dict], revision: str) -> dict:
    store = EventStore()
    try:
        store.append_claim(Claim("release", "deployed", "Static release sample is served", "pilot", "run", "delivery"))
        for e in events:
            store.record_provider_observation(ProviderObservation(
                "release", e["provider"], e["id"], e["event"], datetime.fromisoformat(e["time"]),
                e["digest"], {"revision": e["revision"]},
            ))
        result = DeploymentGate(store, Verifier(store)).can_finalize("release", revision)
        return {"verified": result.allowed, "reason": result.reason, "receipt": result.receipt.as_dict()}
    finally:
        store.close()


def audit(data: dict) -> dict:
    revision = data["revision"]
    events = data["deployment_observations"]
    browser = data.get("browser_replay")
    phone = data.get("iphone_rear_camera")
    core = sacp_deployment(events, revision)
    def report(label: str, fact: dict | None, scope: str, required: set[str], owner: str) -> dict:
        if not fact:
            state = "not_verified"
        elif fact.get("revision") != revision or fact.get("scope") != scope or fact.get("result") == "fail":
            state = "does_not_match"
        elif fact.get("result") != "pass" or not fact.get("evidence_ref") or not required.issubset(fact.get("verified_checks") or []):
            state = "not_verified"
        else:
            state = "verified"
        return {"claim":label, "state":state, "next_owner":owner if state != "verified" else None,
                "evidence":fact.get("evidence_ref") if fact else None}
    findings = [
        {"claim":"deployed_static_entrypoints_and_sampled_assets","state":"verified" if core["verified"] else "not_verified",
         "detail":core["reason"],"next_owner":None if core["verified"] else "release maintainer",
         "evidence":data.get("deployment_evidence")},
        report("browser_replay",browser,"chromium_replay",{"closeup_auto","closeup_explicit","half_body_overlay_wipe"},"QA"),
        report("iphone_rear_camera",phone,"physical_iphone_rear_camera",{"reference","live_overlay","capture_clean_original"},"physical-device tester"),
    ]
    return {"evidence_kind":data["evidence_kind"],"revision":revision,"findings":findings,
            "comparison":{"direct_deployment_check":direct_deployment(events,revision),"sacp_deployment_check":core["verified"]},
            "receipt":core["receipt"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Trusted, normalized point-in-time JSON snapshot.")
    parser.add_argument("--require-complete",action="store_true",help="Exit 1 unless every listed claim is verified.")
    args = parser.parse_args()
    try:
        result = audit(json.loads(args.snapshot.read_text(encoding="utf-8")))
    except (OSError, KeyError, TypeError, ValueError) as exc:
        parser.exit(2,f"Invalid input: {exc}\n")
    print(json.dumps(result, indent=2))
    return int(args.require_complete and any(row["state"] != "verified" for row in result["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
