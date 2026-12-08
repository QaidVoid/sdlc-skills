# Writing style

Everything an agent writes is read by a busy engineer: reports, specs,
decisions, handoffs, PR drafts, commit subjects, and messages to the user.
Write the way a senior engineer writes to a colleague. Say the specific
thing, once, and stop.

`sdlc check-report` enforces the banned phrases, punctuation, and length
limits below on every prose field and report body. `sdlc lint-prose <file>`
checks any Markdown file for the banned phrases, punctuation, and sentence
length. The field limits apply only to report fields. Text inside backticks and code blocks is
never checked, so put code, paths, and commands in backticks.

## Rules

1. Lead with the point. The first sentence says what is wrong, what changed,
   or what is needed.
2. Be concrete. Name the file, line, function, value, command, or count.
   Never write a word like "properly" or "appropriate" where you could
   state the actual condition.
3. Say it once. Do not restate the question, summarize what you just said,
   or close with a recap.
4. Use plain words and short sentences. One idea per sentence. Active voice.
5. Claim only what you checked. When unsure, say exactly what you could not
   verify. Never stack hedges.
6. No praise, no apology, no enthusiasm, no sign-off.
7. No em dashes or en dashes, and no `--` or semicolons standing in for
   them. Write two sentences.
8. Structure only when it helps. Short text is a sentence, not a list with a
   heading. No bold for emphasis inside sentences.

## Banned phrases

Each phrase is filler or a vague stand-in for a specific statement. Matching
ignores case. Edit this list to tune it for a project.

- `it is worth noting`
- `it's worth noting`
- `it is important to note`
- `it should be noted`
- `needless to say`
- `in conclusion`
- `in summary`
- `to summarize`
- `delve`
- `leverage`
- `seamless`
- `seamlessly`
- `robust`
- `comprehensive`
- `holistic`
- `crucial`
- `pivotal`
- `plays a key role`
- `streamline`
- `elevate`
- `empower`
- `furthermore`
- `moreover`
- `ever-evolving`
- `state-of-the-art`
- `best practices`
- `rest assured`
- `great question`
- `i hope this helps`
- `let me know if`
- `feel free to`
- `certainly`
- `absolutely`
- `properly`
- `appropriate`
- `appropriately`
- `as needed`
- `various`
- `etc.`
- `and so on`
- `some issues`
- `certain cases`
- `potential issues`
- `could potentially`
- `may potentially`
- `might potentially`
- `consider improving`
- `could be improved`

## Length limits

Words per field. Long reasoning belongs in the report body, and the body has
a limit too.

| Field | Max words |
| --- | --- |
| `claim` | 30 |
| `scenario` | 50 |
| `impact` | 35 |
| `fix` | 60 |
| `reason` | 60 |
| `note` | 40 |
| `notes` | 40 |
| `approach` | 80 |
| `what` | 30 |
| `constraint` | 40 |
| `body` | 500 |
| `sentence` | 35 |

## Examples

### Finding

Bad:

> claim: The error handling in this function could potentially be improved
> to more robustly handle various edge cases.

Good:

> claim: `parse_range` panics when `end < start` because the subtraction on
> line 42 underflows.
> fix: Return `Err(RangeError::Reversed)` before the subtraction.

### Verifier reason

Bad:

> reason: After careful review, I can confirm that the finding appears to be
> valid and should be addressed.

Good:

> reason: `end` comes from user input at `api.rs:88` with no ordering check,
> so `end < start` reaches line 42.

### Decision

Bad:

> decision: We decided to go with a more flexible approach that leverages
> the existing infrastructure.

Good:

> decision: Store rate limits in the existing Redis instance, not a new
> table. Redis already has per-key TTLs. Undo: drop the `ratelimit:*` keys.

### Handoff and messages to the user

Bad:

> Great progress! I've successfully completed a comprehensive review of the
> codebase and implemented various improvements. Let me know if you have any
> questions!

Good:

> E01 is done: 4 tasks committed, the close review found nothing blocking.
> E02-T03 is parked. It needs your answer on whether expired tokens return
> 401 or 403. Three follow-ups are open in `FOLLOWUPS.md`.

### PR description

Bad:

> This PR introduces a robust and comprehensive rate limiting solution that
> seamlessly integrates with our API.

Good:

> Adds a per-key limit of 100 requests a minute to the public API. Requests
> over the limit get 429 with `Retry-After`. The limit is set by
> `RATE_LIMIT_PER_MIN`.
