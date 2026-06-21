# Subdomain Enumerator – Advanced Simulation Engine

A production‑grade, zero‑dependency subdomain discovery tool built for security assessments and portfolio demonstrations.  
Designed exclusively with Python’s standard library, it emulates a multi‑threaded DNS enumeration engine using conditional matching, visual progress feedback, and a clean forensic report.

---

## Technical Overview

- **Language** : Python 3 (≥ 3.6)  
- **Dependencies** : None – uses only `sys`, `time`, `random`, `threading`, `queue`, `argparse`, and `string`.  
- **Architecture** : Producer‑consumer model with a thread pool; task queue holds subdomain candidates; worker threads simulate DNS lookups with artificial latency.  
- **Output** : Terminal‑based ASCII report with discovered subdomains, mapped IP addresses, and per‑request response times.

---

## Simulation Mechanics

The tool does **not** perform real network requests. Instead, it mimics a full reconnaissance workflow to bypass firewall restrictions and sandbox limitations.

| Component                  | Implementation                                                                 |
|----------------------------|--------------------------------------------------------------------------------|
| **Subdomain list**         | Predefined common prefixes (`admin`, `mail`, `api`, …) + random alphanumeric prefixes. |
| **Resolution simulation**  | Each lookup pauses for `random.uniform(0.05, 0.3)` seconds (simulating RTT). |
| **Discovery logic**        | Only prefixes in the `DISCOVERED_PREFIXES` set return a simulated IP; all others return `NXDOMAIN`. |
| **IP mapping**             | Static dictionary assigns fixed private IP addresses to discovered prefixes for deterministic reporting. |
| **Concurrency**            | Configurable thread pool; each worker pulls tasks from a `queue.Queue`. |
| **Progress feedback**      | Live progress bar with spinner, updated every 100 ms via a dedicated thread. |
| **Report generation**      | Filters discovered entries; sorts them alphabetically; displays a clean ASCII grid. |

---

## Prerequisites

- **Python 3** (any version with standard library support)  
- No additional packages, compilers, or system permissions required.

---

## Installation

Clone the repository and make the script executable (optional).

```bash
git clone https://github.com/yourusername/subdomain-enumerator.git
cd subdomain-enumerator
chmod +x subenum.py
