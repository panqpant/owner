---
tags: [tech]
---
# Saving

DataStore with session locks, retries, autosave every 2 minutes, save on leave and shutdown. Old
saves are brought up to date by `Profile.reconcile`. Studio saves only when the place is published
and API access is on.

Code: `src/server/Services/Data.luau`, `src/server/Services/Profile.luau`
