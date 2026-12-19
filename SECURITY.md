# Local trust boundaries

Keep recordings, model weights, databases, logs and secrets under ignored private/ outside tracked source. Review staged paths and content. Ignore rules provide no encryption. Terminal scrollback can retain input.

Treat transcripts, documents and generated text as untrusted. Never feed them to a shell. Execution stays disabled through M2. Future handlers must validate allowlisted arguments, check current policy and require fresh single-use confirmation for sensitive requests. Cancellation invalidates pending approval. Verify actual effects before reporting success.

Report suspected data exposure privately to the owner. Stop affected operations and redact diagnostics before sharing.

Voice enrollment must be an explicit owner action. Never derive permission from model output, a transcript or a file name. Keep references, transcripts and speaker embeddings out of source control and logs. The M5B authorization flag records caller intent only. Require fresh consent before recording or audible playback. No automatic fallback to another speaker.

The reference checker is for trusted local use. The --authorized flag is an explicit user declaration. It cannot verify legal permission. Keep both files inside private/voices and avoid identifying names even in the file stem. Never expose this flag to ASR or generated commands. Source files persist until the owner removes them. Git ignores do not prevent backup or cloud synchronization.
