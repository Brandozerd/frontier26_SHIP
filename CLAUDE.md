# FRONTIER//26 SHIP project

## Sub-agent cost policy
When launching any sub-agent (Agent tool), always set `model`:
- `haiku`: mechanical or narrow jobs (searching, file lookups, voting, formatting, simple checks).
- `sonnet`: jobs that argue, judge, design or write code that matters.
- Never the main model for a sub-agent unless the user asks.
Skills in `.claude/skills` that launch sub-agents already name their model; follow those.
