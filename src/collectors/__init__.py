"""Data collectors for various sources."""

from .base import BaseCollector, CollectedItem
from .github import GitHubCollector, RepoConfig
from .rss import RSSCollector, FeedConfig
from .arxiv import ArxivCollector, ArxivFeedConfig

__all__ = [
    "BaseCollector",
    "CollectedItem",
    "GitHubCollector",
    "RepoConfig",
    "RSSCollector",
    "FeedConfig",
    "ArxivCollector",
    "ArxivFeedConfig",
]
