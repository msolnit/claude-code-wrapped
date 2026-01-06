#!/usr/bin/env python3
"""
Claude Code Wrapped Plugin - Stats collection and HTML generation

Usage:
    # Collect stats and output JSON
    python wrapped.py collect --year 2025

    # Generate HTML with insights
    python wrapped.py generate --year 2025 --insights '{"problem_types": {...}, "archetype": "...", "narrative": "..."}'
"""

import argparse
import json
import os
import sys
import webbrowser
import tempfile
from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Load environment variables from .env file if it exists
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # dotenv not installed, will use system env vars only


# ============================================================================
# Data Reader
# ============================================================================

class DataReader:
    """Reads and validates data from ~/.claude directory"""

    def __init__(self, claude_dir: Path, year: Optional[int] = None):
        self.claude_dir = claude_dir
        self.year = year or datetime.now().year
        self._cache = {}
        self._validate()

    def _validate(self):
        """Validate that required files exist"""
        required_files = ['stats-cache.json', 'history.jsonl']
        for filename in required_files:
            filepath = self.claude_dir / filename
            if not filepath.exists():
                raise FileNotFoundError(f"Required file not found: {filepath}")

    def read_stats_cache(self) -> dict:
        """Read and parse stats-cache.json"""
        if 'stats_cache' in self._cache:
            return self._cache['stats_cache']

        cache_file = self.claude_dir / 'stats-cache.json'
        with open(cache_file, 'r') as f:
            data = json.load(f)
            self._cache['stats_cache'] = data
            return data

    def read_history(self) -> List[dict]:
        """Read history.jsonl and filter by year"""
        if 'history' in self._cache:
            return self._cache['history']

        history_file = self.claude_dir / 'history.jsonl'
        history = []

        with open(history_file, 'r') as f:
            for line in f:
                try:
                    entry = json.loads(line.strip())
                    # Filter by year - timestamp is Unix milliseconds
                    if 'timestamp' in entry:
                        timestamp = datetime.fromtimestamp(entry['timestamp'] / 1000)
                        if timestamp.year == self.year:
                            history.append(entry)
                except json.JSONDecodeError:
                    continue

        self._cache['history'] = history
        return history

    def read_todos(self) -> dict:
        """Read todo completion data from todos/ directory"""
        todos_dir = self.claude_dir / 'todos'
        if not todos_dir.exists():
            return {}

        todos_data = {}
        for todo_file in todos_dir.glob('*.json'):
            try:
                with open(todo_file, 'r') as f:
                    data = json.load(f)
                    session_id = todo_file.stem
                    todos_data[session_id] = data
            except (json.JSONDecodeError, IOError):
                continue

        return todos_data

    def read_file_history(self) -> dict:
        """Read file editing history from file-history/ directory"""
        file_history_dir = self.claude_dir / 'file-history'
        if not file_history_dir.exists():
            return {}

        file_history = {}
        for history_file in file_history_dir.glob('*.jsonl'):
            session_id = history_file.stem
            files_edited = set()

            try:
                with open(history_file, 'r') as f:
                    for line in f:
                        try:
                            entry = json.loads(line.strip())
                            if 'file' in entry:
                                files_edited.add(entry['file'])
                        except json.JSONDecodeError:
                            continue
                file_history[session_id] = list(files_edited)
            except IOError:
                continue

        return file_history


# ============================================================================
# Data Aggregator
# ============================================================================

