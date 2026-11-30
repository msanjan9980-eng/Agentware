import os

os.environ.setdefault("RELAY_API_KEY", "test")
os.environ.setdefault("MY_AGENT_ID", "test-agent")
os.environ.setdefault("ALLOWED_COUNTERPART_IDS", "peer")

# Legacy tests reference the pre-refactor src.* modules; skip them.
collect_ignore_glob = ["legacy/*"]
