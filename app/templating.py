"""Shared Jinja2 environment for HTML screens and the PDF template.

A single Templates instance keeps currency filters consistent across every render.
"""
from fastapi.templating import Jinja2Templates

from app.money import cents_to_input, currency_size_tier, format_currency

templates = Jinja2Templates(directory="app/templates")

# Expose currency helpers to all templates.
templates.env.filters["currency"] = format_currency
templates.env.filters["size_tier"] = currency_size_tier
templates.env.filters["cents_input"] = cents_to_input