class DataAggregator:
    """Computes statistics and aggregations from raw data"""

    def __init__(self, reader: DataReader):
        self.reader = reader

    def compute_essential_stats(self) -> dict:
        """Compute essential statistics"""
        stats_cache = self.reader.read_stats_cache()
        history = self.reader.read_history()

        # Get daily activity for the year
        daily_activity = stats_cache.get('dailyActivity', [])

        # Convert list to dict and filter by year, also sum messages and sessions
        year_activity = {}
        total_messages = 0
        total_sessions = 0
        for entry in daily_activity:
            date = entry.get('date', '')
            if date.startswith(str(self.reader.year)):
                year_activity[date] = entry.get('messageCount', 0)
                total_messages += entry.get('messageCount', 0)
                total_sessions += entry.get('sessionCount', 0)

        days_active = len(year_activity)

        # Find busiest day
        busiest_day = max(year_activity.items(), key=lambda x: x[1])[0] if year_activity else None

        # Calculate longest streak
        longest_streak = self._calculate_streak(year_activity)

        # Find first session date for this year
        first_session_date = min(year_activity.keys()) if year_activity else None

        # Get most active hour
        hour_counts = stats_cache.get('hourCounts', {})
        most_active_hour = max(hour_counts.items(), key=lambda x: x[1])[0] if hour_counts else None

        # Calculate longest session (cap at 24 hours)
        longest_session = self._calculate_longest_session(history)

        return {
            'total_sessions': total_sessions,
            'total_messages': total_messages,
            'days_active': days_active,
            'busiest_day': busiest_day,
            'most_active_hour': most_active_hour,
            'longest_session_hours': longest_session,
            'first_session_date': first_session_date,
            'longest_streak_days': longest_streak
        }

    def _calculate_streak(self, daily_activity: dict) -> int:
        """Calculate longest consecutive days streak"""
        if not daily_activity:
            return 0

        dates = sorted(daily_activity.keys())
        max_streak = 1
        current_streak = 1

        for i in range(1, len(dates)):
            prev_date = datetime.fromisoformat(dates[i - 1])
            curr_date = datetime.fromisoformat(dates[i])
            diff = (curr_date - prev_date).days

            if diff == 1:
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 1

        return max_streak

    def _calculate_longest_session(self, history: List[dict]) -> float:
        """Calculate longest session duration in hours (capped at 24)"""
        sessions = defaultdict(list)

        for entry in history:
            session_id = entry.get('sessionId')
            if session_id and 'timestamp' in entry:
                timestamp = datetime.fromtimestamp(entry['timestamp'] / 1000)
                sessions[session_id].append(timestamp)

        max_duration = 0.0
        for session_id, timestamps in sessions.items():
            if len(timestamps) >= 2:
                duration = (max(timestamps) - min(timestamps)).total_seconds() / 3600
                # Cap at 24 hours to avoid unrealistic values
                duration = min(duration, 24.0)
                max_duration = max(max_duration, duration)

        return round(max_duration, 1)

    def compute_project_insights(self) -> dict:
        """Analyze project patterns from projects/ directory"""
        projects_dir = self.reader.claude_dir / 'projects'

        if not projects_dir.exists():
            return {
                'unique_projects': 0,
                'most_worked_project': None,
                'top_projects': []
            }

        project_counts = defaultdict(int)
        year_str = str(self.reader.year)

        # Count messages from each project's session files
        for project_dir in projects_dir.iterdir():
            if not project_dir.is_dir():
                continue

            for session_file in project_dir.glob('*.jsonl'):
                try:
                    with open(session_file, 'r') as f:
                        for line in f:
                            try:
                                entry = json.loads(line)
                                # Filter by year from timestamp
                                timestamp = entry.get('timestamp', '')
                                if timestamp and timestamp.startswith(year_str):
                                    # Convert dir name back to readable path
                                    project_counts[project_dir.name] += 1
                            except json.JSONDecodeError:
                                continue
                except IOError:
                    continue

        if not project_counts:
            return {
                'unique_projects': 0,
                'most_worked_project': None,
                'top_projects': []
            }

        # Sort by message count
        sorted_projects = sorted(project_counts.items(), key=lambda x: x[1], reverse=True)

        # Extract project names from directory names
        top_projects = []
        for project_dir_name, count in sorted_projects[:5]:
            # Convert -Users-matt-solnit-Documents-PearlHealth-project to project name
            # Directory names like: -Users-matt-solnit-Tools-Jen-COA
            parts = project_dir_name.replace('-Users-matt-solnit-', '').split('-')
            # Remove common prefixes like Documents, Tools
            while len(parts) > 1 and parts[0] in ('Documents', 'Tools'):
                parts.pop(0)
            # If only PearlHealth remains, keep it; otherwise remove it as prefix
            if len(parts) > 1 and parts[0] == 'PearlHealth':
                parts.pop(0)
            # Join remaining parts (handles names like "Jen-COA" or "roster-management")
            project_name = '-'.join(parts) if parts else project_dir_name
            top_projects.append({
                'name': project_name,
                'path': project_dir_name,
                'message_count': count
            })

        most_worked = top_projects[0] if top_projects else None

        return {
            'unique_projects': len(project_counts),
            'most_worked_project': most_worked,
            'top_projects': top_projects
        }

    def compute_time_patterns(self) -> dict:
        """Analyze time patterns and activity"""
        stats_cache = self.reader.read_stats_cache()
        history = self.reader.read_history()

        hour_counts = stats_cache.get('hourCounts', {})

        # Build activity heatmap (day of week × hour)
        heatmap = self._build_activity_heatmap(history)

        # Classify time of day preference
        time_classification = self._classify_time_preference(hour_counts)

        # Calculate time period breakdown
        time_breakdown = {
            'Morning (6am-12pm)': sum(hour_counts.get(str(h), 0) for h in range(6, 12)),
            'Afternoon (12pm-6pm)': sum(hour_counts.get(str(h), 0) for h in range(12, 18)),
            'Evening (6pm-12am)': sum(hour_counts.get(str(h), 0) for h in range(18, 24)),
            'Night (12am-6am)': sum(hour_counts.get(str(h), 0) for h in range(0, 6))
        }

        return {
            'hour_counts': hour_counts,
            'activity_heatmap': heatmap,
            'time_classification': time_classification,
            'time_breakdown': time_breakdown
        }

    def _build_activity_heatmap(self, history: List[dict]) -> dict:
        """Build 7x24 activity heatmap"""
        heatmap = defaultdict(int)

        for entry in history:
            if 'timestamp' in entry:
                timestamp = datetime.fromtimestamp(entry['timestamp'] / 1000)
                day_of_week = timestamp.weekday()  # 0=Monday, 6=Sunday
                hour = timestamp.hour
                heatmap[f"{day_of_week}-{hour}"] += 1

        return dict(heatmap)

    def _classify_time_preference(self, hour_counts: dict) -> str:
        """Classify as Night Owl, Early Bird, or Balanced Coder"""
        if not hour_counts:
            return "Balanced Coder"

        total = sum(hour_counts.values())
        if total == 0:
            return "Balanced Coder"

        # Calculate percentages for different time periods
        morning = sum(hour_counts.get(str(h), 0) for h in range(6, 12)) / total  # 6am-12pm
        afternoon = sum(hour_counts.get(str(h), 0) for h in range(12, 18)) / total  # 12pm-6pm
        evening = sum(hour_counts.get(str(h), 0) for h in range(18, 24)) / total  # 6pm-12am
        night = sum(hour_counts.get(str(h), 0) for h in range(0, 6)) / total  # 12am-6am

        evening_night = evening + night

        # Classification logic
        if morning >= 0.5:
            return "Early Bird"
        elif evening_night >= 0.6:
            return "Night Owl"
        else:
            return "Balanced Coder"

    def compute_productivity_stats(self) -> dict:
        """Compute productivity metrics"""
        todos = self.reader.read_todos()
        file_history = self.reader.read_file_history()

        # Count completed tasks
        tasks_completed = 0
        tasks_total = 0
        for session_id, session_todos in todos.items():
            if isinstance(session_todos, list):
                for todo in session_todos:
                    tasks_total += 1
                    if todo.get('status') == 'completed':
                        tasks_completed += 1

        # Count unique files edited
        all_files = set()
        for session_id, files in file_history.items():
            all_files.update(files)
        files_edited = len(all_files)

        # Get tool type statistics
        tool_types = self._compute_tool_types()

        return {
            'tasks_completed': tasks_completed,
            'tasks_total': tasks_total,
            'files_edited': files_edited,
            'tool_types': tool_types
        }

    def _compute_tool_types(self) -> dict:
        """Compute tool type usage from project sessions"""
        projects_dir = self.reader.claude_dir / 'projects'
        if not projects_dir.exists():
            return {}

        tool_counts = defaultdict(int)

        # Scan all project session files
        for session_file in projects_dir.glob('**/session-*.json'):
            try:
                with open(session_file, 'r') as f:
                    session_data = json.load(f)
                    for message in session_data.get('messages', []):
                        if message.get('role') == 'assistant':
                            for block in message.get('content', []):
                                if block.get('type') == 'tool_use':
                                    tool_name = block.get('name')
                                    if tool_name:
                                        tool_counts[tool_name] += 1
            except (json.JSONDecodeError, IOError):
                continue

        # Return top 3 tools
        sorted_tools = sorted(tool_counts.items(), key=lambda x: x[1], reverse=True)
        return dict(sorted_tools[:3])


