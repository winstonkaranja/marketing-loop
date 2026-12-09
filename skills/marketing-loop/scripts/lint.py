#!/usr/bin/env python3
"""Check marketing drafts, posts and prospect addresses before a person sends anything.

Usage: python3 lint.py <folder>   (default: marketing)
Reads profile.json, prospects.json and drafts.json from the folder. Prints every problem,
grouped by prospect, and exits 1 if there is any. Standard library only.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from urllib.parse import urlparse

OPT_OUT_LINE = 'If this isn\'t relevant, reply "stop" and I won\'t email you again.'


def _body(draft: dict) -> str:
    """Return a draft body without the standard opt-out line, which the word bands exclude."""
    return str(draft.get("body", "")).replace(OPT_OUT_LINE, "").rstrip()

_URL = re.compile(r"(?:https?://|www\.)[^\s<>()\"']+", re.IGNORECASE)
_NUMBER = re.compile(r"\+?\d[\d\s-]*\d")
_PLACEHOLDER = re.compile(r"\[[^\]]+\]|\{\{.*?\}\}")
_TELLS = {
    "AI tell: 'I hope this email finds you well'": re.compile(
        r"i hope this (?:email|message) finds you well", re.IGNORECASE
    ),
    "AI tell: 'delve'": re.compile(r"\bdelv(?:e|es|ed|ing)\b", re.IGNORECASE),
    "AI tell: 'game-changer'": re.compile(r"\bgame[- ]changer", re.IGNORECASE),
    "AI tell: 'leverage' as a verb": re.compile(
        r"\b(?:leverag(?:es|ed|ing)|(?:to|can|will|we|you|they|could|should|i) leverage)\b",
        re.IGNORECASE,
    ),
    "AI tell: em dash": re.compile("—"),
}
# Claims of conversations, or of what customers say: never in the brief, so invented.
_INVENTED = re.compile(
    r"\b(?:we|i)(?:'ve| have)? (?:speak|spoke|talk|talked|chat|chatted|meet|met) (?:to|with)\b"
    r"|\b(?:keeps?|kept) (?:telling|asking|saying|returning|coming up|coming back)\b"
    r"|\b(?:tell|tells|told|telling) us\b"
    r"|\bwho ask (?:for|about) (?:this|it)\b"
    r"|\b(?:most|many) (?:of our |our )?(?:clients|customers|partners|managers|teams|people"
    r"|buyers|users|saccos|banks|firms|leaders)\b(?: \w+){0,3}? (?:ask|asks|asked|tell"
    r"|tells|say|says|said|want|wants|told)\b",
    re.IGNORECASE,
)
_RESALE = re.compile(
    r"\b(?:resell\w*|resale|white[- ]label\w*)\b"
    r"|\b(?:inside|into|fits?|within) (?:an existing |one of your |your |an |a )?"
    r"(?:support|managed services?|service) contracts?\b",
    re.IGNORECASE,
)
_OFFERS_RESALE = re.compile(r"resell|resale|partner program|white[- ]label", re.IGNORECASE)
_CURRENCY = re.compile(r"\b(KES|KSHS?|USD|EUR|GBP|UGX|TZS|RWF)\b|(US\$|\$|€|£)", re.IGNORECASE)
_CURRENCY_CODE = {"KSH": "KES", "KSHS": "KES", "US$": "USD", "$": "USD", "€": "EUR", "£": "GBP"}
# Inboxes that open tickets, or belong to a vendor's other product line: never emailed.
_SHARED = frozenset(
    "customercare customerservice customerservices customersupport care contactcentre "
    "contactcenter callcentre callcenter help helpdesk helpline support servicedesk "
    "complaints complaint feedback talktous atyourservice noreply donotreply".split()
)
_VENDORS = frozenset(
    "aws amazon azure microsoft google gcp oracle sap cisco dell hp hpe lenovo ibm vmware "
    "sophos fortinet kaspersky huawei".split()
)
_GENERIC = frozenset(
    "info contact contacts contactus enquiries enquiry inquiries inquiry hello office admin "
    "mail general reception".split()
)
_TITLES = frozenset({"mrs", "miss", "prof", "eng", "hon", "cpa", "sir"})
_SALUTE = re.compile(
    r"^(?:hi|hello|hey|dear|greetings|good (?:morning|afternoon|evening))\b[\s,]*(.*?)[\s,:.!]*$",
    re.IGNORECASE,
)
_NEUTRAL = frozenset({"", "team", "there", "all", "everyone", "sir or madam", "sir/madam"})
# Body word bands per 0-based step; the content skill asks for 10 words above each floor.
STEP_WORDS = {0: (40, 180), 1: (40, 150), 2: (30, 120)}
POST_WORDS = (120, 220)


def _host(url: str) -> str:
    """Return a URL's lower-cased host without a leading www."""
    host = urlparse(url if "://" in url else f"https://{url}").hostname or ""
    return host.removeprefix("www.")


def _local(email: str) -> tuple[str, list[str]]:
    """Return an address's local part with separators removed, and its tokens."""
    local = email.rsplit("@", 1)[0].lower()
    return re.sub(r"[._+-]", "", local), re.split(r"[._+-]+", local)


def contact_problem(email: str) -> str | None:
    """Return why an address must never be emailed, or None."""
    joined, tokens = _local(email)
    if joined in _SHARED or _SHARED.intersection(tokens):
        return "shared inbox (customer care, support or complaints)"
    if _VENDORS.intersection(tokens):
        return "vendor sales inbox for another product line"
    return None


