# PF456 — initramfs reproducibility evidence

Status: read-only audit; release hold remains. Date: 2027-01-01 (Jordan).

## Provenance

Original successful fixture workflow: [47554348045](https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/47554348045), source [4b49f759](https://github.com/sameerwade99-beep/PlayForge-Runtimes/commit/4b49f759bfe79b66f287fecb339cc2035d645fae).
Its original CPIO packing used sorted filenames and gzip without an original filename/timestamp, but did not normalize CPIO member timestamps or inode metadata. The original artifact is not in that run's current artifact list.

Recovered fixture workflow [51055616056](https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/51055616056) and repeat-packing workflow [51056901086](https://github.com/sameerwade99-beep/PlayForge-Runtimes/actions/runs/51056901086) both completed successfully. The latter source [39e10c06](https://github.com/sameerwade99-beep/PlayForge-Runtimes/commit/39e10c06584b6873f74903605c24081618071457) includes an explicitly identical repeated packing check. Both workflow jobs report successful fixed Linux boot in the ARM64-hosted research environment. These are historical server validations, NOT PF456 Android tests.

The newer CPIO recipe normalizes member timestamps and uses reproducible packing. The original and newer recipes are different. This is a credible explanation for differing bytes; the original ramdisk is missing, so a binary or metadata-only difference cannot be proven.

## Local read-only inspection

All three previously verified retained artifacts (17535700225, 17544458525, 17545997069) were inspected as bounded gzip/CPIO streams without extracting or executing any member. Results:
- compressed initramfs SHA-256: bcdeda37af0820f6a6e15e8b82536c5dad74fd112237ddde24ce034be95cfefd (same in all three);
- decompressed CPIO SHA-256: 89eb95742c73a583fcec3f94d9818390a8ac5d44a9a9e31b4123e08cf10712ef (same in all three);
- gzip timestamp: 0; CPIO member timestamps: 0; four entries excluding trailer;
- one regular file, init, length 785680 and SHA-256 79962d1c168205d673e878aa9b790747ce67bb198b4f1281afaa4bfec9475407 (same in all three).
The two earlier-listed matching fixtures also have the original pinned kernel, init.c, and package metadata. The third fixture does not match original kernel/package metadata and is not a valid full candidate.

## Release decision

Original approved initramfs hash remains bc6ff688c2c39364b3cdf2b19fc9f29559ae20cb0fcf2dd4126fa76664dbc537. No old or new trust pin was modified.
The preferred path is original-archive recovery from an authorized backup/device export followed by exact ZIP and five-member verification. If unavailable, the deterministic alternative requires an independent provenance/source/license review, explicit approval through the existing trust process, and a fully verified replacement archive; do not use this evidence to bypass an existing pin.
After trust verification, run existing build and regression gates, then original signing identity verification, then Android device boot/Wine tests. No APK build, signing, publication, or device install was performed in this audit.
