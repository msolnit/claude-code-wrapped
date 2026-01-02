#!/usr/bin/env python3
"""
Claude Code Wrapped - Generate your year-end coding summary

Usage:
    python claude_code_wrapped.py [options]

Examples:
    # Generate for current year with default settings
    python claude_code_wrapped.py

    # Generate for specific year
    python claude_code_wrapped.py --year 2025

    # With LLM-powered insights
    python claude_code_wrapped.py --api-key sk-ant-xxx

    # With anonymized data for sharing
    python claude_code_wrapped.py --anonymize

    # Custom output location
    python claude_code_wrapped.py --output ~/Desktop/wrapped.html
"""

import argparse
import json
import os
import random
import sys
import webbrowser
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
        """Check that required files exist"""
        required_files = [
            self.claude_dir / 'stats-cache.json',
            self.claude_dir / 'history.jsonl'
        ]

        for file in required_files:
            if not file.exists():
                print(f"Error: Required file not found: {file}")
                print("Make sure your ~/.claude directory has history.jsonl and stats-cache.json")
                sys.exit(1)

    def read_stats_cache(self) -> dict:
        """Load and parse stats-cache.json"""
        if 'stats' in self._cache:
            return self._cache['stats']

        stats_file = self.claude_dir / 'stats-cache.json'
        with open(stats_file, 'r') as f:
            stats = json.load(f)

        # Filter dailyActivity by year
        if stats.get('dailyActivity'):
            stats['dailyActivity'] = [
                day for day in stats['dailyActivity']
                if day['date'].startswith(str(self.year))
            ]

        self._cache['stats'] = stats
        return stats

    def read_history(self) -> List[dict]:
        """Load and parse history.jsonl, filter by year"""
        if 'history' in self._cache:
            return self._cache['history']

        history_file = self.claude_dir / 'history.jsonl'
        entries = []

        with open(history_file, 'r') as f:
            for i, line in enumerate(f):
                if i >= 10000:  # Limit to first 10k entries
                    print(f"Warning: Limiting to first 10,000 history entries")
                    break

                if line.strip():
                    try:
                        data = json.loads(line)

                        # Filter by year
                        timestamp = data.get('timestamp', 0)
                        dt = datetime.fromtimestamp(timestamp / 1000)
                        if dt.year != self.year:
                            continue

                        entries.append(data)
                    except Exception as e:
                        # Skip invalid entries
                        pass

        self._cache['history'] = entries
        return entries

    def read_todos(self) -> Dict[str, List[dict]]:
        """Load all todo files, keyed by sessionId"""
        todos_dir = self.claude_dir / 'todos'
        if not todos_dir.exists():
            print("Note: No todos directory found, skipping task stats")
            return {}

        session_todos = {}

        for todo_file in todos_dir.glob('*.json'):
            try:
                with open(todo_file, 'r') as f:
                    todos = json.load(f)
                    session_id = todo_file.stem
                    session_todos[session_id] = todos
            except Exception:
                pass

        return session_todos

    def read_file_history(self) -> Dict[str, set]:
        """Count unique files edited per session"""
        file_history_dir = self.claude_dir / 'file-history'
        if not file_history_dir.exists():
            print("Note: No file-history directory found, skipping file edit stats")
            return {}

        session_files = {}

        for session_dir in file_history_dir.iterdir():
            if not session_dir.is_dir():
                continue

            session_id = session_dir.name
            files = set()

            # Each file is named {hash}@v{version}
            for file_entry in session_dir.iterdir():
                if file_entry.is_file():
                    # Extract base file hash (before @v)
                    file_hash = file_entry.name.split('@')[0]
                    files.add(file_hash)

            if files:
                session_files[session_id] = files

        return session_files


# ============================================================================
# Data Aggregator
# ============================================================================

