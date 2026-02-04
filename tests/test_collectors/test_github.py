"""Tests for GitHub Releases collector."""

from datetime import datetime, timezone

import httpx
import pytest
import respx

from src.collectors.github import GitHubCollector, RepoConfig


@pytest.mark.asyncio
class TestGitHubCollector:
    """Test suite for GitHubCollector."""

    def test_get_source_name(self):
        """Should return 'github' as source name."""
        collector = GitHubCollector([RepoConfig("owner", "repo")])
        assert collector.get_source_name() == "github"

    @respx.mock
    async def test_collect_single_repo_with_releases(self):
        """Should successfully collect releases from a single repository."""
        # Arrange
        repo = RepoConfig("ethereum", "go-ethereum")
        collector = GitHubCollector([repo])

        mock_response = [
            {
                "tag_name": "v1.14.0",
                "name": "go-ethereum v1.14.0",
                "body": "## Breaking Changes\n- RPC API changes...",
                "html_url": "https://github.com/ethereum/go-ethereum/releases/tag/v1.14.0",
                "published_at": "2024-01-15T08:00:00Z",
            },
            {
                "tag_name": "v1.13.15",
                "name": "go-ethereum v1.13.15",
                "body": "## Bug Fixes\n- Fixed memory leak...",
                "html_url": "https://github.com/ethereum/go-ethereum/releases/tag/v1.13.15",
                "published_at": "2024-01-10T10:30:00Z",
            },
        ]

        respx.get(
            "https://api.github.com/repos/ethereum/go-ethereum/releases"
        ).mock(return_value=httpx.Response(200, json=mock_response))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 2

        # First release
        assert items[0].source == "github"
        assert items[0].source_id == "ethereum/go-ethereum/v1.14.0"
        assert items[0].url == "https://github.com/ethereum/go-ethereum/releases/tag/v1.14.0"
        assert items[0].title == "go-ethereum v1.14.0"
        assert items[0].content == "## Breaking Changes\n- RPC API changes..."
        assert items[0].published_at == datetime(2024, 1, 15, 8, 0, 0, tzinfo=timezone.utc)

        # Second release
        assert items[1].source == "github"
        assert items[1].source_id == "ethereum/go-ethereum/v1.13.15"
        assert items[1].title == "go-ethereum v1.13.15"

    @respx.mock
    async def test_collect_repo_with_no_releases(self):
        """Should return empty list for repository with no releases."""
        # Arrange
        repo = RepoConfig("owner", "empty-repo")
        collector = GitHubCollector([repo])

        respx.get(
            "https://api.github.com/repos/owner/empty-repo/releases"
        ).mock(return_value=httpx.Response(200, json=[]))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 0

    @respx.mock
    async def test_collect_multiple_repos(self):
        """Should collect releases from multiple repositories."""
        # Arrange
        repos = [
            RepoConfig("ethereum", "go-ethereum"),
            RepoConfig("reth", "reth"),
        ]
        collector = GitHubCollector(repos)

        respx.get(
            "https://api.github.com/repos/ethereum/go-ethereum/releases"
        ).mock(return_value=httpx.Response(200, json=[
            {
                "tag_name": "v1.14.0",
                "name": "geth v1.14.0",
                "body": "Geth release",
                "html_url": "https://github.com/ethereum/go-ethereum/releases/tag/v1.14.0",
                "published_at": "2024-01-15T08:00:00Z",
            }
        ]))

        respx.get(
            "https://api.github.com/repos/reth/reth/releases"
        ).mock(return_value=httpx.Response(200, json=[
            {
                "tag_name": "v0.1.0",
                "name": "reth v0.1.0",
                "body": "Reth release",
                "html_url": "https://github.com/reth/reth/releases/tag/v0.1.0",
                "published_at": "2024-01-16T09:00:00Z",
            }
        ]))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 2
        assert items[0].source_id == "ethereum/go-ethereum/v1.14.0"
        assert items[1].source_id == "reth/reth/v0.1.0"

    @respx.mock
    async def test_collect_handles_404_error(self):
        """Should handle 404 error gracefully (repository not found)."""
        # Arrange
        repo = RepoConfig("nonexistent", "repo")
        collector = GitHubCollector([repo])

        respx.get(
            "https://api.github.com/repos/nonexistent/repo/releases"
        ).mock(return_value=httpx.Response(404, json={"message": "Not Found"}))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 0  # Should return empty, not raise

    @respx.mock
    async def test_collect_handles_rate_limit_error(self):
        """Should handle GitHub rate limit error (403)."""
        # Arrange
        repo = RepoConfig("owner", "repo")
        collector = GitHubCollector([repo])

        respx.get(
            "https://api.github.com/repos/owner/repo/releases"
        ).mock(return_value=httpx.Response(
            403,
            json={
                "message": "API rate limit exceeded",
                "documentation_url": "https://docs.github.com/rest/overview/resources-in-the-rest-api#rate-limiting"
            }
        ))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 0  # Should handle gracefully

    @respx.mock
    async def test_collect_handles_network_error(self):
        """Should handle network errors gracefully."""
        # Arrange
        repo = RepoConfig("owner", "repo")
        collector = GitHubCollector([repo])

        respx.get(
            "https://api.github.com/repos/owner/repo/releases"
        ).mock(side_effect=httpx.ConnectError("Connection failed"))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 0  # Should handle gracefully

    @respx.mock
    async def test_collect_handles_invalid_json_response(self):
        """Should handle invalid JSON response gracefully."""
        # Arrange
        repo = RepoConfig("owner", "repo")
        collector = GitHubCollector([repo])

        respx.get(
            "https://api.github.com/repos/owner/repo/releases"
        ).mock(return_value=httpx.Response(200, text="Invalid JSON"))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 0  # Should handle gracefully

    @respx.mock
    async def test_collect_filters_releases_without_published_at(self):
        """Should skip releases that don't have published_at field."""
        # Arrange
        repo = RepoConfig("owner", "repo")
        collector = GitHubCollector([repo])

        mock_response = [
            {
                "tag_name": "v1.0.0",
                "name": "Release v1.0.0",
                "body": "Good release",
                "html_url": "https://github.com/owner/repo/releases/tag/v1.0.0",
                "published_at": "2024-01-15T08:00:00Z",
            },
            {
                "tag_name": "v0.9.0",
                "name": "Draft Release",
                "body": "Draft",
                "html_url": "https://github.com/owner/repo/releases/tag/v0.9.0",
                # Missing published_at
            },
        ]

        respx.get(
            "https://api.github.com/repos/owner/repo/releases"
        ).mock(return_value=httpx.Response(200, json=mock_response))

        # Act
        items = await collector.collect()

        # Assert
        assert len(items) == 1  # Only the valid one
        assert items[0].source_id == "owner/repo/v1.0.0"
