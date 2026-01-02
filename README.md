# Claude Code Wrapped 🎉

Generate your year-end Claude Code usage summary in the style of Spotify Wrapped!

## Features

- 📊 Beautiful interactive visualizations with smooth animations
- 🎨 Spotify Wrapped-style gradients and slide-based presentation
- 📈 Comprehensive statistics (sessions, messages, tool calls, projects, etc.)
- 🔥 Activity streaks and time patterns (Are you a Night Owl or Early Bird?)
- 🤖 AI-powered insights about your coding style and personality
- 📦 Single HTML file output - easy to share with your team
- ⚡ Works as a Claude Code plugin - just type `/wrapped`!

## Quick Start (Plugin)

```bash
# Install as a Claude Code plugin
mkdir -p ~/.claude/plugins
cd ~/.claude/plugins
git clone https://github.com/yourusername/claude-code-wrapped.git

# Restart Claude Code, then use it:
/wrapped 2025
```

Your Wrapped will automatically open in your browser! 🎉

## Alternative: Standalone Script

You can also use the original standalone script:

```bash
# Generate your wrapped for the current year
python claude_code_wrapped.py

# Open the generated file
open claude-wrapped-2025.html
```

## Installation

### As a Claude Code Plugin (Recommended)

**Manual Installation:**
```bash
mkdir -p ~/.claude/plugins
cd ~/.claude/plugins
git clone https://github.com/yourusername/claude-code-wrapped.git
```

After installation, restart Claude Code to load the plugin.

**Requirements:**
- Python 3.7+
- Claude Code v2.0.12 or higher

### As a Standalone Script

No installation required! Just have Python 3.7+ installed.

## Usage

### Plugin Usage

```bash
# Generate wrapped for current year
/wrapped

# Generate for specific year
/wrapped 2024
```

The `/wrapped` command will:
1. Collect your Claude Code usage statistics
2. Analyze your coding patterns with AI insights
3. Generate an interactive HTML visualization
4. Automatically open it in your browser

The HTML file is saved to your system temp directory and can be shared with anyone!

### Standalone Script Usage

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

**Available options:**
- `--year YYYY` - Year to generate summary for (default: current year)
- `--claude-dir PATH` - Path to .claude directory (default: ~/.claude)
- `--output FILE` or `-o FILE` - Output HTML file path (default: ./claude-wrapped-YYYY.html)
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