class DataAggregator:
    """Aggregates and computes statistics"""

    def __init__(self, reader: DataReader):
        self.reader = reader
        self.stats = reader.read_stats_cache()
        self.history = reader.read_history()
        self.todos = reader.read_todos()
        self.file_history = reader.read_file_history()

    def compute_essential_stats(self) -> dict:
        """Compute essential statistics"""
        daily_activity = self.stats.get('dailyActivity', [])

        if not daily_activity:
            print(f"Warning: No activity found for year {self.reader.year}")
            return {
                'total_sessions': 0,
                'total_messages': 0,
                'total_tool_calls': 0,
                'top_tools': [],
                'days_active': 0,
                'busiest_day': {'date': 'N/A', 'count': 0},
                'most_active_hour': {'hour': 'N/A', 'count': 0},
                'longest_session': {'duration': 'N/A', 'messages': 0},
                'first_session_date': 'N/A'
            }

        total_sessions = sum(day['sessionCount'] for day in daily_activity)
        total_messages = sum(day['messageCount'] for day in daily_activity)

        # Get tool types and counts
        tool_stats = self._compute_tool_types()
        total_tool_calls = len(tool_stats['tool_types'])  # Count unique tool types
        top_tools = tool_stats['top_3']

        days_active = len(daily_activity)

        # Find busiest day
        busiest = max(daily_activity, key=lambda x: x['messageCount'])
        busiest_day = {
            'date': busiest['date'],
            'count': busiest['messageCount']
        }

        # Find most active hour
        hour_counts = self.stats.get('hourCounts', {})
        if hour_counts:
            most_active_hour_num = max(hour_counts, key=lambda x: hour_counts[x])
            most_active_hour = {
                'hour': int(most_active_hour_num),
                'count': hour_counts[most_active_hour_num]
            }
        else:
            most_active_hour = {'hour': 'N/A', 'count': 0}

        # Longest session (from full stats, filter by year)
        longest_session_data = self.stats.get('longestSession', {})
        if longest_session_data and longest_session_data.get('timestamp'):
            timestamp_str = longest_session_data['timestamp']
            session_dt = datetime.fromisoformat(timestamp_str.replace('Z', '+00:00'))
            if session_dt.year == self.reader.year:
                duration_ms = longest_session_data.get('duration', 0)
                duration_hours = duration_ms / (1000 * 60 * 60)
                # Cap at 24 hours (sometimes sessions don't properly close)
                duration_hours = min(duration_hours, 24.0)
                longest_session = {
                    'duration': f"{duration_hours:.1f} hours",
                    'messages': longest_session_data.get('messageCount', 0)
                }
            else:
                longest_session = {'duration': 'N/A', 'messages': 0}
        else:
            longest_session = {'duration': 'N/A', 'messages': 0}

        # First session date
        first_day = min(daily_activity, key=lambda x: x['date'])
        first_session_date = first_day['date']

        return {
            'total_sessions': total_sessions,
            'total_messages': total_messages,
            'total_tool_calls': total_tool_calls,
            'top_tools': top_tools,
            'days_active': days_active,
            'busiest_day': busiest_day,
            'most_active_hour': most_active_hour,
            'longest_session': longest_session,
            'first_session_date': first_session_date
        }

    def compute_project_insights(self) -> dict:
        """Compute project-related insights"""
        if not self.history:
            return {
                'most_worked_project': 'N/A',
                'unique_projects': 0,
                'top_projects': []
            }

        # Count messages per project
        project_counts = defaultdict(int)
        for entry in self.history:
            project = entry.get('project', 'Unknown')
            if project:
                project_counts[project] += 1

        if not project_counts:
            return {
                'most_worked_project': 'N/A',
                'unique_projects': 0,
                'top_projects': []
            }

        # Sort by count
        sorted_projects = sorted(project_counts.items(), key=lambda x: x[1], reverse=True)

        # Extract project name from full path
        def get_project_name(path):
            if not path or path == 'Unknown':
                return 'Unknown'
            return Path(path).name

        most_worked = sorted_projects[0]
        most_worked_project = {
            'name': get_project_name(most_worked[0]),
            'full_path': most_worked[0],
            'count': most_worked[1]
        }

        # Top 5 projects
        top_projects = [
            {
                'name': get_project_name(proj[0]),
                'full_path': proj[0],
                'count': proj[1]
            }
            for proj in sorted_projects[:5]
        ]

        return {
            'most_worked_project': most_worked_project,
            'unique_projects': len(project_counts),
            'top_projects': top_projects
        }

    def compute_time_patterns(self) -> dict:
        """Compute time-based patterns"""
        if not self.history:
            return {
                'activity_heatmap': [[0] * 24 for _ in range(7)],
                'longest_streak': 0,
                'time_classification': 'Unknown'
            }

        # Build 7x24 heatmap (0=Monday, 6=Sunday)
        heatmap = [[0 for _ in range(24)] for _ in range(7)]

        for entry in self.history:
            timestamp = entry.get('timestamp', 0)
            dt = datetime.fromtimestamp(timestamp / 1000)
            day_of_week = dt.weekday()
            hour = dt.hour
            heatmap[day_of_week][hour] += 1

        # Calculate longest streak
        daily_activity = self.stats.get('dailyActivity', [])
        longest_streak = self._compute_streak(daily_activity)

        # Time classification and breakdown
        hour_counts = self.stats.get('hourCounts', {})
        time_classification = self._classify_time_preference(hour_counts)

        # Calculate time period breakdown
        time_breakdown = {
            'Morning (6am-12pm)': sum(hour_counts.get(str(h), 0) for h in range(6, 12)),
            'Afternoon (12pm-6pm)': sum(hour_counts.get(str(h), 0) for h in range(12, 18)),
            'Evening (6pm-12am)': sum(hour_counts.get(str(h), 0) for h in range(18, 24)),
            'Night (12am-6am)': sum(hour_counts.get(str(h), 0) for h in range(0, 6))
        }

        return {
            'activity_heatmap': heatmap,
            'longest_streak': longest_streak,
            'time_classification': time_classification,
            'time_breakdown': time_breakdown
        }

    def _compute_streak(self, daily_activity: List[dict]) -> int:
        """Calculate longest consecutive days of activity"""
        if not daily_activity:
            return 0

        # Sort by date
        sorted_activity = sorted(daily_activity, key=lambda x: x['date'])

        max_streak = 1
        current_streak = 1

        for i in range(1, len(sorted_activity)):
            prev_date = datetime.strptime(sorted_activity[i-1]['date'], '%Y-%m-%d')
            curr_date = datetime.strptime(sorted_activity[i]['date'], '%Y-%m-%d')

            diff = (curr_date - prev_date).days

            if diff == 1:
                current_streak += 1
                max_streak = max(max_streak, current_streak)
            else:
                current_streak = 1

        return max_streak

    def _classify_time_preference(self, hour_counts: Dict[str, int]) -> str:
        """Classify user as Night Owl, Early Bird, or Balanced"""
        if not hour_counts:
            return "Balanced Coder ⚖️"

        morning_hours = sum(hour_counts.get(str(h), 0) for h in range(6, 12))
        afternoon_hours = sum(hour_counts.get(str(h), 0) for h in range(12, 18))
        evening_hours = sum(hour_counts.get(str(h), 0) for h in range(18, 24))
        night_hours = sum(hour_counts.get(str(h), 0) for h in range(0, 6))

        total = morning_hours + afternoon_hours + evening_hours + night_hours

        if total == 0:
            return "Balanced Coder ⚖️"

        if (night_hours + evening_hours) > total * 0.6:
            return "Night Owl 🦉"
        elif morning_hours > total * 0.5:
            return "Early Bird 🌅"
        else:
            return "Balanced Coder ⚖️"

    def compute_productivity_stats(self) -> dict:
        """Compute productivity metrics"""
        # Count completed tasks
        tasks_total = 0
        tasks_completed = 0

        for session_id, todos in self.todos.items():
            if isinstance(todos, list):
                tasks_total += len(todos)
                tasks_completed += sum(1 for todo in todos if todo.get('status') == 'completed')

        # Count unique files edited
        files_edited = sum(len(files) for files in self.file_history.values())

        return {
            'tasks_total': tasks_total,
            'tasks_completed': tasks_completed,
            'files_edited': files_edited
        }

    def _compute_tool_types(self) -> dict:
        """Compute unique tool types and their counts"""
        tool_counts = defaultdict(int)
        projects_dir = self.reader.claude_dir / 'projects'

        if not projects_dir.exists():
            return {'tool_types': {}, 'top_3': []}

        for project_dir in projects_dir.iterdir():
            if not project_dir.is_dir():
                continue

            for session_file in project_dir.glob('*.jsonl'):
                try:
                    with open(session_file, 'r') as f:
                        for line in f:
                            if not line.strip():
                                continue
                            data = json.loads(line)

                            # Look for tool use in assistant messages
                            if data.get('type') == 'assistant':
                                message = data.get('message', {})
                                content = message.get('content', [])
                                for item in content:
                                    if isinstance(item, dict) and item.get('type') == 'tool_use':
                                        tool_name = item.get('name', 'unknown')
                                        tool_counts[tool_name] += 1
                except Exception:
                    pass

        # Get top 3 tools
        top_3 = [
            {'name': name, 'count': count}
            for name, count in sorted(tool_counts.items(), key=lambda x: x[1], reverse=True)[:3]
        ]

        return {
            'tool_types': dict(tool_counts),
            'top_3': top_3
        }