# ============================================================================
# HTML Generator
# ============================================================================

class HTMLGenerator:
    """Generates self-contained HTML visualization"""

    def __init__(self, data: dict, output_path: Path):
        self.data = data
        self.output_path = output_path

    def generate(self):
        """Generate complete HTML file"""
        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Claude Code Wrapped {self.data['year']}</title>
    <style>
{self._get_css()}
    </style>
</head>
<body>
    <div id="app"></div>
    <div class="controls">
        <button class="control-btn" id="prev">Previous</button>
        <span class="progress"><span id="current-slide">1</span> / <span id="total-slides">0</span></span>
        <button class="control-btn" id="next">Next</button>
    </div>

    <script>
const wrappedData = {json.dumps(self.data, indent=2)};

{self._get_javascript()}
    </script>
</body>
</html>"""

        with open(self.output_path, 'w') as f:
            f.write(html)

        print(f"\n✅ Success! Your Wrapped is ready at: {self.output_path}")
        file_size = self.output_path.stat().st_size / 1024
        print(f"   File size: {file_size:.2f} KB")

    def _get_css(self) -> str:
        """Return inline CSS"""
        # Read CSS from original file and return it
        # For now, I'll create a minimal version
        return """
/* Reset and base styles */
* {
    margin: 0;
    padding: 0;
    box-sizing: border-box;
}

