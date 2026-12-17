# Read-only delivery audit pilot

Python 3.11+. From the SACP repository root:

```sh
python -m examples.delivery_audit examples/delivery_audit/missing-iphone.fixture.json
python -m unittest discover -s tests -p test_delivery_audit.py
```

This experiment separates **sampled static deployment**, **desktop Chromium replay**, and **physical iPhone rear-camera acceptance**. It compares the existing SACP deployment lifecycle gate with a small direct check of the same normalized events. Browser and phone evidence rules are shared; the comparison is for deployment, not a head-to-head benchmark of all three checks.

The included JSON is synthetic. The test suite adds a healthy older version, rollback, failed and ambiguous executions, physical-device evidence on an older revision, and a positive control. On these fixtures the deployment outcomes agree. Do not infer a gain in detection quality, review time, or real user adoption.

Supply a snapshot from an independently controlled collector. Put the inspected source revision in `revision`. Record `accepted` only when the verified provider response identifies that deployment and revision; record `healthy` for this pilot only when that release's sampled live entrypoints and assets match the tested archive. The name represents this limited check here, not platform health or a guarantee that the entire release is byte-identical. Use scoped browser and device evidence, with an auditable reference and matching revision. Keep absent records null. No arbitrary file upload, remote execution, network or merge is performed by this command. JSON input is trusted caller data, not a signed attestation; do not use this as a gate on untrusted records.

Default exit status 0 means the report was produced; use `--require-complete` for 1 if any of these claims is unverified. Invalid input exits 2.