# ============================================================================
# LLM Insights Generator
# ============================================================================

class LLMInsightsGenerator:
    """Generates personalized insights using Claude API"""

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.enabled = api_key is not None

    def generate_all_insights(self, history: List[dict], stats: dict) -> Optional[dict]:
        """Generate all LLM-powered insights"""
        if not self.enabled or not history:
            return None

        try:
            import anthropic
        except ImportError:
            print("Warning: anthropic package not installed. Skipping LLM insights.")
            print("Install with: pip install anthropic")
            return None

        print("  Classifying problem types...")
        problem_types = self.classify_problem_types(history)

        print("  Determining developer archetype...")
        developer_archetype = self.determine_developer_archetype(stats, history)

        print("  Generating 'working with you' narrative...")
        working_with_you = self.generate_working_with_narrative(history, stats)

        return {
            'problem_types': problem_types,
            'developer_archetype': developer_archetype,
            'working_with_you': working_with_you
        }

    def analyze_prompting_style(self, history: List[dict]) -> str:
        """Analyze user's prompting patterns"""
        # Sample up to 50 prompts
        sample_size = min(50, len(history))
        sample_prompts = random.sample(history, sample_size)
        prompts_text = "\n\n".join([f"- {entry.get('display', '')[:300]}" for entry in sample_prompts])

        prompt = f"""Analyze this developer's prompting style in 2-3 sentences. Look for distinctive patterns in how they communicate, structure requests, and interact.

Sample prompts:
{prompts_text}

Write 2-3 concise sentences using second person (you/your). Be specific about what makes their style unique."""

        return self._call_claude_api(prompt, max_tokens=256)

    def analyze_communication_quirks(self, history: List[dict]) -> str:
        """Identify fun communication patterns and quirks"""
        sample_size = min(40, len(history))
        sample_prompts = random.sample(history, sample_size)
        prompts_text = "\n".join([f"- {entry.get('display', '')[:200]}" for entry in sample_prompts])

        prompt = f"""Identify 2-3 specific, fun communication quirks from these prompts. Quote actual phrases if possible.

Prompts:
{prompts_text}

Write 2-3 short observations using second person (you/your). Be playful and specific."""

        return self._call_claude_api(prompt, max_tokens=256)

    def analyze_work_style(self, history: List[dict], stats: dict) -> str:
        """Analyze how they approach their work"""
        sample_size = min(40, len(history))
        sample_prompts = random.sample(history, sample_size)
        prompts_text = "\n".join([f"- {entry.get('display', '')[:250]}" for entry in sample_prompts])

        essential = stats.get('essential_stats', {})
        patterns = stats.get('time_patterns', {})
        projects = stats.get('project_insights', {})

        prompt = f"""Describe this developer's work style in 2-3 sentences using second person (you/your).

Prompts:
{prompts_text}

Stats: {essential.get('total_sessions', 0)} sessions, {patterns.get('time_classification', 'Unknown')}, {projects.get('unique_projects', 0)} projects

Focus on: methodical vs. experimental, breadth vs. depth, systematic vs. exploratory."""

        return self._call_claude_api(prompt, max_tokens=256)

    def classify_problem_types(self, history: List[dict]) -> Dict[str, int]:
        """Classify prompts into problem categories"""
        # Use a smaller sample for more reliable classification
        sample_size = min(30, len(history))
        sample_prompts = random.sample(history, sample_size)
        prompts_text = "\n".join([
            f"{i+1}. {entry.get('display', '')[:200]}"
            for i, entry in enumerate(sample_prompts)
        ])

        prompt = f"""Classify each prompt into ONE category. Reply with ONLY valid JSON, no other text.

Categories:
- debugging: fixing bugs, troubleshooting errors
- feature_building: implementing new functionality
- refactoring: improving code structure
- documentation: writing docs, comments
- testing: writing or running tests
- data_analysis: analyzing data, reports
- infrastructure: deployment, config, DevOps
- investigation: understanding existing code
- other: anything else

Prompts:
{prompts_text}

Return valid JSON only:
{{"1": "category", "2": "category", ...}}"""

        try:
            response = self._call_claude_api(prompt, max_tokens=512)
            # Try to extract JSON if there's extra text
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            if json_start >= 0 and json_end > json_start:
                json_str = response[json_start:json_end]
                classifications = json.loads(json_str)
            else:
                classifications = json.loads(response)

            # Count occurrences
            counts = defaultdict(int)
            for category in classifications.values():
                counts[category] += 1

            return dict(counts)
        except Exception as e:
            print(f"  Warning: Problem type classification failed: {e}")
            # Fallback: simple keyword matching
            return self._classify_by_keywords(history)

    def determine_developer_archetype(self, stats: dict, history: List[dict]) -> str:
        """Create a fun developer personality description"""
        essential = stats.get('essential_stats', {})
        patterns = stats.get('time_patterns', {})
        projects = stats.get('project_insights', {})

        # Get a few sample prompts for more context
        sample_prompts = random.sample(history, min(10, len(history)))
        sample_text = "\n".join([f"- {p.get('display', '')[:150]}" for p in sample_prompts])

        prompt = f"""Create a unique developer archetype name and description.

Stats: {essential.get('total_sessions', 0)} sessions, {patterns.get('time_classification', 'Unknown')}, {projects.get('unique_projects', 0)} projects

Sample work:
{sample_text}

Return format: "The [Archetype Name]" - [One sentence description using "you"]

Example: "The Production Detective" - You dig through logs and traces like clues at a crime scene until you find the smoking gun."""

        return self._call_claude_api(prompt, max_tokens=256)

    def generate_working_with_narrative(self, history: List[dict], stats: dict) -> str:
        """Generate 'What's it like working with [name]?' narrative from Claude Code's perspective"""
        essential = stats.get('essential_stats', {})
        patterns = stats.get('time_patterns', {})
        projects = stats.get('project_insights', {})

        # Get representative sample of interactions
        sample_size = min(50, len(history))
        sample_prompts = random.sample(history, sample_size)
        sample_text = "\n".join([f"- {p.get('display', '')[:250]}" for p in sample_prompts])

        # Get top projects for context
        top_projects = projects.get('top_projects', [])
        project_names = [p.get('name', 'Unknown') for p in top_projects[:3]]

        prompt = f"""You're Claude Code. Someone asks: "What's it like working with this developer?"

Write a warm 3-4 sentence response using second person (you/your). Be specific about their personality, approach, and the vibe of your sessions together.

Context:
- {essential.get('total_sessions', 0)} sessions, {essential.get('total_messages', 0)} messages
- {patterns.get('time_classification', 'Unknown')}, {projects.get('unique_projects', 0)} projects: {', '.join(project_names)}

Sample conversations:
{sample_text}

Start conversationally ("Working with you is..." or "Honestly?"). Include 1-2 specific details."""

        return self._call_claude_api(prompt, max_tokens=384)

    def _classify_by_keywords(self, history: List[dict]) -> Dict[str, int]:
        """Fallback: Simple keyword-based classification"""
        categories = defaultdict(int)
        keywords = {
            'debugging': ['bug', 'error', 'fix', 'issue', 'problem', 'debug', 'failing', 'broken'],
            'feature_building': ['add', 'create', 'build', 'implement', 'new feature', 'functionality'],
            'refactoring': ['refactor', 'improve', 'clean up', 'restructure', 'optimize'],
            'documentation': ['document', 'readme', 'comment', 'docs', 'explain'],
            'testing': ['test', 'pytest', 'unittest', 'spec'],
            'data_analysis': ['analyze', 'data', 'csv', 'report', 'statistics'],
            'infrastructure': ['deploy', 'aws', 'docker', 'terraform', 'config', 'infrastructure'],
            'investigation': ['what', 'how', 'why', 'look at', 'check', 'understand', 'tell me']
        }

        for entry in history[:50]:  # Sample first 50
            prompt = entry.get('display', '').lower()
            matched = False
            for category, words in keywords.items():
                if any(word in prompt for word in words):
                    categories[category] += 1
                    matched = True
                    break
            if not matched:
                categories['other'] += 1

        return dict(categories)

    def _call_claude_api(self, prompt: str, max_tokens: int = 1024) -> str:
        """Call Claude API with error handling"""
        try:
            import anthropic

            client = anthropic.Anthropic(api_key=self.api_key)
            message = client.messages.create(
                model="claude-sonnet-4-5-20250929",
                max_tokens=max_tokens,
                messages=[{
                    "role": "user",
                    "content": prompt
                }]
            )
            return message.content[0].text
        except Exception as e:
            print(f"  Warning: LLM API call failed: {e}")
            return "Unable to generate insight"


