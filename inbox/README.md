Scheduled refreshes every 2 hours follow REFRESH.md in the repo root.

Drop story drafts here as JSON (see pipeline/publish_inbox.py for the format). Pushing them publishes the site.

Archive drafts (stories about past events, from December 2025 on) go in inbox/timeline/ with an extra
"event_date": "YYYY-MM-DD" field. They are published to the Archive section, labelled with the event date and
the date they were compiled (see pipeline/timeline.py).

Hindi text must be simple, conversational Hindi written from the meaning, not a word-for-word translation: see HINDI_STYLE.md.
