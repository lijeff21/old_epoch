# `.als` upload → analysis (Epoch)

- `.als` files represent an Ableton Live Set (a song / session).
- Modern `.als` files are typically **gzip-compressed XML**.
- Epoch treats `.als` as **data input** (not live-control): upload → extract a compact “song graph” → store in local SQLite RAG.

## Product direction

- User uploads a song (`.als`).
- User chooses what they want to learn (e.g. vision alignment, inspired-by references, audience fit).
- Epoch routes to a worker/agent that reads the extracted song graph + user history and returns decision guidance.
