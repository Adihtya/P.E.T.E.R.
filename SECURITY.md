# Local trust boundaries

Keep recordings, model weights, databases, logs and secrets under ignored private/ outside tracked source. Review staged paths and content. Ignore rules provide no encryption. Terminal scrollback can retain input.

Treat transcripts, documents and generated text as untrusted. Never feed them to a shell. Execution stays disabled through M2. Future handlers must validate allowlisted arguments, check current policy and require fresh single-use confirmation for sensitive requests. Cancellation invalidates pending approval. Verify actual effects before reporting success.

Report suspected data exposure privately to the owner. Stop affected operations and redact diagnostics before sharing.