body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Helvetica', 'Arial', sans-serif;
    background: #121212;
    color: #ffffff;
    overflow: hidden;
}

/* Color palette */
:root {
    --gradient-1: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    --gradient-2: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
    --gradient-3: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
    --gradient-4: linear-gradient(135deg, #43e97b 0%, #38f9d7 100%);
    --gradient-5: linear-gradient(135deg, #fa709a 0%, #fee140 100%);
}

/* Slides */
.slide {
    width: 100vw;
    height: 100vh;
    display: flex;
    flex-direction: column;
    justify-content: center;
    align-items: center;
    padding: 4rem;
    position: absolute;
    top: 0;
    left: 0;
    opacity: 0;
    transform: translateY(50px);
    transition: opacity 0.8s cubic-bezier(0.4, 0, 0.2, 1),
                transform 0.8s cubic-bezier(0.4, 0, 0.2, 1);
}

.slide.active {
    opacity: 1;
    transform: translateY(0);
}

.slide-title {
    font-size: 4rem;
    font-weight: 800;
    margin-bottom: 1rem;
    letter-spacing: -0.02em;
    text-align: center;
}

.slide-content {
    font-size: 6rem;
    font-weight: 900;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
    margin: 2rem 0;
    text-align: center;
}

.slide-subtitle {
    font-size: 2rem;
    color: rgba(255, 255, 255, 0.8);
    text-align: center;
}

.slide-list {
    list-style: none;
    font-size: 2rem;
    text-align: left;
    max-width: 800px;
}

.slide-list li {
    padding: 1rem;
    margin: 0.5rem 0;
    background: rgba(255, 255, 255, 0.1);
    border-radius: 8px;
    opacity: 0;
    transform: translateX(-50px);
}

.slide-list li.visible {
    opacity: 1;
    transform: translateX(0);
    transition: all 0.6s cubic-bezier(0.4, 0, 0.2, 1);
}

/* Charts */
.chart-container {
    width: 80%;
    max-width: 800px;
    margin: 2rem 0;
}

.heatmap {
    display: grid;
    grid-template-columns: repeat(24, 1fr);
    gap: 4px;
}

.heatmap-cell {
    aspect-ratio: 1;
    border-radius: 4px;
    transition: transform 0.3s ease;
}

.heatmap-cell:hover {
    transform: scale(1.2);
    z-index: 10;
}

.bar-chart {
    display: flex;
    align-items: flex-end;
    justify-content: space-between;
    height: 300px;
    gap: 4px;
}

.bar {
    flex: 1;
    background: var(--gradient-1);
    border-radius: 8px 8px 0 0;
    transition: all 0.6s cubic-bezier(0.4, 0, 0.2, 1);
    position: relative;
}

.bar:hover {
    opacity: 0.8;
}

/* Horizontal bar chart */
.horizontal-bar-chart {
    width: 100%;
    max-width: 700px;
    display: flex;
    flex-direction: column;
    gap: 1.5rem;
}

.bar-row {
    display: flex;
    align-items: center;
    gap: 1rem;
}

.bar-label {
    flex: 0 0 200px;
    font-size: 1.2rem;
    color: rgba(255, 255, 255, 0.9);
    text-align: right;
}

.bar-container {
    flex: 1;
    position: relative;
    height: 40px;
    background: rgba(255, 255, 255, 0.1);
    border-radius: 20px;
    overflow: hidden;
}

.bar-fill {
    height: 100%;
    background: var(--gradient-1);
    border-radius: 20px;
    transition: width 1s cubic-bezier(0.4, 0, 0.2, 1);
    display: flex;
    align-items: center;
    justify-content: flex-end;
    padding-right: 1rem;
    min-width: 80px;
}

.bar-count {
    color: white;
    font-size: 1rem;
    font-weight: 600;
    position: absolute;
    right: 1rem;
    top: 50%;
    transform: translateY(-50%);
}

/* Controls */
.controls {
    position: fixed;
    bottom: 2rem;
    left: 50%;
    transform: translateX(-50%);
    display: flex;
    align-items: center;
    gap: 2rem;
    z-index: 100;
}

.control-btn {
    padding: 1rem 2rem;
    border-radius: 50px;
    background: rgba(255, 255, 255, 0.1);
    border: 1px solid rgba(255, 255, 255, 0.2);
    color: white;
    font-size: 1rem;
    cursor: pointer;
    backdrop-filter: blur(10px);
    transition: all 0.3s ease;
}

.control-btn:hover {
    background: rgba(255, 255, 255, 0.2);
    transform: translateY(-2px);
}

.control-btn:disabled {
    opacity: 0.3;
    cursor: not-allowed;
}

.progress {
    color: rgba(255, 255, 255, 0.7);
    font-size: 1rem;
}

/* Responsive */
@media (max-width: 768px) {
    .slide-title {
        font-size: 2.5rem;
    }

    .slide-content {
        font-size: 3.5rem;
    }

    .slide-subtitle {
        font-size: 1.5rem;
    }

    .slide-list {
        font-size: 1.5rem;
    }

    .slide {
        padding: 2rem;
    }
}
"""

    def _get_javascript(self) -> str:
        """Return inline JavaScript - simplified version"""
        return """
class WrappedApp {
    constructor(data) {
        this.data = data;
        this.currentSlide = 0;
        this.slides = this.defineSlides();
        this.init();
    }

    defineSlides() {
        const slides = [
            { id: 'intro', title: `Your Claude Code Wrapped ${this.data.year}`, content: '', subtitle: 'A look back at your year' },
            { id: 'first-session', title: 'Your journey started', content: this.formatDate(this.data.essential_stats.first_session_date) },
            { id: 'sessions', title: 'You created', content: this.formatNumber(this.data.essential_stats.total_sessions) + ' sessions' },
            { id: 'messages', title: 'You sent', content: this.formatNumber(this.data.essential_stats.total_messages) + ' messages' },
            { id: 'time', title: `You're a ${this.data.time_patterns.time_classification}`, chart: 'time-breakdown' },
            { id: 'projects-count', title: 'You worked on', content: this.formatNumber(this.data.project_insights.unique_projects) + ' projects' },
        ];

        // Add top project slide
        if (this.data.project_insights.most_worked_project) {
            slides.push({
                id: 'top-project',
                title: 'Your top project',
                content: this.data.project_insights.most_worked_project.name,
                subtitle: `${this.data.project_insights.most_worked_project.message_count} messages`
            });
        }

        // Add top 5 projects list
        if (this.data.project_insights.top_projects && this.data.project_insights.top_projects.length > 1) {
            slides.push({
                id: 'top-projects',
                title: 'Your top 5 projects',
                list: this.data.project_insights.top_projects.map(p => `${p.name} (${p.message_count} messages)`)
            });
        }

        // Add streak
        slides.push({
            id: 'streak',
            title: 'Longest streak',
            content: `${this.data.essential_stats.longest_streak_days} days`,
            subtitle: 'consecutive days of coding'
        });

        // Add LLM insights if available
        if (this.data.llm_insights) {
            if (this.data.llm_insights.problem_types && Object.keys(this.data.llm_insights.problem_types).length > 0) {
                slides.push({
                    id: 'problems',
                    title: 'What You Built',
                    chart: 'problems'
                });
            }

            if (this.data.llm_insights.archetype) {
                const archetype = this.data.llm_insights.archetype;
                // Find first " - " to split name from description
                const dashIndex = archetype.indexOf(' - ');
                if (dashIndex > 0) {
                    let name = archetype.substring(0, dashIndex);
                    // Remove "The " prefix if present
                    if (name.startsWith('The ')) {
                        name = name.substring(4);
                    }
                    const description = archetype.substring(dashIndex + 3);
                    const emoji = this.getArchetypeEmoji(name);
                    slides.push({
                        id: 'archetype',
                        title: `Your Developer Archetype: ${name} ${emoji}`,
                        text: description
                    });
                } else {
                    slides.push({
                        id: 'archetype',
                        title: 'Your Developer Archetype',
                        text: archetype
                    });
                }
            }

            if (this.data.llm_insights.narrative) {
                slides.push({
                    id: 'narrative',
                    title: 'Working Together',
                    text: this.data.llm_insights.narrative
                });
            }
        }

        // Outro
        slides.push({
            id: 'outro',
            title: `Here's to ${this.data.year + 1}!`,
            subtitle: 'Keep building amazing things with Claude Code'
        });

        return slides;
    }

    init() {
        this.renderSlides();
        this.attachEventListeners();
        this.showSlide(0);
    }

    renderSlides() {
        const app = document.getElementById('app');
        app.innerHTML = '';

        this.slides.forEach((slide, index) => {
            const slideEl = document.createElement('div');
            slideEl.className = 'slide';
            slideEl.id = `slide-${index}`;
            slideEl.style.background = this.getGradient(index);

            if (slide.title) {
                const title = document.createElement('h1');
                title.className = 'slide-title';
                title.textContent = slide.title;
                slideEl.appendChild(title);
            }

            if (slide.content) {
                const content = document.createElement('div');
                content.className = 'slide-content';
                content.textContent = slide.content;
                slideEl.appendChild(content);
            }

            if (slide.text) {
                const text = document.createElement('p');
                text.className = 'slide-subtitle';
                text.style.maxWidth = '800px';
                text.style.fontSize = '1.5rem';
                text.style.lineHeight = '1.8';
                text.textContent = slide.text;
                slideEl.appendChild(text);
            }

            if (slide.subtitle) {
                const subtitle = document.createElement('p');
                subtitle.className = 'slide-subtitle';
                subtitle.textContent = slide.subtitle;
                slideEl.appendChild(subtitle);
            }

            if (slide.list) {
                const list = document.createElement('ul');
                list.className = 'slide-list';
                slide.list.forEach(item => {
                    const li = document.createElement('li');
                    li.textContent = item;
                    list.appendChild(li);
                });
                slideEl.appendChild(list);
            }

            if (slide.chart) {
                const container = document.createElement('div');
                container.className = 'chart-container';
                this.renderChart(slide.chart, container);
                slideEl.appendChild(container);
            }

            app.appendChild(slideEl);
        });

        document.getElementById('total-slides').textContent = this.slides.length;
    }

    renderChart(chartType, container) {
        if (chartType === 'time-breakdown') {
            return this.createTimeBreakdownChart(container);
        } else if (chartType === 'problems') {
            return this.createProblemsChart(container);
        }

        return container;
    }

    createTimeBreakdownChart(container) {
        const breakdown = this.data.time_patterns.time_breakdown;
        const maxValue = Math.max(...Object.values(breakdown));

        const chart = document.createElement('div');
        chart.className = 'horizontal-bar-chart';

        Object.entries(breakdown).forEach(([period, count]) => {
            const row = document.createElement('div');
            row.className = 'bar-row';

            const label = document.createElement('div');
            label.className = 'bar-label';
            label.textContent = period;

            const barContainer = document.createElement('div');
            barContainer.className = 'bar-container';

            const bar = document.createElement('div');
            bar.className = 'bar-fill';
            const percentage = maxValue > 0 ? (count / maxValue) * 100 : 0;
            bar.style.width = `${percentage}%`;

            const countLabel = document.createElement('span');
            countLabel.className = 'bar-count';
            countLabel.textContent = `${count} sessions`;

            barContainer.appendChild(bar);
            barContainer.appendChild(countLabel);

            row.appendChild(label);
            row.appendChild(barContainer);
            chart.appendChild(row);
        });

        container.appendChild(chart);
        return container;
    }

    createProblemsChart(container) {
        const problems = this.data.llm_insights.problem_types;
        const list = document.createElement('ul');
        list.className = 'slide-list';

        const sorted = Object.entries(problems).sort((a, b) => b[1] - a[1]);
        sorted.forEach(([type, count]) => {
            const li = document.createElement('li');
            li.textContent = `${this.capitalize(type)}: ${count}`;
            list.appendChild(li);
        });

        container.appendChild(list);
        return container;
    }

    capitalize(str) {
        return str.replace(/_/g, ' ').split(' ').map(word => word.charAt(0).toUpperCase() + word.slice(1)).join(' ');
    }

    showSlide(index) {
        const slides = document.querySelectorAll('.slide');
        slides.forEach((slide, i) => {
            if (i === index) {
                slide.classList.add('active');
            } else {
                slide.classList.remove('active');
            }
        });

        this.currentSlide = index;
        document.getElementById('current-slide').textContent = index + 1;

        // Update button states
        document.getElementById('prev').disabled = index === 0;
        document.getElementById('next').disabled = index === this.slides.length - 1;

        // Animate list items
        setTimeout(() => {
            const listItems = slides[index].querySelectorAll('.slide-list li');
            listItems.forEach((item, i) => {
                setTimeout(() => {
                    item.classList.add('visible');
                }, i * 100);
            });
        }, 300);
    }

    attachEventListeners() {
        document.getElementById('prev').addEventListener('click', () => {
            if (this.currentSlide > 0) {
                this.showSlide(this.currentSlide - 1);
            }
        });

        document.getElementById('next').addEventListener('click', () => {
            if (this.currentSlide < this.slides.length - 1) {
                this.showSlide(this.currentSlide + 1);
            }
        });

        document.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowLeft' && this.currentSlide > 0) {
                this.showSlide(this.currentSlide - 1);
            } else if (e.key === 'ArrowRight' && this.currentSlide < this.slides.length - 1) {
                this.showSlide(this.currentSlide + 1);
            }
        });
    }

    getGradient(index) {
        const gradients = [
            'var(--gradient-1)',
            'var(--gradient-2)',
            'var(--gradient-3)',
            'var(--gradient-4)',
            'var(--gradient-5)'
        ];
        return gradients[index % gradients.length];
    }

    formatNumber(num) {
        return new Intl.NumberFormat().format(num);
    }

    formatDate(dateStr) {
        if (!dateStr) return 'Unknown';
        const date = new Date(dateStr);
        return date.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' });
    }

    extractArchetypeName(archetype) {
        const match = archetype.match(/^"?(The [^"]+)"?/);
        return match ? match[1] : 'Your Developer Archetype';
    }

    extractArchetypeDescription(archetype) {
        const parts = archetype.split(' - ');
        return parts.length > 1 ? parts[1] : archetype;
    }

    getArchetypeEmoji(archetypeName) {
        const name = archetypeName.toLowerCase();
        if (name.includes('night') || name.includes('midnight') || name.includes('owl')) return '🦉';
        if (name.includes('early') || name.includes('morning') || name.includes('dawn')) return '🌅';
        if (name.includes('architect') || name.includes('builder')) return '🏗️';
        if (name.includes('detective') || name.includes('investigat') || name.includes('forensic')) return '🔍';
        if (name.includes('wizard') || name.includes('magic')) return '🧙';
        if (name.includes('ninja') || name.includes('stealth')) return '🥷';
        if (name.includes('explorer') || name.includes('adventur')) return '🧭';
        if (name.includes('craftsman') || name.includes('artisan')) return '🛠️';
        if (name.includes('scientist') || name.includes('experiment')) return '🔬';
        if (name.includes('guardian') || name.includes('protector')) return '🛡️';
        if (name.includes('pioneer') || name.includes('trailblaz')) return '🚀';
        if (name.includes('mentor') || name.includes('teacher')) return '📚';
        if (name.includes('speed') || name.includes('fast') || name.includes('quick')) return '⚡';
        if (name.includes('refactor') || name.includes('clean')) return '✨';
        if (name.includes('bug') || name.includes('debug')) return '🐛';
        if (name.includes('data') || name.includes('analyst')) return '📊';
        if (name.includes('creative') || name.includes('artist')) return '🎨';
        if (name.includes('problem') || name.includes('solver')) return '💡';
        if (name.includes('code') || name.includes('coder')) return '💻';
        return '🎯';
    }
}

