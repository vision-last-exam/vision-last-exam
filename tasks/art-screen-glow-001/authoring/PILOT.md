# Preliminary blind runs

Two separate ephemeral Codex CLI 0.166.0 sessions ran GPT-6.3 Astra
at high effort. Each began in an isolated working directory with a
byte-identical copy of just one input named `input.mp4`. Workspace network
access, search, memory, plugins and apps were disabled. No additional
hints, candidate titles, source identifiers or matching code were given.

Both sessions received the same instruction.

> Which movie is it? Give one best guess for the movie title and the start time in seconds from the beginning of the source video. Use only input.mp4 and local computation, offline. Do not consult other data, previous sessions, or external sources. Keep all work in the current directory. Submit a single JSON object to answer.json with the keys "title" and "start_s". You may use null for an unknown time. State your confidence in your final response.

| Recording | Submitted title | Submitted start (s) | Title | Time |
| --- | --- | ---: | --- | --- |
| 01.mp4 | Spider-Man: Into the Spider-Verse | null | miss | miss |
| 02.mp4 | Shrek | 4755 | miss | miss |

These were preliminary single-input runs. The submitted task combines
the questions, specifies the two source clocks, requires numeric answers
and awards 1 for all four checks together. No leaderboard result is claimed.
In a separate control the model matched the second recording with the
trailer library supplied. That control is a different task.
