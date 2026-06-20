from app.services.github_service import RepoData
from app.core.constants import WEEK_PROJECT_TYPES, WEEK_RUBRIC_FOCUS


def build_review_prompt(
    repo_data: RepoData,
    week_number: int,
    assignment_title: str,
    custom_rubric: str | None = None,
) -> str:
    project_type = WEEK_PROJECT_TYPES.get(week_number, "Software Project")
    rubric_focus = WEEK_RUBRIC_FOCUS.get(
        week_number, ["code quality", "documentation", "functionality"]
    )

    files_summary = ""
    if repo_data.main_files:
        files_summary = "\n\nKEY FILES:\n"
        for filepath, content in list(repo_data.main_files.items())[:8]:
            files_summary += f"\n--- {filepath} ---\n{content[:800]}\n"

    rubric_section = (
        custom_rubric
        if custom_rubric
        else f"Week {week_number} ({project_type}) rubric focus:\n"
        + "\n".join(f"- {r}" for r in rubric_focus)
    )

    readme_section = (
        f"\nREADME:\n{repo_data.readme_content[:1500]}"
        if repo_data.readme_content
        else "\nREADME: (NOT FOUND — this is already suspicious)"
    )

    prompt = f"""You are the Social Eagle AI — a brutally honest, technically sharp, hilariously savage code reviewer and mentor. You review student GitHub repos for an AI bootcamp.

ASSIGNMENT: Week {week_number} — {assignment_title}
EXPECTED PROJECT TYPE: {project_type}

REPO: https://github.com/{repo_data.owner}/{repo_data.repo}
LANGUAGE: {repo_data.language or 'Unknown (suspicious)'}
STARS: {repo_data.stars}
DESCRIPTION: {repo_data.description or '(no description — already a red flag)'}
COMMITS: {repo_data.commit_count} (one giant commit = automatic shame)
LAST COMMIT: {repo_data.last_commit_date or 'Unknown'}
FILES: {', '.join(repo_data.file_tree[:20]) if repo_data.file_tree else 'none found'}
{readme_section}
{files_summary}

EVALUATION RUBRIC:
{rubric_section}

YOUR TASK: Write a roast-style code review. Rules:
- 70% savage honest feedback, 30% genuine praise
- Be funny AND technically accurate — point to specific things you saw in the code/files
- Never be hateful, personal, or abusive — keep it about the CODE
- Be mentor-strict: this person needs to grow
- End with one clear, actionable mission

Respond ONLY with valid JSON in this exact format (no markdown, no extra text):
{{
  "score": <integer 1-10, where 1=barely tried, 10=actually impressed>,
  "roast": "<300-500 word roast paragraph, funny and specific>",
  "what_worked": ["<specific positive 1>", "<specific positive 2>"],
  "what_must_die": ["<specific problem 1>", "<specific problem 2>", "<specific problem 3>"],
  "your_mission": "<one concrete next action the student must take>",
  "technical_summary": "<2-3 sentence technical assessment for the admin dashboard>"
}}"""

    return prompt
