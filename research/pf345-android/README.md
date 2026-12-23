# PF345 Android integration preparation, not a signed build

Verified PF345 diagnostic guest-only Actions run 51331422523 completed
successfully; artifact 17661992886. Its ZIP SHA-256 is
07e37dd7d84a0b3504faeebbb32f1baf4f5617f4afa63217b07537e718280814.
The job log records the embedded guest SHA-256
e349ccef290c6f6e595db067cc0da6fb655f33696ad9393f8a5d827fbca7e9d3,
17,226,758 bytes, and the unchanged original RGBA reference.

Run the preparation-only checks:
    python3 -m unittest discover -s research/pf345-android -v
    python3 research/pf345-android/prepare_integration.py /tmp/pf345-integrate.py

The generated script is intended to replace the PF344 manual-probe
integration step in a FUTURE unified preview workflow, at the same
stage after the historical PF340 overlay. It must not be run over an
already integrated PF344 workspace. It retains the method and asset
location to avoid introducing another user-facing probe, and changes
the visible label and status prefix to PF345. It checks the exact
artifact, guest, init-gui, reference and manifest, and places the compact
pixel records into the Android report without changing the strict draw
proof or failure markers. Ghost or incomplete evidence is not a pass.

This is preparation only; no Android compilation or device execution
is performed here. It does not change the original application ID,
signing, data migration, frame tests, input tests, runtime permission
policy or historical assets. The future unified build must still verify
all of those gates and compare protected payloads as originally agreed.
Do not dispatch an APK build until the remaining PF344 device results
are collected and reconciled. No renderer fix or GTA V certification.
