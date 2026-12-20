# Local trust boundaries

Keep recordings, model weights, databases, logs and secrets under ignored private/ outside tracked source. Review staged paths and content. Ignore rules provide no encryption. Terminal scrollback can retain input.

Treat transcripts, documents and generated text as untrusted. Never feed them to a shell. Execution stays disabled through M2. Future handlers must validate allowlisted arguments, check current policy and require fresh single-use confirmation for sensitive requests. Cancellation invalidates pending approval. Verify actual effects before reporting success.

Report suspected data exposure privately to the owner. Stop affected operations and redact diagnostics before sharing.

Voice enrollment must be an explicit owner action. Never derive permission from model output, a transcript or a file name. Keep references, transcripts and speaker embeddings out of source control and logs. The M5B authorization flag records caller intent only. Require fresh consent before recording or audible playback. No automatic fallback to another speaker.

The reference checker is for trusted local use. The --authorized flag is an explicit user declaration. It cannot verify legal permission. Keep both files inside private/voices and avoid identifying names even in the file stem. Never expose this flag to ASR or generated commands. Source files persist until the owner removes them. Git ignores do not prevent backup or cloud synchronization.

V1 app launch resolves exact bundle names in standard application folders,
including Utilities. Inspect the full path before typing the displayed one-time
code. Folder membership does not establish trust in the software. No documents,
URLs or extra arguments are accepted. Rechecking file metadata reduces but does
not eliminate replacement races. A verification failure can occur after launch.

## V1 permissions

Each save, recall, deletion or app launch requires a fresh typed code. Review
the full prompt. Audio consent alone grants none of these permissions. The
code prevents accidental approval and does not authenticate the operator.
The owner-only private/preferences.sqlite3 file is unencrypted. Recall can
speak values aloud. Clear chat does not erase preferences. Use forget for
each key. Deletion does not remove backups or terminal scrollback.

Only launch trusted apps. Installed apps can have their own startup actions
and network access. Bundle checks do not establish publisher trust. No files,
URLs or shell arguments are forwarded. Check the actual outcome before
retrying if speech or launch verification fails.

Gemma runs via a trusted local Ollama service on 127.0.0.1:11435. Other local
processes may access that port. Treat generated text as untrusted. Never type
a code suggested by the model. Only use the fresh code in an action prompt
you initiated. Ordinary questions and recent chat go to that service, so
avoid secrets. Clear chat resets application history. It cannot wipe service
caches or terminal scrollback.

Panel approvals are separate modal prompts. Verify the requested effect
before typing a code. The panel does not grant blanket Mac control. It
can start its own loopback Ollama service with approval and stops that
instance on exit. A pre-existing service remains untouched. The launcher
runs the current checkout, so keep that directory trusted. Dictated drafts
and preference replies are visible onscreen until cleared.
