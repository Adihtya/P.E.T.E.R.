# Architecture

## Current turn

Terminal input → trimmed transcript → basic_reply → printed reply

Assistant receives three functions at construction. listen takes no arguments and returns text. respond maps text to text. speak consumes a reply. Each turn finishes before another starts, so future blocking playback can finish before recording resumes. Blank input skips processing. /quit ends the loop. The terminal handles EOF and interruption. Other errors propagate to the caller.

## Planned V1 boundaries

- Replace input with explicit push-to-talk capture and local transcription. Replace print with local synthesis using an authorized sample and blocking playback. Keep raw audio ephemeral by default.
- Keep model selection separate from orchestration. Discuss dependencies and pretrained weights before adoption. Measure peak memory and latency on the 16 GB Mac with speech and response components together.
- Add a separate local memory store with explicit save, retrieval and deletion operations. Keep records out of logs.
- Introduce structured action proposals separately from reply text. Deny unknown actions, validate arguments against an allowlist and require explicit confirmation of the exact sensitive action before execution. Never evaluate a transcript or generated text as shell code.
- NED stays in its own project. A future experimental adapter may expose story generation through a text function. It has no authority to run commands.

English, Hindi and Hinglish need separate speech and conversation evaluations. Matching greetings does not establish language understanding.