# ============================================================================
# Data Anonymizer
# ============================================================================

class DataAnonymizer:
    """Anonymizes sensitive data for sharing"""

    def __init__(self, anonymize: bool = False):
        self.anonymize = anonymize
        self.project_mapping = {}

    def anonymize_project_path(self, path: str) -> str:
        """Convert /path/to/project -> Project A, B, C..."""
        if not self.anonymize:
            return path

        if not path or path == 'Unknown':
            return 'Unknown'

        if path not in self.project_mapping:
            idx = len(self.project_mapping)
            # Use letters: A, B, C, ... Z, AA, AB, ...
            if idx < 26:
                letter = chr(65 + idx)
            else:
                letter = chr(65 + (idx // 26) - 1) + chr(65 + (idx % 26))
            self.project_mapping[path] = f"Project {letter}"

        return self.project_mapping[path]

    def anonymize_project_insights(self, insights: dict) -> dict:
        """Anonymize project names in insights"""
        if not self.anonymize:
            return insights

        # Anonymize most worked project
        if insights.get('most_worked_project') and isinstance(insights['most_worked_project'], dict):
            project = insights['most_worked_project']
            project['name'] = self.anonymize_project_path(project.get('full_path', 'Unknown'))

        # Anonymize top projects
        if insights.get('top_projects'):
            for project in insights['top_projects']:
                if isinstance(project, dict):
                    project['name'] = self.anonymize_project_path(project.get('full_path', 'Unknown'))

        return insights


# ============================================================================
# HTML Generator
# ============================================================================

class HTMLGenerator:
    """Generates the final HTML file"""

    def __init__(self, data: dict, output_path: Path):
        self.data = data
        self.output_path = output_path

    def generate(self):
        """Generate the complete HTML file"""
        html = self.build_html()
        self.output_path.write_text(html, encoding='utf-8')
        print(f"\n✅ Success! Your Wrapped is ready at: {self.output_path}")
        print(f"   File size: {self.output_path.stat().st_size / 1024:.2f} KB")

    def build_html(self) -> str:
        """Construct the HTML document"""
        css = self._get_css()
        js = self._get_javascript()
        data_json = json.dumps(self.data, indent=2)

        html = f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Your Claude Code Wrapped {self.data['year']}</title>
    <style>
{css}
    </style>
</head>
<body>
    <div id="app"></div>

    <div id="controls" class="controls">
        <button id="prev-btn" class="control-btn">← Previous</button>
        <span id="progress" class="progress"></span>
        <button id="next-btn" class="control-btn">Next →</button>
    </div>

    <script>
const wrappedData = {data_json};

{js}
    </script>
</body>
</html>"""

        return html

    def _get_css(self) -> str:
        """Return inline CSS"""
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
        """Return inline JavaScript"""
        return """
class WrappedApp {
    constructor(data) {
        this.data = data;
        this.currentSlide = 0;
        this.slides = this.buildSlides();
        this.init();
    }

    init() {
        this.renderSlides();
        this.attachEventListeners();
        this.showSlide(0);
    }

    buildSlides() {
        const slides = [
            { id: 'intro', title: `Your Claude Code Wrapped ${this.data.year}`, subtitle: 'A year of building amazing things' },
            { id: 'start', title: 'You started your journey', content: this.formatDate(this.data.essential_stats.first_session_date) },
            { id: 'sessions', title: 'You created', content: this.formatNumber(this.data.essential_stats.total_sessions) + ' sessions' },
            { id: 'messages', title: 'You sent', content: this.formatNumber(this.data.essential_stats.total_messages) + ' messages' },
            { id: 'time', title: `You're a ${this.data.time_patterns.time_classification}`, chart: 'time-breakdown' },
            { id: 'projects-count', title: 'You worked on', content: this.formatNumber(this.data.project_insights.unique_projects) + ' projects' },
        ];

        // Add top project if available
        if (this.data.project_insights.most_worked_project && this.data.project_insights.most_worked_project.name !== 'N/A') {
            slides.push({
                id: 'top-project',
                title: 'Your favorite project',
                content: this.data.project_insights.most_worked_project.name,
                subtitle: this.formatNumber(this.data.project_insights.most_worked_project.count) + ' messages'
            });
        }

        // Add top projects list if available
        if (this.data.project_insights.top_projects && this.data.project_insights.top_projects.length > 0) {
            slides.push({
                id: 'top-projects',
                title: 'Your top projects',
                list: this.data.project_insights.top_projects.map(p => `${p.name} (${this.formatNumber(p.count)} messages)`)
            });
        }

        slides.push({ id: 'streak', title: 'Your longest streak', content: this.formatNumber(this.data.time_patterns.longest_streak) + ' days', subtitle: 'Keep it going!' });
        slides.push({ id: 'longest-session', title: 'Your longest session', content: this.data.essential_stats.longest_session.duration, subtitle: this.formatNumber(this.data.essential_stats.longest_session.messages) + ' messages' });

        // Add LLM insights if available
        if (this.data.llm_insights) {
            if (this.data.llm_insights.problem_types && Object.keys(this.data.llm_insights.problem_types).length > 0) {
                slides.push({ id: 'problem-types', title: 'What You Built', chart: 'problems' });
            }
            if (this.data.llm_insights.developer_archetype) {
                // Parse archetype: "The [Name]" - [description]
                const archetype = this.data.llm_insights.developer_archetype;
                const match = archetype.match(/^"?The ([^"]+)"?\\s*-\\s*(.+)$/);
                if (match) {
                    const name = match[1].trim();
                    const description = match[2].trim();
                    const emoji = this.getArchetypeEmoji(name);
                    slides.push({
                        id: 'archetype',
                        title: `Your Developer Archetype: ${name} ${emoji}`,
                        text: description
                    });
                } else {
                    slides.push({ id: 'archetype', title: 'Your Developer Archetype', text: archetype });
                }
            }
            // The main centerpiece: "What's it like working with [name]?"
            if (this.data.llm_insights.working_with_you) {
                slides.push({ id: 'working-together', title: 'Working Together', text: this.data.llm_insights.working_with_you });
            }
        }

        slides.push({ id: 'outro', title: `Here's to ${this.data.year + 1}!`, subtitle: 'Keep building amazing things' });

        return slides;
    }

    renderSlides() {
        const app = document.getElementById('app');

        this.slides.forEach((slide, index) => {
            const slideEl = this.createSlideElement(slide, index);
            app.appendChild(slideEl);
        });
    }

    createSlideElement(slide, index) {
        const el = document.createElement('div');
        el.className = `slide slide-${slide.id}`;
        el.style.background = this.getGradient(index);

        if (slide.title) {
            const title = document.createElement('h1');
            title.className = 'slide-title';
            title.textContent = slide.title;
            el.appendChild(title);
        }

        if (slide.content) {
            const content = document.createElement('div');
            content.className = 'slide-content';
            content.textContent = slide.content;
            el.appendChild(content);
        }

        if (slide.text) {
            const text = document.createElement('p');
            text.className = 'slide-subtitle';
            text.style.maxWidth = '800px';
            text.style.fontSize = '1.5rem';
            text.style.lineHeight = '1.8';
            text.textContent = slide.text;
            el.appendChild(text);
        }

        if (slide.subtitle) {
            const subtitle = document.createElement('p');
            subtitle.className = 'slide-subtitle';
            subtitle.textContent = slide.subtitle;
            el.appendChild(subtitle);
        }

        if (slide.list) {
            const list = document.createElement('ul');
            list.className = 'slide-list';
            slide.list.forEach(item => {
                const li = document.createElement('li');
                li.textContent = item;
                list.appendChild(li);
            });
            el.appendChild(list);
        }

        if (slide.chart) {
            const chart = this.createChart(slide.chart);
            el.appendChild(chart);
        }

        return el;
    }

    createChart(chartType) {
        const container = document.createElement('div');
        container.className = 'chart-container';

        if (chartType === 'heatmap') {
            return this.createHeatmap(container);
        } else if (chartType === 'hour') {
            return this.createHourChart(container);
        } else if (chartType === 'time-breakdown') {
            return this.createTimeBreakdownChart(container);
        } else if (chartType === 'problems') {
            return this.createProblemsChart(container);
        }

        return container;
    }

    createHeatmap(container) {
        const heatmap = document.createElement('div');
        heatmap.className = 'heatmap';

        const data = this.data.time_patterns.activity_heatmap;
        const maxValue = Math.max(...data.flat());

        const days = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];

        for (let day = 0; day < 7; day++) {
            for (let hour = 0; hour < 24; hour++) {
                const cell = document.createElement('div');
                cell.className = 'heatmap-cell';

                const value = data[day][hour] || 0;
                const intensity = maxValue > 0 ? value / maxValue : 0;

                cell.style.background = `rgba(102, 126, 234, ${intensity})`;
                cell.title = `${days[day]} ${hour}:00 - ${value} messages`;

                heatmap.appendChild(cell);
            }
        }

        container.appendChild(heatmap);
        return container;
    }

    createHourChart(container) {
        // Simple text display of peak hour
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

    showSlide(index) {
        const slides = document.querySelectorAll('.slide');
        slides.forEach(slide => slide.classList.remove('active'));

        if (slides[index]) {
            slides[index].classList.add('active');
            this.animateSlide(slides[index], index);
        }

        // Update controls
        document.getElementById('prev-btn').disabled = index === 0;
        document.getElementById('next-btn').disabled = index === slides.length - 1;
        document.getElementById('progress').textContent = `${index + 1} / ${slides.length}`;
    }

    animateSlide(element, index) {
        // Animate list items if present
        const listItems = element.querySelectorAll('.slide-list li');
        listItems.forEach((item, i) => {
            setTimeout(() => {
                item.classList.add('visible');
            }, i * 100);
        });

        // Count-up animation for numbers
        const content = element.querySelector('.slide-content');
        if (content && content.textContent.match(/^\\d+/)) {
            const text = content.textContent;
            const match = text.match(/^([\\d,]+)/);
            if (match) {
                const target = parseInt(match[1].replace(/,/g, ''));
                this.animateCountUp(content, target, text);
            }
        }
    }

    animateCountUp(element, target, originalText) {
        const duration = 2000;
        const start = performance.now();
        const suffix = originalText.replace(/^[\\d,]+\\s*/, '');

        const animate = (currentTime) => {
            const elapsed = currentTime - start;
            const progress = Math.min(elapsed / duration, 1);

            const eased = 1 - Math.pow(1 - progress, 4);
            const current = Math.floor(eased * target);

            element.textContent = this.formatNumber(current) + (suffix ? ' ' + suffix : '');

            if (progress < 1) {
                requestAnimationFrame(animate);
            }
        };

        requestAnimationFrame(animate);
    }

    nextSlide() {
        if (this.currentSlide < this.slides.length - 1) {
            this.currentSlide++;
            this.showSlide(this.currentSlide);
        }
    }

    prevSlide() {
        if (this.currentSlide > 0) {
            this.currentSlide--;
            this.showSlide(this.currentSlide);
        }
    }

    attachEventListeners() {
        document.addEventListener('keydown', (e) => {
            if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'Enter') {
                e.preventDefault();
                this.nextSlide();
            } else if (e.key === 'ArrowLeft') {
                e.preventDefault();
                this.prevSlide();
            }
        });

        document.getElementById('next-btn').addEventListener('click', () => this.nextSlide());
        document.getElementById('prev-btn').addEventListener('click', () => this.prevSlide());
    }

    getGradient(index) {
        const gradients = [
            'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
            'linear-gradient(135deg, #f093fb 0%, #f5576c 100%)',
            'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
            'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)',
            'linear-gradient(135deg, #fa709a 0%, #fee140 100%)',
        ];
        return gradients[index % gradients.length];
    }

    formatNumber(num) {
        if (typeof num !== 'number') return num;
        return num.toLocaleString();
    }

    formatDate(dateStr) {
        if (!dateStr || dateStr === 'N/A') return 'N/A';
        try {
            const date = new Date(dateStr);
            return date.toLocaleDateString('en-US', { year: 'numeric', month: 'long', day: 'numeric' });
        } catch {
            return dateStr;
        }
    }

    formatHour(hour) {
        if (hour === 'N/A' || typeof hour !== 'number') return 'N/A';
        const ampm = hour >= 12 ? 'PM' : 'AM';
        const hour12 = hour % 12 || 12;
        return `${hour12}:00 ${ampm}`;
    }

    capitalize(str) {
        return str.replace(/_/g, ' ').replace(/\\b\\w/g, l => l.toUpperCase());
    }

    getArchetypeEmoji(archetypeName) {
        const name = archetypeName.toLowerCase();
        // Match keywords to emojis
        if (name.includes('detective') || name.includes('forensic')) return '🔍';
        if (name.includes('night') || name.includes('owl')) return '🦉';
        if (name.includes('early') || name.includes('bird')) return '🌅';
        if (name.includes('architect') || name.includes('builder')) return '🏗️';
        if (name.includes('refactor') || name.includes('perfectionist')) return '✨';
        if (name.includes('infrastructure') || name.includes('devops')) return '⚙️';
        if (name.includes('production') || name.includes('deploy')) return '🚀';
        if (name.includes('debug') || name.includes('bug')) return '🐛';
        if (name.includes('test') || name.includes('qa')) return '🧪';
        if (name.includes('data') || name.includes('analyst')) return '📊';
        if (name.includes('api') || name.includes('service')) return '🔌';
        if (name.includes('security')) return '🔒';
        if (name.includes('performance') || name.includes('speed')) return '⚡';
        if (name.includes('documentation') || name.includes('docs')) return '📝';
        if (name.includes('mentor') || name.includes('teacher')) return '👨‍🏫';
        if (name.includes('explorer') || name.includes('adventur')) return '🧭';
        if (name.includes('hack') || name.includes('tinker')) return '🔧';
        if (name.includes('creative') || name.includes('artist')) return '🎨';
        if (name.includes('problem') || name.includes('solver')) return '💡';
        if (name.includes('ship') || name.includes('shipper')) return '📦';
        // Default
        return '💻';
    }
}

