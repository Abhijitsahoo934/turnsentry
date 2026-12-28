# Verify a local release

Use Python 3.10+ and a fresh folder. The source checkout works without installation.

    python -m unittest -v
    python -m tools.release export public
    python -m turnsentry pilot trial

Open trial/results.html. Expect 12 matched checks. The exported public directory contains only index.html, an offline demo using synthetic examples. Avoid publishing local traces, feedback or databases.

If using the offline kit with wheelhouse, run python -m tools.release verify wheelhouse. Compare the output against the trusted SHA256SUMS. This verifies integrity relative to that copy. It does not establish publisher identity.
