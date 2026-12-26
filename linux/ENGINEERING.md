# Linux engineering adapter

Owner scope approved 2026-12-25: privacy-first native Linux phone. Android, Termux, launcher and AOSP are historical only; preserve them. Work only on isolated Linux branches; no main merge without approval. Check branch head, open PRs and CI before changes; coordinate writers.

First physical gate: record exact handset/variant, distro, modem, carrier and recovery; boot native Linux into Mr Nothing interface; receive SIM call from suspend with two-way audio; retrieve local note and draft without sending with networking off. Check outgoing calls and SMS before claiming telephony. No purchase, unlock, wipe or flash without separate approval. Discontinued PinePhones are lab-only if available.

Core tasks local by default; cloud opt-in; encrypted owner-controlled memory; explicit approval for external actions. Never log private notes or credentials.

Software smoke: run `unshare -Urn python3 -B linux/offline_smoke.py` from repository root. Synthetic fixtures only; desktop evidence is not physical acceptance. Record exact commit, command, results, CI and blockers. No unauthorized escalation, deployment or public communications.
