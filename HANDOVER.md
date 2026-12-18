# Handover · M3B complete

Run python3 -B -m peter from the root. Python 3.14.7 passed 31 tests with PETER_TEST_SWIFT=1. See TESTING.md for exact commands and PROGRESS.md for synthetic measurements. The terminal still recognizes greetings only. Live audio, models, storage and command execution are absent.

Next is M3C bounded microphone capture. Recheck native rates and plan conversion from 48 kHz to 16 kHz. Obtain consent before recording. Discuss dependencies, supported Python versions and permissions before installing anything. Test permission denial, device failure, cancellation, bounded recording and a local push-to-talk round trip. Keep raw audio ephemeral. Do not begin recognition or voice model work during M3.

Read AGENTS.md, SECURITY.md and docs/ARCHITECTURE.md. Keep NED independent. Verify each completed phase against origin/main. Never include private data.
