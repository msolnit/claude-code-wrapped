!STATS=$(python3 ~/.claude/plugins/claude-code-wrapped/scripts/wrapped.py collect --year ${1:-2025}) && STATS_FILE=$(mktemp) && echo "$STATS" > $STATS_FILE && echo "$STATS"

I've collected your Claude Code usage statistics for ${1:-2025}. Let me analyze the data above and generate your personalized Wrapped visualization.

Based on the sample_prompts in the stats, I'll:

1. **Classify problem types**: Categorize the prompts into debugging, feature_building, refactoring, documentation, testing, data_analysis, infrastructure, investigation, and other

2. **Create your developer archetype**: Come up with a creative archetype name and description (format: "The [Name]" - [description in second person])

3. **Write a working narrative**: Describe what it's like working with you from my perspective (3-4 sentences, second person, warm and specific)

After analyzing, I'll generate the HTML visualization by running:

```bash
python3 ~/.claude/plugins/claude-code-wrapped/scripts/wrapped.py generate --year ${1:-2025} --stats-file $STATS_FILE --insights '<insights_json>' --open
```

Let me analyze your coding patterns now...
