#!/usr/bin/env python3
"""
Subdomain Enumerator - Advanced Multi-threaded Discovery Engine
IIT Kanpur B.Cyber - Proof of Work

This script simulates a high-performance subdomain enumeration process using
only Python's built-in libraries. It accepts a target domain, generates a
list of possible subdomain prefixes (both common and random), and performs
concurrent "lookups" in a thread pool. The simulation respects firewall
constraints by avoiding raw network calls and instead uses controlled delays
and conditional matching to produce realistic results.

Key features:
- Multi-threaded task queue with visual progress bar
- Conditional discovery: only predefined prefixes return simulated IPs
- Clean ASCII report with latency measurements
- Comprehensive inline documentation for educational review
"""

import sys
import time
import random
import threading
import queue
import argparse
import string
from collections import defaultdict

# ---------------------------------------------------------------------------
# 1. CONFIGURATION & CONSTANTS
# ---------------------------------------------------------------------------

# The set of subdomain prefixes that will be "discovered" (simulated 200 OK).
# All other prefixes will be treated as NXDOMAIN (not found).
DISCOVERED_PREFIXES = {
    "admin",
    "mail",
    "dev",
    "staging",
    "api",
    "vpn",
    "portal",
    # Additional common prefixes often found in real environments
    "www",
    "ftp",
    "test",
    "demo",
    "blog",
    "shop",
    "support"
}

# Simulated IP addresses for discovered subdomains (deterministic mapping)
# We use a simple dictionary to assign a fixed IP per prefix for consistency.
PREFIX_IP_MAP = {
    "admin": "10.0.1.10",
    "mail": "10.0.1.20",
    "dev": "10.0.1.30",
    "staging": "10.0.1.40",
    "api": "10.0.1.50",
    "vpn": "10.0.1.60",
    "portal": "10.0.1.70",
    "www": "10.0.1.80",
    "ftp": "10.0.1.90",
    "test": "10.0.1.100",
    "demo": "10.0.1.110",
    "blog": "10.0.1.120",
    "shop": "10.0.1.130",
    "support": "10.0.1.140"
}

# ---------------------------------------------------------------------------
# 2. HELPER FUNCTIONS
# ---------------------------------------------------------------------------

def generate_random_prefix(length=8):
    """
    Generate a random alphanumeric string to use as a subdomain prefix.
    This simulates the random prefixes that a real enumerator would try.
    """
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

def build_subdomain_list(domain, num_random=30, extra_common=None):
    """
    Build the full list of subdomain prefixes to check.

    Args:
        domain (str): The target parent domain (e.g., 'example.com')
        num_random (int): Number of random prefixes to generate
        extra_common (list): Additional common prefixes (if any)

    Returns:
        list of str: Full subdomain strings (prefix + '.' + domain)
    """
    # Start with the predefined discovered prefixes
    prefixes = list(DISCOVERED_PREFIXES)

    # Add extra common prefixes if provided
    if extra_common:
        prefixes.extend(extra_common)

    # Generate random prefixes to simulate a broad scan
    for _ in range(num_random):
        prefixes.append(generate_random_prefix())

    # Shuffle to avoid any ordering bias
    random.shuffle(prefixes)

    # Build full subdomain strings
    subdomains = [f"{prefix}.{domain}" for prefix in prefixes]
    return subdomains

def simulate_dns_lookup(subdomain):
    """
    Simulate a DNS resolution for a given subdomain.

    This function introduces a random delay to mimic network latency, then
    checks if the subdomain's prefix is in the DISCOVERED_PREFIXES set.
    If discovered, it returns a simulated IP and a latency value.
    Otherwise, it returns None for IP (indicating NXDOMAIN).

    Args:
        subdomain (str): Full subdomain string (e.g., 'admin.example.com')

    Returns:
        tuple: (ip_address, latency_seconds) if discovered, else (None, latency)
    """
    # Simulate network round-trip time (50-300 ms)
    latency = random.uniform(0.05, 0.3)
    time.sleep(latency)  # Block to simulate I/O wait

    # Extract the prefix part (everything before the first dot)
    prefix = subdomain.split('.')[0]

    if prefix in DISCOVERED_PREFIXES:
        # Return the mapped IP and the latency
        ip = PREFIX_IP_MAP.get(prefix, "192.168.1.1")  # fallback
        return ip, latency
    else:
        # Not found
        return None, latency

