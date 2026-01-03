# Claude Code Wrapped 🎉

Generate your year-end Claude Code usage summary in the style of Spotify Wrapped!

**This plugin is 100% vibe-coded. Use at your own risk.**

## Features

- 📊 Beautiful interactive visualizations with smooth animations
- 🎨 Spotify Wrapped-style gradients and slide-based presentation
- 📈 Comprehensive statistics (sessions, messages, tool calls, projects, etc.)
- 🔥 Activity streaks and time patterns (Are you a Night Owl or Early Bird?)
- 🤖 AI-powered insights about your coding style and personality
- 📦 Single HTML file output - easy to share with your team

## Quick Start

```bash
# Install as a Claude Code plugin
mkdir -p ~/.claude/plugins
cd ~/.claude/plugins
git clone https://github.com/msolnit/claude-code-wrapped.git

# Restart Claude Code, then use it:
/claude-code-wrapped:wrapped 2025
```

Your Wrapped will automatically open in your browser! 🎉

## Installation

```bash
mkdir -p ~/.claude/plugins
cd ~/.claude/plugins
git clone https://github.com/msolnit/claude-code-wrapped.git
```

After installation, restart Claude Code to load the plugin.

**Requirements:**
- Python 3.7+
- Claude Code v2.0.12 or higher

## Usage

```bash
# Generate wrapped for current year
/claude-code-wrapped:wrapped

# Generate for specific year
/claude-code-wrapped:wrapped 2024
```

The `/claude-code-wrapped:wrapped` command will:
1. Collect your Claude Code usage statistics
2. Analyze your coding patterns with AI insights
3. Generate an interactive HTML visualization
4. Automatically open it in your browser

The HTML file is saved to your system temp directory and can be shared with anyone!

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

### AI-Powered Insights
- **Prompting Style Analysis** - How you communicate with Claude
- **Problem Type Classification** - What you built (debugging, features, refactoring, etc.)
- **Developer Archetype** - Your unique coding personality
- **"How Claude Sees You"** - A fun, personalized description

## How It Works

1. **Reads your Claude Code history** from `~/.claude` directory
   - `stats-cache.json` - Pre-computed statistics
   - `projects/` - Session data per project
   - `history.jsonl` - Your conversation history

2. **Computes interesting metrics** - Activity patterns, project insights, productivity stats

3. **Generates AI insights** - Claude analyzes your coding style inline

4. **Creates a beautiful HTML file** - All CSS/JS inline, works offline, no dependencies

## Privacy

- ✅ All data stays local - reads from `~/.claude` only
- ✅ Generated HTML works completely offline
- ✅ Safe to share with your team

## Keyboard Controls

When viewing your Wrapped in the browser:

- **→ Arrow** or **Space** or **Enter** - Next slide
- **← Arrow** - Previous slide
- **Mouse** - Click the Previous/Next buttons

## Troubleshooting

### "Error: Required file not found"

Make sure you've used Claude Code before! The plugin needs:
- `~/.claude/stats-cache.json`
- `~/.claude/projects/`

### "No activity found for year XXXX"

You may not have used Claude Code during that year. Try the current year or check available years in your history.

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