def is_generic_inbox(email: str) -> bool:
    """Return whether an address is a company-wide inbox such as info@."""
    return _local(email)[0] in _GENERIC


def addressed_to(email: str, name: str) -> bool:
    """Return whether an address looks like the named person's own.

    shortcut: matches a name word of 3+ letters inside the local part; an
    initials-only address (jw@) counts as not theirs and gets a neutral greeting.
    """
    local = email.rsplit("@", 1)[0].lower()
    words = re.findall(r"[a-z]+", name.lower())
    return any(w in local for w in words if len(w) >= 3 and w not in _TITLES)


def _currencies(text: str) -> set[str]:
    """Return the currency codes a text names."""
    return {
        _CURRENCY_CODE.get(code.upper(), code.upper())
        for match in _CURRENCY.finditer(text)
        for code in match.groups()
        if code
    }


def _copy_problems(text: str, profile: dict | None) -> list[str]:
    """Return the rules any outgoing copy breaks, email or post."""
    problems: list[str] = []
    site = _host(profile.get('website')) if profile and profile.get('website') else ""
    for url in _URL.findall(text):
        host = _host(url.rstrip(".,;:!?"))
        if not site or (host != site and not host.endswith(f".{site}")):
            problems.append(f"link outside the profile website: {url}")
    if any(sum(c.isdigit() for c in run) >= 8 for run in _NUMBER.findall(text)):
        problems.append("contains a phone or account number")
    if _PLACEHOLDER.search(text):
        problems.append("contains a placeholder or merge token")
    problems.extend(rule for rule, pattern in _TELLS.items() if pattern.search(text))
    invented = _INVENTED.search(text)
    if invented:
        problems.append(
            f"invented market voice: {invented.group(0)!r}; use only the brief and sources"
        )
    brief = " ".join(
        str(v or "") for v in ({k: v for k, v in (profile or {}).items() if k != "updated_at"}).values()
    )
    resale = _RESALE.search(text)
    if resale and not _OFFERS_RESALE.search(brief):
        problems.append(f"resale pitch: {resale.group(0)!r}; the brief has no partner programme")
    wanted = _currencies(profile.get('price', '')) if profile else set()
    other = _currencies(text) - wanted
    if wanted and other:
        problems.append(
            f"currency {', '.join(sorted(other))} is not the brief's {', '.join(sorted(wanted))}"
        )
    return problems


def content_lint(
    draft: dict, profile: dict | None, prospect: dict | None = None
) -> list[str]:
    """Return every rule a draft breaks; empty means it may be saved."""
    problems: list[str] = []
    words = len(_body(draft).split())
    low, high = STEP_WORDS[draft['step']]
    if not low <= words <= high:
        problems.append(f"body has {words} words; needs {low}-{high}")
    # A reply keeps the original subject, so its "Re:" does not count.
    if len(re.sub(r"^re:\s*", "", draft.get('subject', ''), flags=re.IGNORECASE).split()) > 8:
        problems.append("subject is longer than 8 words")
    problems.extend(_copy_problems(f"{draft.get('subject', '')}\n{_body(draft)}", profile))
    if prospect and not addressed_to(prospect['email'], prospect.get('name', '')):
        first = next((line for line in _body(draft).splitlines() if line.strip()), "")
        salute = _SALUTE.match(first.strip()) if len(first.split()) <= 6 else None
        if salute and salute.group(1).lower() not in _NEUTRAL:
            problems.append(
                "named greeting to an address that is not that person's; open with 'Hello,'"
            )
    return problems


def post_lint(text: str, profile: dict | None) -> list[str]:
    """Return every rule a LinkedIn post breaks; empty means it may be shown."""
    words, (low, high) = len(text.split()), POST_WORDS
    problems = [] if low <= words <= high else [f"post has {words} words; needs {low}-{high}"]
    return problems + _copy_problems(text, profile)


def _load(folder: Path, name: str, default: object) -> object:
    path = folder / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else default


def main(argv: list[str]) -> int:
    folder = Path(argv[1] if len(argv) > 1 else "marketing")
    profile = _load(folder, "profile.json", None)
    prospects = {p["email"].lower(): p for p in _load(folder, "prospects.json", {"prospects": []})["prospects"]}
    batch = _load(folder, "drafts.json", {"drafts": [], "posts": []})
    found: dict[str, list[str]] = {}
    for email, prospect in prospects.items():
        problem = contact_problem(email)
        if problem:
            found.setdefault(email, []).append(f"contact: {problem}")
    for draft in batch.get("drafts", []):
        email = str(draft.get("email", "")).lower()
        for problem in content_lint(draft, profile, prospects.get(email)):
            found.setdefault(email, []).append(f"email {int(draft['step']) + 1}: {problem}")
        if OPT_OUT_LINE not in str(draft.get("body", "")):
            found.setdefault(email, []).append(f"email {int(draft['step']) + 1}: missing the opt-out line")
    for i, post in enumerate(batch.get("posts", []), 1):
        for problem in post_lint(post, profile):
            found.setdefault(f"post {i}", []).append(problem)
    for key, problems in found.items():
        print(key)
        for problem in problems:
            print(f"  - {problem}")
    print("lint: clean" if not found else f"lint: {len(found)} item(s) need fixing")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
