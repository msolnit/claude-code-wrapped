# Claude Code Wrapped 🎉

Generate your year-end Claude Code usage summary in the style of Spotify Wrapped!

## Features

- 📊 Beautiful interactive visualizations with smooth animations
- 🎨 Spotify Wrapped-style gradients and slide-based presentation
- 📈 Comprehensive statistics (sessions, messages, tool calls, projects, etc.)
- 🔥 Activity streaks and time patterns (Are you a Night Owl or Early Bird?)
- 🤖 AI-powered insights about your coding style and personality (optional)
- 🔒 Privacy-first with anonymization option
- 📦 Single HTML file output - easy to share with your team

## Quick Start

```bash
# Install dependencies (optional, only needed for AI insights)
pip install -r requirements.txt

# Generate your wrapped for the current year
python claude_code_wrapped.py

# Open the generated file
open claude-wrapped-2025.html
```

## Installation

No installation required! Just have Python 3.7+ installed.

For AI-powered insights (optional), install the Anthropic SDK:

```bash
pip install anthropic
```

## Usage

### Basic Usage

```bash
# Generate for current year (default)
python claude_code_wrapped.py

# Specific year
python claude_code_wrapped.py --year 2024

# Custom output location
python claude_code_wrapped.py --output ~/Desktop/my-wrapped.html

# Open in browser automatically after generation
python claude_code_wrapped.py --open
```

### With AI Insights

```bash
# Provide API key as argument
python claude_code_wrapped.py --api-key sk-ant-xxxxx

# Or set environment variable
export ANTHROPIC_API_KEY=sk-ant-xxxxx
python claude_code_wrapped.py

# Skip AI insights even if API key is set
python claude_code_wrapped.py --skip-llm
```

### For Sharing

```bash
# Anonymize project paths (replaces /path/to/project with Project A, B, C...)
python claude_code_wrapped.py --anonymize --output wrapped-to-share.html
```

### All Options

```bash
python claude_code_wrapped.py --help
```

**Available options:**
- `--year YYYY` - Year to generate summary for (default: current year)
- `--claude-dir PATH` - Path to .claude directory (default: ~/.claude)
- `--output FILE` or `-o FILE` - Output HTML file path (default: ./claude-wrapped-YYYY.html)
- `--api-key KEY` - Claude API key for LLM insights (or set ANTHROPIC_API_KEY)
- `--anonymize` - Anonymize project paths for sharing
- `--skip-llm` - Skip AI insights even if API key is available
- `--verbose` or `-v` - Enable verbose logging
- `--open` - Open in browser after generation

## What's Included

Your Wrapped includes:

### Essential Stats
- Total sessions and messages
- Total tool calls
- Days active in the year
- Busiest day of coding
- Most active hour
- Longest coding session
- First day you used Claude Code

### Project Insights
- Number of unique projects
- Your most worked-on project
- Top 5 projects by activity

### Time Patterns
- Activity heatmap (day of week × hour of day)
- Time-of-day classification (Night Owl 🦉, Early Bird 🌅, or Balanced ⚖️)
- Longest coding streak (consecutive days)

### Productivity Metrics
- Tasks completed (from todo tracking)
- Files edited during the year

### AI-Powered Insights (Optional, requires API key)
- **Prompting Style Analysis** - How you communicate with Claude
- **Problem Type Classification** - What you built (debugging, features, refactoring, etc.)
- **Developer Archetype** - Your unique coding personality
- **"How Claude Sees You"** - A fun, personalized description

## How It Works

1. **Reads your Claude Code history** from `~/.claude` directory
   - `stats-cache.json` - Pre-computed statistics
   - `history.jsonl` - Your conversation history
   - `todos/` - Task completion data
   - `file-history/` - File editing history

2. **Computes interesting metrics** - Activity patterns, project insights, productivity stats

3. **Optionally generates AI insights** - Uses Claude API to analyze your coding style

4. **Creates a beautiful HTML file** - All CSS/JS inline, works offline, no dependencies

## Privacy

- ✅ All data stays local - reads from `~/.claude` only
- ✅ No data sent anywhere except optional Claude API calls for AI insights
- ✅ Use `--anonymize` to replace project paths with generic names (Project A, B, C...)
- ✅ Generated HTML works completely offline
- ✅ Safe to share the anonymized version with your team

## Examples

### Example 1: Quick Personal Wrapped

```bash
python claude_code_wrapped.py --year 2025 --open
```

This generates your 2025 wrapped and opens it in your browser.

### Example 2: Team Share with AI Insights

```bash
export ANTHROPIC_API_KEY=sk-ant-xxxxx
python claude_code_wrapped.py --anonymize --output team-wrapped.html
```

This creates an anonymized version with AI insights that you can share with your team.

### Example 3: Year-over-Year Comparison

```bash
python claude_code_wrapped.py --year 2024 --output wrapped-2024.html
python claude_code_wrapped.py --year 2025 --output wrapped-2025.html
```

Generate wrapped for multiple years and compare!

## Keyboard Controls

When viewing your Wrapped in the browser:

- **→ Arrow** or **Space** or **Enter** - Next slide
- **← Arrow** - Previous slide
- **Mouse** - Click the Previous/Next buttons

## Requirements

- Python 3.7 or higher
- `anthropic` package (optional, only for AI insights)

The generated HTML works in any modern browser (Chrome, Firefox, Safari, Edge).

## Troubleshooting

### "Error: Required file not found"

Make sure you've used Claude Code before! The script needs:
- `~/.claude/stats-cache.json`
- `~/.claude/history.jsonl`

### "No activity found for year XXXX"

You may not have used Claude Code during that year. Try the current year or check available years in your history.

### AI insights not working

1. Make sure you have the `anthropic` package installed: `pip install anthropic`
2. Check that your API key is valid
3. Ensure you have API credits available
4. If it times out, the script will continue without AI insights

## Contributing

This is a fun year-end project! Feel free to customize the slides, add new metrics, or improve the visualizations.

Some ideas for enhancements:
- Add more chart types (pie charts, line graphs)
- Export to PDF or video
- Compare year-over-year stats
- Add more AI-powered insights
- Create shareable social media cards

## License

MIT

## Credits

Inspired by Spotify Wrapped and ChatGPT Wrapped. Built for the Claude Code community.

---

**Happy Wrapping!** 🎊

If you enjoyed your Wrapped, share it with your team (use `--anonymize` to keep your projects private)!
