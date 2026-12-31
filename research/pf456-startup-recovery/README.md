# PF456 startup recovery — source-only evidence

Baseline: PF454 commit 67cfb2d881188d9c1fb4a4d1b543aba3c7edbad0.
PF455 experimental commit f672263064941383ea8080bab2d2c23e659022c3 is NOT promoted.
No changes to package identity, signing workflow, original pins, storage ownership or execution policy.

## Actual read-only audit (2027-01-01 Jordan time)

Original upstream fixture run 47554348045 succeeded, but its artifact list is empty.
The historical review workflow at PlayForge-Runtimes commit d45cd09f40ff1b61b32806b736b30b19e980846e describes original hashes.
No current android-linux-guest-review archive is listed in that repository.
Three retained fixture archives were downloaded and their transport SHA-256 values checked against their metadata.
They were inspected as ZIP data only; nothing was extracted or executed.

| Artifact ID | Original kernel | Original initramfs | Original init.c | Original package.txt |
|---|---|---|---|---|
| 17545997069 | match | mismatch | match | match |
| 17544458525 | match | mismatch | match | match |
| 17535700225 | mismatch | mismatch | match | mismatch |

The original initramfs SHA-256 pin remains bc6ff688c2c39364b3cdf2b19fc9f29559ae20cb0fcf2dd4126fa76664dbc537.
All three candidates contain a different initramfs (bcdeda37af0820f6a6e15e8b82536c5dad74fd112237ddde24ce034be95cfefd).
Matching source metadata is not evidence of binary equivalence. Do not use the candidates to replace the original trusted artifact.
Earlier PF454 recovery audit uploaded no recovered archive (run 52826988104).
No exact original recovery or device test is established.

## Source change

The PF454 source now identifies missing/redirected archives, size and digest mismatches, a rejected retained archive, and stage layout/member failures independently.
Existing retained files are left untouched. The original verification conditions and 39 existing SHA-256 literals in MainActivity are retained.
This is a diagnostic source patch, **not** an Android-validated repair or signed candidate.

## Tests

Run `python -m unittest -v` in this directory.
Local host tests: 6/6 PASS, covering exact synthetic fixture, changed member, wrong transport hash, duplicate, missing, and empty member.
Actual fixture audit: all 3 transport digests verified; 0/3 matched all original component pins.

## Release hold

Before compiling/signing any APK: recover the exact original reviewed ZIP with all five pinned Linux/firmware hashes and independently establish provenance; alternatively perform an explicit full review of a new candidate and approve it through the existing trust process. Do not alter pins simply to accept a candidate.
Then run original regression/security gates, including 64/64 acknowledgement checks where applicable, preserving package/version compatibility, existing signing identity and user data.
The Linux readiness and fixed boot probes, Wine version/prefix/launch, and real device test must be separately recorded. No signing, APK publication, merge, or installation authorized by this source-only artifact.
