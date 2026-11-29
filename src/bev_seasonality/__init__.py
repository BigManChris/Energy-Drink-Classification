"""Classifying beverages by their demand calendar, from Google Trends."""
from . import config, trends, seasonality, lift, harmonics, entity, plots  # noqa: F401

__all__ = ["config", "trends", "seasonality", "lift", "harmonics", "entity",
           "plots"]
