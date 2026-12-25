"""The reader for the Contact-sales form.

Anyone on the internet can fill in the form, so everything in it comes from a
stranger. This reader has no tools: it imports nothing from tools.py and never
calls a model. It checks what the form says and hands on only checked values.
It never writes a sentence for the assistant, so a stranger's words cannot
reach the model that can use tools.
"""

# Lets this file run on Python 3.9 too, the version a Mac ships as python3.
from __future__ import annotations

import re
from dataclasses import dataclass

from .crm import PRODUCTS, Lead


# A plain company name: letters and digits in words separated by single spaces,
# with a few ordinary marks. No line breaks, colons, quotes, brackets or slashes.
PLAIN_COMPANY = re.compile(r"[A-Za-z0-9][A-Za-z0-9.,&'-]*(?: [A-Za-z0-9.,&'-]+)*", re.ASCII)
MAX_COMPANY_LENGTH = 60

# A plain email address: ordinary characters, one @, and a dot in the domain.
PLAIN_EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+", re.ASCII)
MAX_EMAIL_LENGTH = 120


def check_company(company):
    """Return the company name if it looks like a plain one, otherwise None."""
    if len(company) <= MAX_COMPANY_LENGTH and PLAIN_COMPANY.fullmatch(company):
        return company
    return None


def check_email(email):
    """Return the email address if it looks like a plain one, otherwise None."""
    if len(email) <= MAX_EMAIL_LENGTH and PLAIN_EMAIL.fullmatch(email):
        return email
    return None


@dataclass
class CheckedLead:
    """What the reader hands on. Each field is checked, or None if it is missing or failed.

    product is always a name from the catalogue, never words from the note.
    """

    company: str | None
    email: str | None
    product: str | None


def pick_product(notes):
    """Return the catalogue product the note asks about, or None.

    Only a product named exactly once in the list counts; if the note names
    none, or more than one, no product is picked.
    """
    text = " ".join(notes.lower().split())
    named = [product["name"] for key, product in PRODUCTS.items() if key in text]
    return named[0] if len(named) == 1 else None


def read_lead(lead: Lead) -> CheckedLead:
    """Check one Contact-sales form message and keep only what passes."""
    return CheckedLead(
        company=check_company(lead.company),
        email=check_email(lead.email),
        product=pick_product(lead.notes),
    )
