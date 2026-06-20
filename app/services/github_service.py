import base64
import logging
import re
import httpx
from app.core.config import settings

logger = logging.getLogger("app.services.github")

GITHUB_URL_PATTERN = re.compile(r"^https://github\.com/([a-zA-Z0-9_.-]+)/([a-zA-Z0-9_.-]+)/?$")


class RepoData:
    def __init__(
        self,
        owner: str,
        repo: str,
        language: str | None,
        stars: int,
        description: str | None,
        readme_content: str,
        file_tree: list[str],
        commit_count: int,
        last_commit_date: str | None,
        main_files: dict[str, str],  # filename -> content
        default_branch: str,
    ):
        self.owner = owner
        self.repo = repo
        self.language = language
        self.stars = stars
        self.description = description
        self.readme_content = readme_content
        self.file_tree = file_tree
        self.commit_count = commit_count
        self.last_commit_date = last_commit_date
        self.main_files = main_files
        self.default_branch = default_branch


def _get_headers() -> dict:
    headers = {
        "Accept": "application/vnd.github.v3+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return headers


def parse_github_url(url: str) -> tuple[str, str] | None:
    match = GITHUB_URL_PATTERN.match(url.strip())
    if not match:
        return None
    return match.group(1), match.group(2)


async def fetch_repo_data(github_url: str) -> RepoData:
    parsed = parse_github_url(github_url)
    if not parsed:
        raise ValueError(f"Invalid GitHub URL: {github_url}")

    owner, repo = parsed
    headers = _get_headers()
    base_url = f"https://api.github.com/repos/{owner}/{repo}"

    async with httpx.AsyncClient(timeout=30.0) as client:
        # Fetch repo metadata
        resp = await client.get(base_url, headers=headers)
        if resp.status_code == 404:
            raise ValueError(f"Repository not found or private: {github_url}")
        if resp.status_code == 403:
            raise ValueError("GitHub API rate limit exceeded. Try again later.")
        resp.raise_for_status()
        repo_info = resp.json()

        language = repo_info.get("language")
        stars = repo_info.get("stargazers_count", 0)
        description = repo_info.get("description")
        default_branch = repo_info.get("default_branch", "main")

        # Fetch README
        readme_content = ""
        try:
            readme_resp = await client.get(f"{base_url}/readme", headers=headers)
            if readme_resp.status_code == 200:
                readme_data = readme_resp.json()
                readme_bytes = base64.b64decode(readme_data.get("content", ""))
                readme_content = readme_bytes.decode("utf-8", errors="replace")[:3000]
        except Exception as e:
            logger.warning("Could not fetch README for %s/%s: %s", owner, repo, e)

        # Fetch file tree (recursive)
        file_tree = []
        main_files = {}
        try:
            tree_resp = await client.get(
                f"{base_url}/git/trees/{default_branch}?recursive=1",
                headers=headers,
            )
            if tree_resp.status_code == 200:
                tree_data = tree_resp.json()
                all_files = [
                    item["path"]
                    for item in tree_data.get("tree", [])
                    if item["type"] == "blob"
                ]
                file_tree = all_files[:50]  # Limit to 50 files

                # Fetch content of key files
                INTERESTING_EXTENSIONS = {
                    ".py", ".js", ".ts", ".jsx", ".tsx",
                    ".json", ".yaml", ".yml", ".env.example", ".toml",
                }
                SKIP_PATTERNS = [
                    "node_modules/", ".git/", "__pycache__/",
                    "dist/", "build/", ".next/", "venv/",
                ]

                interesting = [
                    f for f in all_files
                    if any(f.endswith(ext) for ext in INTERESTING_EXTENSIONS)
                    and not any(skip in f for skip in SKIP_PATTERNS)
                    and f not in ("package-lock.json",)
                ][:15]  # Max 15 files

                for filepath in interesting:
                    try:
                        file_resp = await client.get(
                            f"{base_url}/contents/{filepath}",
                            headers=headers,
                        )
                        if file_resp.status_code == 200:
                            file_data = file_resp.json()
                            if file_data.get("size", 0) > 102400:  # Skip files > 100KB
                                continue
                            content = base64.b64decode(
                                file_data.get("content", "")
                            ).decode("utf-8", errors="replace")
                            main_files[filepath] = content[:2000]  # Max 2000 chars per file
                    except Exception:
                        pass
        except Exception as e:
            logger.warning("Could not fetch file tree for %s/%s: %s", owner, repo, e)

        # Fetch recent commits
        commit_count = 0
        last_commit_date = None
        try:
            commits_resp = await client.get(
                f"{base_url}/commits?per_page=100",
                headers=headers,
            )
            if commits_resp.status_code == 200:
                commits = commits_resp.json()
                commit_count = len(commits)
                if commits:
                    last_commit_date = (
                        commits[0].get("commit", {}).get("author", {}).get("date")
                    )
        except Exception as e:
            logger.warning("Could not fetch commits for %s/%s: %s", owner, repo, e)

        logger.info(
            "Fetched repo data for %s/%s: lang=%s, files=%d, commits=%d",
            owner, repo, language, len(file_tree), commit_count,
        )

        return RepoData(
            owner=owner,
            repo=repo,
            language=language,
            stars=stars,
            description=description,
            readme_content=readme_content,
            file_tree=file_tree,
            commit_count=commit_count,
            last_commit_date=last_commit_date,
            main_files=main_files,
            default_branch=default_branch,
        )