# ---------------------------------------------------------------------------
# 3. WORKER THREAD AND DISPLAY LOGIC
# ---------------------------------------------------------------------------

def worker(task_queue, results_list, results_lock, progress_counter, progress_lock):
    """
    Worker thread function: pulls subdomains from the queue, performs a
    simulated lookup, and stores the result in the shared results list.

    It also updates the progress counter (thread-safe) to drive the progress bar.
    """
    while True:
        try:
            # Get a subdomain from the queue (non-blocking with short timeout)
            subdomain = task_queue.get(timeout=0.1)
        except queue.Empty:
            # No more tasks -> exit the thread
            break

        # Perform the simulated lookup
        ip, latency = simulate_dns_lookup(subdomain)

        # Store the result (only if discovered or we want to record everything)
        # We'll store all results to allow showing NXDOMAIN in a detailed log if needed,
        # but for the final report we filter discovered ones.
        with results_lock:
            results_list.append((subdomain, ip, latency))

        # Increment the completed task counter
        with progress_lock:
            progress_counter[0] += 1

        # Mark the task as done
        task_queue.task_done()

def display_progress(total_tasks, progress_counter, progress_lock, stop_event):
    """
    Runs in a separate thread to display a live progress bar and spinner.
    Updates every 0.1 seconds until all tasks are complete.

    Args:
        total_tasks (int): Total number of subdomains to process
        progress_counter (list): Mutable list with a single integer (completed count)
        progress_lock (threading.Lock): Lock for progress_counter
        stop_event (threading.Event): Event to signal when to stop displaying
    """
    # Spinner characters for visual feedback
    spinner = ['|', '/', '-', '\\']
    idx = 0

    while not stop_event.is_set():
        with progress_lock:
            completed = progress_counter[0]

        # Calculate percentage
        if total_tasks > 0:
            percent = (completed / total_tasks) * 100
        else:
            percent = 100.0

        # Build progress bar (40 characters wide)
        bar_length = 40
        filled = int(bar_length * completed / total_tasks) if total_tasks > 0 else bar_length
        bar = '█' * filled + '░' * (bar_length - filled)

        # Print the progress line with carriage return
        sys.stdout.write(f"\r[{bar}] {percent:5.1f}% {spinner[idx]} ")
        sys.stdout.flush()

        # Rotate spinner
        idx = (idx + 1) % len(spinner)

        # Sleep a bit before next update
        time.sleep(0.1)

    # Final update to show 100% and a checkmark
    sys.stdout.write(f"\r[{'█' * bar_length}] 100.0% ✓ \n")
    sys.stdout.flush()

# ---------------------------------------------------------------------------
# 4. REPORT GENERATION
# ---------------------------------------------------------------------------

def print_report(domain, results, total_scanned):
    """
    Print a beautiful ASCII summary report of discovered subdomains.

    The report includes:
    - Target domain
    - Number of discovered subdomains
    - A grid table with columns: Subdomain, IP Address, Response Time (ms)
    """
    # Filter out discovered entries (ip is not None)
    discovered = [r for r in results if r[1] is not None]

    # Header
    print("\n" + "=" * 60)
    print(f"     INTELLIGENCE GATHERING REPORT - {domain}".center(60))
    print("=" * 60)
    print(f"  Total subdomains scanned: {total_scanned}")
    print(f"  Discovered active subdomains: {len(discovered)}")
    print("-" * 60)

    if not discovered:
        print("  No active subdomains found.")
    else:
        # Prepare table rows
        # Determine column widths
        max_sub_len = max([len(r[0]) for r in discovered] + [len("Subdomain")])
        max_ip_len = max([len(r[1]) for r in discovered] + [len("IP Address")])
        max_lat_len = 12  # enough for "Response (ms)"

        # Headers
        header = f"  {'Subdomain':<{max_sub_len}}  {'IP Address':<{max_ip_len}}  {'Response (ms)':>12}"
        sep = f"  {'-' * max_sub_len}  {'-' * max_ip_len}  {'-' * 12}"

        print(header)
        print(sep)

        # Sort discovered by subdomain name for consistency
        discovered_sorted = sorted(discovered, key=lambda x: x[0])

        for sub, ip, lat in discovered_sorted:
            # Convert latency to milliseconds
            lat_ms = lat * 1000.0
            print(f"  {sub:<{max_sub_len}}  {ip:<{max_ip_len}}  {lat_ms:>11.2f} ms")

        print("-" * 60)
        print("  Legend: [200 OK] - Active subdomain resolved")
        print("  All other prefixes returned NXDOMAIN (hidden)")
    print("=" * 60 + "\n")

