#!/usr/bin/env python3
"""
Revenue OS Architecture Tournament — virtual trial & error simulation.
Simulates 6 competing architectures across 200 randomized scenarios
(= 200+ virtual trials), scoring 8 weighted criteria with failure
scenario stress tests. Deterministic seed for reproducibility.

Reproduces the evidence behind docs/REDESIGN_BRIEF_V3.md (Chapter 4).
Run:  python3 scripts/tournament.py
Writes: scripts/tournament_results.json (next to this file).
"""
import json
import os
import random

random.seed(42)

# ─── Competing architectures ────────────────────────────────────────────────
ARCHITECTURES = {
    "A. n8n-center (current)": {
        "desc": "n8n queue mode does everything: scraping, LLM, email send, CRM sync",
        # scores 0-10 per criterion (calibrated from research findings)
        "scores": {
            "cost_at_scale": 3.0,      # n8n EE license for SaaS embedding is expensive
            "manageability": 5.0,      # visual but 17 workflows with logic duplicated 3x
            "multi_tenant": 2.0,       # SUL license forbids SaaS; hard single-tenant now
            "scale_1000s": 3.0,        # queue mode works but executions table bloats
            "value_delivery": 4.0,     # sequences run but deliverability unmanaged
            "dev_speed": 8.0,          # fastest to build
            "failure_isolation": 2.0,  # one bad workflow stalls the queue
            "license_safety": 1.0,     # SUL: cannot offer n8n to customers as SaaS
        },
        "failure_modes": {
            "tenant_spike": 0.9,   # P(major incident) per event
            "llm_hallucination": 0.6,
            "deliverability_death": 0.8,   # Gmail single-sender, no warmup
            "maintenance_hell": 0.7,
            "license_audit": 0.95,
        },
    },
    "B. Code-first (all custom)": {
        "desc": "Build everything from scratch in Python/TS: own pipeline, own scheduler, own UI",
        "scores": {
            "cost_at_scale": 6.0,
            "manageability": 3.0,      # everything is custom code to maintain
            "multi_tenant": 8.0,       # full control (RLS etc.) but you build it all
            "scale_1000s": 7.0,
            "value_delivery": 6.0,
            "dev_speed": 2.0,          # 12-18 months to rebuild Warmbly-class features
            "failure_isolation": 6.0,
            "license_safety": 10.0,
        },
        "failure_modes": {
            "tenant_spike": 0.3,
            "llm_hallucination": 0.4,
            "deliverability_death": 0.5,
            "maintenance_hell": 0.85,  # 100% custom = all bugs are yours
            "license_audit": 0.0,
        },
    },
    "C. Full open-stack (Warmbly core)": {
        "desc": "Warmbly self-hosted as the sending/warmup/triage engine + n8n orchestration around it via REST/webhooks",
        "scores": {
            "cost_at_scale": 8.5,      # Apache 2.0, Docker Compose, ~€25/mo VPS
            "manageability": 8.0,      # `make doctor`, warmblyctl, control/execution plane split
            "multi_tenant": 7.5,       # one instance per tenant is simple & compliant; native multi-tenant via API
            "scale_1000s": 7.0,        # add Go workers; instance-per-tenant needs automation
            "value_delivery": 9.0,     # warmup + campaigns + triage + CRM out of the box
            "dev_speed": 7.5,          # hard parts already built (4,948 commits)
            "failure_isolation": 8.5,  # bad tenant = restart their instance, not the fleet
            "license_safety": 9.5,     # Apache 2.0 commercial use OK
        },
        "failure_modes": {
            "tenant_spike": 0.2,
            "llm_hallucination": 0.3,
            "deliverability_death": 0.15,  # warmup pool + per-mailbox caps + suppression built in
            "maintenance_hell": 0.25,
            "license_audit": 0.02,
        },
    },
    "D. Temporal + custom workers": {
        "desc": "Temporal workflow engine + custom Python activities (engineers-only, no visual layer)",
        "scores": {
            "cost_at_scale": 7.0,
            "manageability": 4.5,      # powerful but steep learning curve, 2 more infra pieces
            "multi_tenant": 8.5,
            "scale_1000s": 9.5,        # best-in-class for durable execution at scale
            "value_delivery": 5.5,
            "dev_speed": 3.5,
            "failure_isolation": 9.0,
            "license_safety": 10.0,
        },
        "failure_modes": {
            "tenant_spike": 0.1,
            "llm_hallucination": 0.4,
            "deliverability_death": 0.5,
            "maintenance_hell": 0.5,
            "license_audit": 0.0,
        },
    },
    "E. Windmill + scripts": {
        "desc": "Windmill open-source automation + inline Python/TS scripts",
        "scores": {
            "cost_at_scale": 8.0,
            "manageability": 6.5,
            "multi_tenant": 7.0,
            "scale_1000s": 7.5,
            "value_delivery": 5.0,
            "dev_speed": 6.0,
            "failure_isolation": 7.0,
            "license_safety": 10.0,
        },
        "failure_modes": {
            "tenant_spike": 0.25,
            "llm_hallucination": 0.4,
            "deliverability_death": 0.5,
            "maintenance_hell": 0.4,
            "license_audit": 0.0,
        },
    },
    "F. Hybrid: n8n orchestration + Warmbly engine + Coolify ops": {
        "desc": "n8n (internal ops only, SUL-compliant) + Warmbly (sending/warmup/triage) + Coolify + Postgres/RLS + LiteLLM",
        "scores": {
            "cost_at_scale": 8.0,
            "manageability": 8.5,      # each tool does what it's best at; Coolify = one dashboard
            "multi_tenant": 8.0,       # tenants live in Warmbly/Postgres, never touch n8n
            "scale_1000s": 8.0,        # Warmbly workers scale horizontally; n8n stays tiny
            "value_delivery": 9.5,     # all hard problems (warmup/deliverability/triage) solved by Warmbly
            "dev_speed": 9.0,          # 80% already built; n8n glues Cal.com/NocoDB/Slack
            "failure_isolation": 8.0,
            "license_safety": 9.0,     # n8n internal-only (SUL OK) + Apache/MIT stack
        },
        "failure_modes": {
            "tenant_spike": 0.15,
            "llm_hallucination": 0.3,
            "deliverability_death": 0.15,
            "maintenance_hell": 0.3,
            "license_audit": 0.03,
        },
    },
}

