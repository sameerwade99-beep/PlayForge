# PF307A: isolated external game transfer proof
Parent is successful signed preview 306 (2179b8ea). On-device staging of REPO reported 286 files, 2055.9 MiB, requested 8 vCPU / 3072 MiB / 1280x720. That report is staging evidence only.

The writer consumes the 306 snapshot manifest and creates a separate raw USTAR data disk with streamed SHA-256 checking, bounded file count and total size, path checks, exclusive creation, and no symlink following. Expected hashes are retained separately and injected into the trusted fixed diagnostic initramfs. USTAR filename/size constraints apply; unsupported entries fail closed, not silently skipped.

The host research workflow builds a real synthetic x86-64 Windows PE and stages it plus two data files. It boots the existing pinned Linux/ATA kernel in QEMU, with network disabled and snapshot-backed disk; PID1 marks the block device read-only, extracts files, checks count and independent SHA-256 manifest. A second boot flips one data byte and must reject it. Both input disk hashes must remain unchanged. No Windows file is executed. No host folder is shared.

This is a research gate, not an Android APK, not device/REPO/Wine execution, not applied guest profile or control validation. Next gate must port the writer to Android, attach the data disk to a reviewed Wine guest, and validate on-device. Existing 306 signing, application code and security gates are unmodified; the 64/64 frame test is not rerun by this research-only workflow.
