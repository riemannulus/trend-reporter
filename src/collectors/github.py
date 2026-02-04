"""GitHub Releases collector."""

import asyncio
import re
from dataclasses import dataclass, field
from datetime import datetime

import httpx

from .base import BaseCollector, CollectedItem


# Security-related keywords that make patch releases worth tracking
SECURITY_KEYWORDS = [
    "security", "vulnerability", "cve", "exploit", "attack",
    "critical", "urgent", "emergency", "patch", "fix",
    "overflow", "injection", "xss", "csrf", "rce",
]


@dataclass
class SemVer:
    """Semantic version representation."""

    major: int
    minor: int
    patch: int
    prerelease: str | None = None
    raw: str = ""

    @classmethod
    def parse(cls, version_str: str) -> "SemVer | None":
        """Parse a version string into SemVer components.

        Args:
            version_str: Version string like "v1.2.3", "1.2.3-beta", etc.

        Returns:
            SemVer instance or None if parsing fails
        """
        # Remove common prefixes
        cleaned = version_str.lstrip("vV")

        # Pattern: major.minor.patch[-prerelease]
        pattern = r"^(\d+)\.(\d+)\.(\d+)(?:-(.+))?$"
        match = re.match(pattern, cleaned)

        if not match:
            return None

        return cls(
            major=int(match.group(1)),
            minor=int(match.group(2)),
            patch=int(match.group(3)),
            prerelease=match.group(4),
            raw=version_str,
        )

    def is_major_or_minor(self) -> bool:
        """Check if this is a major or minor release (not just a patch)."""
        return self.patch == 0

    def is_prerelease(self) -> bool:
        """Check if this is a pre-release version."""
        return self.prerelease is not None


@dataclass
class RepoConfig:
    """GitHub repository configuration."""

    owner: str
    repo: str
    include_patch_releases: bool = False  # By default, skip patch releases
    security_keywords: list[str] = field(default_factory=lambda: SECURITY_KEYWORDS)


class GitHubCollector(BaseCollector):
    """Collects releases from GitHub repositories."""

    def __init__(self, repos: list[RepoConfig]):
        """Initialize GitHub collector.

        Args:
            repos: List of repository configurations to monitor
        """
        self.repos = repos
        self.base_url = "https://api.github.com"

    def get_source_name(self) -> str:
        """Return the source name identifier."""
        return "github"

    async def collect(self) -> list[CollectedItem]:
        """Collect releases from all configured repositories.

        Returns:
            List of collected release items
        """
        tasks = [self._fetch_releases(repo) for repo in self.repos]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        items: list[CollectedItem] = []
        for result in results:
            if isinstance(result, list):
                items.extend(result)
            # Silently skip exceptions

        return items

    async def _fetch_releases(self, repo: RepoConfig) -> list[CollectedItem]:
        """Fetch releases for a single repository.

        Args:
            repo: Repository configuration

        Returns:
            List of collected items from this repository
        """
        url = f"{self.base_url}/repos/{repo.owner}/{repo.repo}/releases"

        try:
            async with httpx.AsyncClient(follow_redirects=True) as client:
                response = await client.get(url, timeout=10.0)

                # Handle error responses gracefully
                if response.status_code != 200:
                    return []

                releases = response.json()

                items: list[CollectedItem] = []
                for release in releases:
                    # Skip releases without published_at (drafts)
                    if "published_at" not in release:
                        continue

                    # Apply semantic version filtering
                    if not self._should_include_release(repo, release):
                        continue

                    try:
                        item = self._parse_release(repo, release)
                        items.append(item)
                    except Exception:
                        # Skip invalid releases
                        continue

                return items

        except (httpx.HTTPError, Exception):
            # Handle network errors, JSON decode errors, etc.
            return []

    def _should_include_release(self, repo: RepoConfig, release: dict) -> bool:
        """Determine if a release should be included based on version filtering.

        Major/Minor releases are always included.
        Patch releases are only included if:
        - include_patch_releases is True, OR
        - The release contains security-related keywords

        Args:
            repo: Repository configuration
            release: Raw release data from GitHub API

        Returns:
            True if release should be included
        """
        tag_name = release.get("tag_name", "")
        semver = SemVer.parse(tag_name)

        # If we can't parse the version, include it (be conservative)
        if semver is None:
            return True

        # Skip pre-releases by default
        if semver.is_prerelease():
            return False

        # Always include major/minor releases
        if semver.is_major_or_minor():
            return True

        # For patch releases, check config or security keywords
        if repo.include_patch_releases:
            return True

        # Check for security keywords in title and body
        title = (release.get("name") or "").lower()
        body = (release.get("body") or "").lower()
        combined_text = f"{title} {body}"

        for keyword in repo.security_keywords:
            if keyword.lower() in combined_text:
                return True

        # Skip non-security patch releases
        return False

    def _parse_release(self, repo: RepoConfig, release: dict) -> CollectedItem:
        """Parse a GitHub release into a CollectedItem.

        Args:
            repo: Repository configuration
            release: Raw release data from GitHub API

        Returns:
            Parsed CollectedItem
        """
        tag_name = release["tag_name"]
        source_id = f"{repo.owner}/{repo.repo}/{tag_name}"

        # Parse ISO 8601 datetime
        published_at = datetime.fromisoformat(
            release["published_at"].replace("Z", "+00:00")
        )

        return CollectedItem(
            source="github",
            source_id=source_id,
            url=release["html_url"],
            title=release["name"],
            content=release.get("body"),
            published_at=published_at,
        )