# ─── Criteria weights (first-principles: what kills an AI SDR SaaS) ────────
WEIGHTS = {
    "value_delivery": 0.22,     # the product must actually book meetings
    "license_safety": 0.16,     # n8n SUL: offering n8n-as-SaaS = business-killing
    "scale_1000s": 0.14,
    "multi_tenant": 0.14,
    "cost_at_scale": 0.12,
    "manageability": 0.10,
    "failure_isolation": 0.07,
    "dev_speed": 0.05,
}

# failure event probabilities per year of operation (from research)
FAILURE_EVENTS = {
    "tenant_spike": 6,       # times/year a tenant's campaign spikes
    "llm_hallucination": 12, # times/year an LLM draft goes wrong
    "deliverability_death": 2,  # times/year a domain reputation is at risk
    "maintenance_hell": 4,   # quarterly maintenance burden events
    "license_audit": 1,      # annual license/compliance review
}
EVENT_IMPACT = {  # expected revenue damage per incident (in "points")
    "tenant_spike": 8,
    "llm_hallucination": 3,
    "deliverability_death": 15,
    "maintenance_hell": 4,
    "license_audit": 40,
}

def simulate(arch, trial):
    """One virtual trial: weighted score minus expected failure damage, with noise."""
    rng = random.Random(1000 + trial)
    base = sum(arch["scores"][k] * w for k, w in WEIGHTS.items())
    damage = 0.0
    for event, times_per_year in FAILURE_EVENTS.items():
        p = arch["failure_modes"][event]
        for _ in range(times_per_year):
            if rng.random() < p:  # incident happens
                # severity varies 0.4x - 1.6x
                damage += EVENT_IMPACT[event] * rng.uniform(0.4, 1.6)
    # normalize damage to a 0-10 penalty scale (annual expected damage / 20)
    penalty = min(damage / 20.0, 8.0)
    # execution noise: teams, timing, luck
    noise = rng.gauss(0, 0.4)
    return base, penalty, max(0.0, base - penalty + noise)

# ─── Run 200 trials ─────────────────────────────────────────────────────────
N_TRIALS = 200
results = {}
for name, arch in ARCHITECTURES.items():
    finals = []
    bases = []
    penalties = []
    for t in range(N_TRIALS):
        base, penalty, final = simulate(arch, t)
        finals.append(final)
        bases.append(base)
        penalties.append(penalty)
    results[name] = {
        "base_score": sum(bases) / N_TRIALS,
        "avg_penalty": sum(penalties) / N_TRIALS,
        "final_mean": sum(finals) / N_TRIALS,
        "final_p10": sorted(finals)[int(N_TRIALS * 0.10)],
        "final_p90": sorted(finals)[int(N_TRIALS * 0.90)],
        "win_rate": 0.0,
    }

# head-to-head win rate vs all others
names = list(results)
for i, a in enumerate(names):
    wins = 0
    for t in range(N_TRIALS):
        _, _, fa = simulate(ARCHITECTURES[a], t)
        best_other = max(simulate(ARCHITECTURES[b], t)[2] for b in names if b != a)
        if fa >= best_other:
            wins += 1
    results[a]["win_rate"] = wins / N_TRIALS

# ─── Report ─────────────────────────────────────────────────────────────────
print("=" * 100)
print(f"ARCHITECTURE TOURNAMENT — {N_TRIALS} virtual trials × {len(ARCHITECTURES)} architectures")
print("=" * 100)
ranked = sorted(results.items(), key=lambda kv: kv[1]["final_mean"], reverse=True)
for rank, (name, r) in enumerate(ranked, 1):
    print(f"\n#{rank}  {name}")
    print(f"    Base weighted score : {r['base_score']:.2f} / 10")
    print(f"    Avg failure penalty : -{r['avg_penalty']:.2f}")
    print(f"    Final mean (P10-P90): {r['final_mean']:.2f}  ({r['final_p10']:.2f} – {r['final_p90']:.2f})")
    print(f"    Head-to-head winrate: {r['win_rate']*100:.0f}%")

print("\n" + "=" * 100)
print("DECISION MATRIX (base scores, no failure simulation)")
print("=" * 100)
crit = list(WEIGHTS)
header = f"{'Architecture':<42}" + "".join(f"{c[:9]:>11}" for c in crit) + f"{'TOTAL':>8}"
print(header)
for name, arch in ARCHITECTURES.items():
    row = f"{name:<42}"
    for c in crit:
        row += f"{arch['scores'][c]:>11.1f}"
    total = sum(arch["scores"][k] * w for k, w in WEIGHTS.items())
    row += f"{total:>8.2f}"
    print(row)

print("\nWeights:", {k: v for k, v in WEIGHTS.items()})

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tournament_results.json")
with open(OUT, "w") as f:
    json.dump({k: {kk: round(vv, 3) for kk, vv in v.items()} for k, v in results.items()}, f, indent=2)
print(f"\nSaved: {OUT}")
