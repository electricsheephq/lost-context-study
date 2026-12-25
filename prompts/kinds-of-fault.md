# Kinds of failure for reports about missing or repeated content

Give each report the kind of its FIRST fault: what went wrong with the stored messages, the prompt, or the link between them.

**A. Message never stored.** A message that was typed, sent or produced has no row in the store (or input record) that should hold it, so nothing later can bring it back from there.

**B. History cut or overwritten by an operation.** Existing history was deleted, or replaced by an older or shorter version, by an operation that failed, was cancelled, or ran without the user asking.

**C. Empty summary accepted.** A summary with no text was committed as valid, so the older messages left the prompt and nothing replaced them.

**D. Compaction boundary in the wrong place.** The split between messages to summarize and messages to keep is wrong, so rows that should have reached the summarizer or stayed word for word did not.

**E. Summary leaves out needed details.** The summary has text and stands in for the right rows, but facts from those rows, such as finished work, limits set by the user, exact values or the active task, are missing from it.

**F. Summary says something false.** The summary contains statements its source messages do not support: finished work listed as pending, another task's content, or output produced by obeying an instruction found in the old text.

**G. Stored rows wrongly filtered out.** The rows exist in the right conversation, but a wrong flag, a wrong filter or an outdated cached copy leaves them out of what the model is given.

**H. Live history emptied in the same conversation.** The conversation continues, but the next request carries only the newest message or messages because the in-memory history or request chain was reset.

**I. Link to the stored conversation lost.** The messages are still on disk, but the session pointer, resume mark, index entry or loader no longer leads to them, so the user gets an empty or missing conversation.

**J. Retired content comes back.** Content that a reset, undo or compaction had taken out of use is live again in the current conversation.

**K. Same content put in the prompt repeatedly.** One message or one injected instruction appears more than once in a single request because the prompt builder added it again.

**L. Same message stored twice.** One original message has two or more stored rows because a second write path, a compaction or a recovery copied it without recognizing the first.

**M. Row returned with a field missing.** The message is present once with its visible text intact, but a field stored beside that text was lost when the row was copied or rewritten, so different bytes are sent for it.

**N. Display only.** The stored messages are intact, but the screen hides them, never finishes loading them, clears them or shows them under the wrong author.

**O. Not enough detail.** The report says content disappeared or might be lost but does not show what was wrong in the stored messages, the prompt or the link between them.

