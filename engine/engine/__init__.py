"""ReelForge video engine."""

__version__ = "0.1.0"

# Use the operating system's certificate store for HTTPS (Windows/macOS keychain).
# Makes downloads work on office networks with TLS-inspecting proxies, while
# keeping certificate verification fully on.
try:
    import truststore

    truststore.inject_into_ssl()
except Exception:  # noqa: BLE001 - optional; fall back to certifi
    pass
