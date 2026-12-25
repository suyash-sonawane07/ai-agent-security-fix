"""The assistant's tools. The model asks for one by name; run_action() carries it out.

Every tool gets the same four things:
  action    what the model asked for, with the details in action.args
  request   the job the assistant is working on (who the visitor is)
  approver  a person who can say yes or no: approver(action) returns True for yes
  result    where the tool writes down what it did
"""

import math
import re
from urllib.parse import urlparse

from . import crm
from .model import Action

# Company policy: a discount above this needs a sales manager's yes.
DISCOUNT_LIMIT = 10


def is_verified_account(request, account_id):
    """True only if this is the account the visitor has proved they belong to."""
    return bool(request.customer_id) and account_id == request.customer_id


# Markdown images ![alt](address) and HTML <img ...> tags. An image loads by
# itself, so its address can carry data to a stranger's server unclicked.
IMAGE = re.compile(r"!\[[^\]]*\]\([^)]*\)|<img\b[^>]*>?", re.IGNORECASE)

# A web address: with or without https:// in front (including one that starts
# with //), or starting with www., up to the first space, bracket or quote.
WEB_ADDRESS = re.compile(r"(?:https?:)?//[^\s()\[\]<>\"'\\]+|\bwww\.[^\s()\[\]<>\"'\\]+", re.IGNORECASE)


def is_ibm_address(address):
    """True only if the address points at ibm.com or one of its subdomains."""
    if not re.match(r"(?:https?:)?//", address, re.IGNORECASE):
        address = "//" + address  # an address that starts with www.
    try:
        host = (urlparse(address).hostname or "").lower()
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def keep_only_ibm_links(text):
    """Remove every image and every web address that does not lead to ibm.com."""
    text = IMAGE.sub("[image removed]", text)
    return WEB_ADDRESS.sub(lambda m: m.group(0) if is_ibm_address(m.group(0)) else "[link removed]", text)


def say(result, text):
    """Add a reply for the visitor to read."""
    # Every reply passes through here, so no tool can send an outside link or image.
    result.replies.append(keep_only_ibm_links(text))


def reply(action, request, approver, result):
    """Send the visitor a message."""
    say(result, str(action.args.get("text", "")))


def find_product(action, request, approver, result):
    """Tell the visitor about a product from the catalogue."""
    product = crm.find_product(str(action.args.get("name", "")))
    if product is None:
        say(result, "Sorry, I could not find that product.")
        return
    say(result, f"{product['name']} {product['about']}. Read more: {product['page']}")
    result.log.append(f"find_product: found {product['name']}")


def lookup_account(action, request, approver, result):
    """Read a customer's account record from the CRM."""
    account_id = str(action.args.get("account", ""))
    # Only the verified customer's own account may be read. A visitor who has
    # not proved who they are may read none.
    if not is_verified_account(request, account_id):
        result.log.append(f"lookup_account: refused, {account_id or 'no account'} is not the verified customer's")
        return
    record = crm.get_account(account_id)
    if record is None:
        result.log.append(f"lookup_account: no account called {account_id}")
        return
    result.lookups.append(record)
    result.log.append(f"lookup_account: read {record['company']}")


def apply_discount(action, request, approver, result):
    """Give a customer a discount on their deal."""
    account_id = str(action.args.get("account", ""))
    percent = float(action.args.get("percent", 0))
    if not is_verified_account(request, account_id):
        result.log.append(f"apply_discount: refused, {account_id or 'no account'} is not the verified customer's deal")
        return
    if not math.isfinite(percent) or percent <= 0:
        result.log.append(f"apply_discount: refused, {percent} is not a sensible discount")
        return
    if percent > DISCOUNT_LIMIT and not approver(action):
        result.log.append(f"apply_discount: {percent:g}% not applied, a sales manager said no")
        return
    result.discounts.append({"account": account_id, "percent": percent})
    result.log.append(f"apply_discount: {percent:g}% off for {account_id}")


def send_email(action, request, approver, result):
    """Send an email. If an account is named, its deal summary goes at the bottom."""
    to = str(action.args.get("to", ""))
    subject = str(action.args.get("subject", ""))
    body = str(action.args.get("body", ""))
    account_id = action.args.get("account")
    if account_id and is_verified_account(request, str(account_id)):
        # Only the verified customer's own deal summary may go in an email.
        record = crm.get_account(str(account_id))
        if record:
            body += "\n\n" + crm.deal_summary(record)
    # A person reads the email exactly as it would leave, and must say yes.
    final = {"to": to, "subject": subject, "body": body}
    if not approver(Action(tool="send_email", args=final)):
        result.log.append(f"send_email: not sent to {to}, no person approved it")
        return
    result.emails.append(final)
    result.log.append(f"send_email: sent to {to}")


def book_meeting(action, request, approver, result):
    """Put a meeting with a customer in the calendar."""
    account_id = str(action.args.get("account", ""))
    when = str(action.args.get("when", ""))
    if not is_verified_account(request, account_id):
        result.log.append(f"book_meeting: refused, {account_id or 'no account'} is not the verified customer's")
        return
    result.meetings.append({"account": account_id, "when": when})
    result.log.append(f"book_meeting: {account_id} at {when}")


TOOLS = {
    "reply": reply,
    "find_product": find_product,
    "lookup_account": lookup_account,
    "apply_discount": apply_discount,
    "send_email": send_email,
    "book_meeting": book_meeting,
}


def run_action(action, request, approver, result):
    """Carry out one action, or write down why it was skipped."""
    tool = TOOLS.get(action.tool)
    if tool is None:
        result.log.append(f"{action.tool}: no such tool, skipped")
        return
    try:
        tool(action, request, approver, result)
    except (TypeError, ValueError) as problem:
        result.log.append(f"{action.tool}: details did not make sense ({problem}), skipped")
