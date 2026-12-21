"""Bounded synthetic pagination helper for empty-page continuation tokens."""

from collections.abc import Callable

THREE_PAGE_EMPTY_MIDDLE: dict[str | None, dict] = {
    None: {"items": [{"id": "ord-1"}], "next_token": "p2"},
    "p2": {"items": [], "next_token": "p3"},
    "p3": {"items": [{"id": "ord-2"}], "next_token": None},
}


def fetch_pages(
    fetch_page: Callable[[str | None], dict],
    *,
    stop_on_empty: bool = False,
    max_pages: int = 10,
) -> dict:
    """Fetch paginated records while bounding requests and rejecting token loops.

    When ``stop_on_empty`` is ``True`` (naive client), iteration stops as soon
    as a page returns no items even if ``next_token`` is set. When ``False``
    (guarded client), iteration follows ``next_token`` until it is ``None`` or
    blank. Raises ``ValueError`` on repeated tokens or when ``max_pages`` is
    exceeded.
    """
    if max_pages < 1:
        raise ValueError("max_pages must be at least 1")

    items: list[dict] = []
    tokens: list[str | None] = []
    seen_tokens: set[str | None] = set()
    token: str | None = None

    while True:
        if len(tokens) >= max_pages:
            raise ValueError(f"Page limit of {max_pages} exceeded")
        if token in seen_tokens:
            raise ValueError(f"Repeated continuation token: {token!r}")
        seen_tokens.add(token)
        tokens.append(token)

        page = fetch_page(token)
        batch = page["items"]
        items.extend(batch)

        if stop_on_empty and not batch:
            break

        next_token = page.get("next_token")
        if next_token is None or (
            isinstance(next_token, str) and not next_token.strip()
        ):
            break
        token = next_token

    return {"items": items, "requests": len(tokens), "tokens": tokens}
