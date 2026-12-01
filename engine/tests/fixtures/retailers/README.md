Hand-made test fixtures for `app/sources/retailers/` (written by Claude on 2026-11-29).

They mirror the structures that the feasibility note recorded for real pages on 2026-11-29 (vault
`Research/purchase-decision-group-chat/findings/2026-11-29_agent-gia-kha-thi.md`, sections 2 and 6): robots.txt lines,
JSON-LD Product/Offer/AggregateRating shapes, a discontinued page, a page without JSON-LD. None of them is a copy of a
real page or file: texts, prices, SKUs, reviews and reviewer names are made up for the tests. No request was sent to
any retailer to make them. The domain names are the real retailers' domains because the code under test keys on them;
the tests reach them only through a fake HTTP transport.
