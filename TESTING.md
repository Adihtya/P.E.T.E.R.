# Verification

From the repository root use `python3 -B -m unittest discover -s tests -v`. Add `-p 'test_core.py'` for a focused run. Use synthetic fixtures only. Reproduce failures before fixes and keep assertions.

Smoke test with `printf 'Hi\nopen Safari\n/quit\n' | python3 -B -m peter`. Expect greeting, fallback and clean exit. Record Python version, input, repetitions and units for benchmarks. Never extrapolate voice latency from terminal timings.