# ---------------------------------------------------------------------------
# 5. MAIN ENTRY POINT
# ---------------------------------------------------------------------------

def main():
    """
    Parse command-line arguments, set up the task queue, launch worker threads,
    monitor progress, and finally generate the report.
    """
    parser = argparse.ArgumentParser(
        description="Advanced Subdomain Enumerator (Simulated)",
        epilog="Example: python3 subenum.py -d example.com -t 10 -n 50"
    )
    parser.add_argument(
        "-d", "--domain",
        required=True,
        help="Target parent domain (e.g., targetcompany.com)"
    )
    parser.add_argument(
        "-t", "--threads",
        type=int,
        default=8,
        help="Number of concurrent worker threads (default: 8)"
    )
    parser.add_argument(
        "-n", "--random-count",
        type=int,
        default=30,
        help="Number of random subdomain prefixes to test (default: 30)"
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Print detailed per-subdomain results (for debugging)"
    )
    args = parser.parse_args()

    # Extract domain from input (ensure no protocol)
    domain = args.domain.strip()
    # Remove http:// or https:// if accidentally included
    if domain.startswith("http://"):
        domain = domain[7:]
    elif domain.startswith("https://"):
        domain = domain[8:]
    # Remove trailing slashes
    domain = domain.rstrip("/")

    # Build the list of subdomains to check
    # We can add extra common prefixes if desired (here we use a small custom list)
    extra = ["internal", "external", "partner", "client"]
    subdomains = build_subdomain_list(domain, num_random=args.random_count, extra_common=extra)

    total = len(subdomains)
    print(f"\n[*] Target domain: {domain}")
    print(f"[*] Total subdomains to check: {total}")
    print(f"[*] Using {args.threads} worker threads")
    print("[*] Starting enumeration...\n")

    # -----------------------------------------------------------------------
    # 6. SETUP THREADING INFRASTRUCTURE
    # -----------------------------------------------------------------------

    # Task queue: contains all subdomains to process
    task_queue = queue.Queue()
    for sub in subdomains:
        task_queue.put(sub)

    # Shared data structures
    results = []  # Each entry: (subdomain, ip_or_None, latency)
    results_lock = threading.Lock()

    # Progress counter (mutable list so we can update inside threads)
    progress_counter = [0]  # integer wrapped in a list
    progress_lock = threading.Lock()

    # Event to signal the progress display thread to stop
    stop_event = threading.Event()

    # -----------------------------------------------------------------------
    # 7. LAUNCH WORKER THREADS
    # -----------------------------------------------------------------------

    workers = []
    for _ in range(args.threads):
        t = threading.Thread(
            target=worker,
            args=(task_queue, results, results_lock, progress_counter, progress_lock)
        )
        t.daemon = True  # so they exit when main thread ends
        t.start()
        workers.append(t)

    # Start the progress display thread
    progress_thread = threading.Thread(
        target=display_progress,
        args=(total, progress_counter, progress_lock, stop_event)
    )
    progress_thread.daemon = True
    progress_thread.start()

    # -----------------------------------------------------------------------
    # 8. WAIT FOR COMPLETION
    # -----------------------------------------------------------------------

    # Wait for all tasks in the queue to be processed
    task_queue.join()

    # All tasks are done: tell progress thread to stop
    stop_event.set()

    # Wait for the progress thread to finish (it will exit after stop_event)
    progress_thread.join()

    # Wait for all worker threads to finish (they should exit after queue is empty)
    for t in workers:
        t.join(timeout=1.0)  # give them a moment

    # -----------------------------------------------------------------------
    # 9. GENERATE FINAL REPORT
    # -----------------------------------------------------------------------

    print_report(domain, results, total)

    # Optionally print verbose output
    if args.verbose:
        print("[*] Detailed results (all prefixes):")
        for sub, ip, lat in results:
            if ip is None:
                status = "NXDOMAIN"
            else:
                status = f"200 OK -> {ip}"
            print(f"    {sub}: {status} (latency: {lat*1000:.2f} ms)")

# ---------------------------------------------------------------------------
# 10. SCRIPT EXECUTION
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()