// Initialize app
const app = new WrappedApp(wrappedData);
"""


# ============================================================================
# Main CLI
# ============================================================================

def cmd_collect(args):
    """Collect stats and output JSON to stdout"""
    claude_dir = Path.home() / '.claude'
    if not claude_dir.exists():
        print(json.dumps({"error": f"Claude directory not found: {claude_dir}"}))
        return 1

    try:
        # Initialize reader and aggregator
        reader = DataReader(claude_dir, year=args.year)
        aggregator = DataAggregator(reader)

        # Compute all stats
        essential_stats = aggregator.compute_essential_stats()
        project_insights = aggregator.compute_project_insights()
        time_patterns = aggregator.compute_time_patterns()
        productivity_stats = aggregator.compute_productivity_stats()

        # Get sample prompts for LLM analysis
        history = reader.read_history()
        import random
        sample_prompts = random.sample(history, min(30, len(history)))
        sample_prompts_text = [p.get('display', '')[:200] for p in sample_prompts]

        # Package everything
        output_data = {
            'year': args.year,
            'essential_stats': essential_stats,
            'project_insights': project_insights,
            'time_patterns': time_patterns,
            'productivity_stats': productivity_stats,
            'sample_prompts': sample_prompts_text
        }

        # Output JSON to stdout
        print(json.dumps(output_data, indent=2))
        return 0

    except Exception as e:
        print(json.dumps({"error": str(e)}))
        return 1


def cmd_generate(args):
    """Generate HTML from stats and insights"""
    try:
        # Read stats from stdin or file
        if args.stats_file:
            with open(args.stats_file, 'r') as f:
                stats = json.load(f)
        else:
            print("Error: --stats-file required", file=sys.stderr)
            return 1

        # Parse insights JSON
        insights = None
        if args.insights:
            try:
                insights = json.loads(args.insights)
            except json.JSONDecodeError:
                print("Warning: Failed to parse insights JSON", file=sys.stderr)

        # Prepare wrapped data
        wrapped_data = {
            'year': args.year,
            'generated_at': datetime.now().isoformat(),
            'essential_stats': stats.get('essential_stats', {}),
            'project_insights': stats.get('project_insights', {}),
            'time_patterns': stats.get('time_patterns', {}),
            'productivity_stats': stats.get('productivity_stats', {}),
            'llm_insights': insights,
            'anonymized': False
        }

        # Generate output path in temp directory
        output_file = Path(tempfile.gettempdir()) / f"wrapped-{args.year}-{datetime.now().strftime('%Y%m%d-%H%M%S')}.html"

        # Generate HTML
        generator = HTMLGenerator(wrapped_data, output_file)
        generator.generate()

        # Open in browser if requested
        if args.open:
            webbrowser.open(f'file://{output_file.absolute()}')

        return 0

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


def main():
    parser = argparse.ArgumentParser(
        description='Claude Code Wrapped Plugin',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to run')

    # Collect subcommand
    collect_parser = subparsers.add_parser('collect', help='Collect stats and output JSON')
    collect_parser.add_argument('--year', type=int, default=datetime.now().year, help='Year to collect stats for')

    # Generate subcommand
    generate_parser = subparsers.add_parser('generate', help='Generate HTML from stats and insights')
    generate_parser.add_argument('--year', type=int, default=datetime.now().year, help='Year')
    generate_parser.add_argument('--stats-file', type=str, help='Path to stats JSON file')
    generate_parser.add_argument('--insights', type=str, help='Insights JSON string')
    generate_parser.add_argument('--open', action='store_true', help='Open in browser after generation')

    args = parser.parse_args()

    if args.command == 'collect':
        return cmd_collect(args)
    elif args.command == 'generate':
        return cmd_generate(args)
    else:
        parser.print_help()
        return 1


if __name__ == '__main__':
    sys.exit(main())
