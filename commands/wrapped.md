!STATS=$(python3 ~/.claude/plugins/claude-code-wrapped/scripts/wrapped.py collect --year ${1:-2025}) && STATS_FILE=$(mktemp) && echo "$STATS" > $STATS_FILE && echo "$STATS"

Generate Claude Code Wrapped for ${1:-2025}. The stats above contain sample_prompts that reveal the developer's work patterns.

IMPORTANT: You MUST complete these 3 analysis steps, then run the generate command with the insights JSON:

**Step 1 - Problem Types**: Based on sample_prompts, estimate counts for each category:
- debugging, feature_building, refactoring, documentation, testing, data_analysis, infrastructure, investigation, other

**Step 2 - Developer Archetype**: Create a creative archetype like:
- "The Midnight Architect" - You build your best features when the world is quiet
- "The Bug Whisperer" - You have an uncanny ability to track down the root cause

**Step 3 - Working Narrative**: Write 3-4 sentences from Claude's perspective about what it's like working with this developer. Use "you/your". Be warm and specific.

**Step 4 - Generate HTML**: After completing steps 1-3, you MUST run this command with your insights:

```bash
python3 ~/.claude/plugins/claude-code-wrapped/scripts/wrapped.py generate --year ${1:-2025} --stats-file $STATS_FILE --insights '{"problem_types": {"debugging": N, "feature_building": N, "refactoring": N, "other": N}, "archetype": "The [Name] - [description]", "narrative": "[Your 3-4 sentence narrative]"}' --open
```

Replace the placeholder values with your actual analysis. The HTML will auto-open in the browser.
