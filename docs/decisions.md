# Decision Log

### D-001: Freeze calculator OS at 6.2.0.333
Date:        2026-12-05
Phase/Bucket: 0
Decision:    Do not update the calculator OS. Install Ndless for 6.2.0.333.
Alternatives: Update to newer OS (6.3+).
Reason:      Ndless only works on specific OS versions; ndless.me lists 6.2.0.333 as supported, newer versions may not be, and TI OS updates generally cannot be rolled back. Also disable/ignore auto-update prompts in TI software.
Status:      Active

### D-002: Training compute = remote GPU cluster with 2-hour sessions
Date:        2026-12-05
Phase/Bucket: 0
Decision:    All training runs on the user's GPU cluster. Every training script must checkpoint regularly and resume cleanly, since sessions are capped at 2 hours. Laptop is for transfers, builds, and light testing only.
Alternatives: Train on laptop (no CUDA GPU; too slow for Phase 3).
Reason:      Only option with real GPU; session limit makes resumability a hard requirement.
Status:      Active