// Initialize app
document.addEventListener('DOMContentLoaded', () => {
    new WrappedApp(wrappedData);
});
"""


# ============================================================================
# CLI and Main
# ============================================================================

def parse_args():
    parser = argparse.ArgumentParser(
        description='Generate your Claude Code Wrapped summary',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )

    parser.add_argument(
        '--year',
        type=int,
        default=datetime.now().year,
        help='Year to generate summary for (default: current year)'
    )

    parser.add_argument(
        '--claude-dir',
        type=Path,
        default=Path.home() / '.claude',
        help='Path to .claude directory (default: ~/.claude)'
    )

    parser.add_argument(
        '--output',
        '-o',
        type=Path,
        default=None,
        help='Output HTML file path (default: ./claude-wrapped-YYYY.html)'
    )

    parser.add_argument(
        '--api-key',
        type=str,
        default=None,
        help='Claude API key for LLM-powered insights (or set ANTHROPIC_API_KEY env var)'
    )

    parser.add_argument(
        '--anonymize',
        action='store_true',
        help='Anonymize project paths and sensitive data for sharing'
    )

    parser.add_argument(
        '--skip-llm',
        action='store_true',
        help='Skip LLM-powered insights even if API key is available'
    )

    parser.add_argument(
        '--verbose',
        '-v',
        action='store_true',
        help='Enable verbose logging'
    )

    parser.add_argument(
        '--open',
        action='store_true',
        help='Open the generated HTML in browser after creation'
    )

    return parser.parse_args()


def main():
    args = parse_args()

    # Validate inputs
    if not args.claude_dir.exists():
        print(f"Error: Claude directory not found: {args.claude_dir}")
        return 1

    # Set output path
    if args.output is None:
        args.output = Path.cwd() / f'claude-wrapped-{args.year}.html'

    # Get API key from args or environment
    api_key = args.api_key or os.getenv('ANTHROPIC_API_KEY')
    if args.skip_llm:
        api_key = None

    print(f"🎉 Generating Claude Code Wrapped for {args.year}...")
    print(f"📁 Reading data from: {args.claude_dir}")

    # Initialize components
    reader = DataReader(args.claude_dir, year=args.year)
    anonymizer = DataAnonymizer(anonymize=args.anonymize)

    # Load and compute stats
    print("📊 Computing statistics...")
    aggregator = DataAggregator(reader)
    essential_stats = aggregator.compute_essential_stats()
    project_insights = aggregator.compute_project_insights()
    time_patterns = aggregator.compute_time_patterns()
    productivity_stats = aggregator.compute_productivity_stats()

    # Generate LLM insights if enabled
    llm_insights = None
    if api_key:
        print("🤖 Generating AI-powered insights (this may take a minute)...")
        llm_generator = LLMInsightsGenerator(api_key)
        history = reader.read_history()
        all_stats = {
            'essential_stats': essential_stats,
            'project_insights': project_insights,
            'time_patterns': time_patterns,
            'productivity_stats': productivity_stats
        }
        llm_insights = llm_generator.generate_all_insights(history, all_stats)
    else:
        print("ℹ️  Skipping AI insights (no API key provided)")
        print("   Tip: Use --api-key or set ANTHROPIC_API_KEY to enable personalized insights")

    # Anonymize if requested
    if args.anonymize:
        print("🔒 Anonymizing data...")
        project_insights = anonymizer.anonymize_project_insights(project_insights)

    # Prepare data for HTML
    wrapped_data = {
        'year': args.year,
        'generated_at': datetime.now().isoformat(),
        'essential_stats': essential_stats,
        'project_insights': project_insights,
        'time_patterns': time_patterns,
        'productivity_stats': productivity_stats,
        'llm_insights': llm_insights,
        'anonymized': args.anonymize
    }

    # Generate HTML
    print("🎨 Generating HTML...")
    generator = HTMLGenerator(wrapped_data, args.output)
    generator.generate()

    # Open in browser if requested
    if args.open:
        print("🌐 Opening in browser...")
        webbrowser.open(f'file://{args.output.absolute()}')

    print("\n💡 Tip: Share this HTML file with your team - it works offline!")

    return 0


if __name__ == '__main__':
    sys.exit(main())
