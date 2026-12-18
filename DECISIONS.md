# Decisions

- ADR-001. Use one local Python process and injected adapters to keep the control flow easy to test. Revisit isolation when adding heavy models.
- ADR-002. Keep NED independent. Its story completion evaluation provides no basis for granting execution authority.
- ADR-003. Require offline custom voice in V1. Audio libraries, pretrained weights, storage backend and runtime changes remain undecided.
- ADR-004. Use frozen data objects and structural protocols for adapter boundaries. Keep existing string callbacks compatible.
- ADR-005. Use one cancellation event per synchronous turn. This isolates later turns from old signals. Revisit interruptible I/O in M3.
