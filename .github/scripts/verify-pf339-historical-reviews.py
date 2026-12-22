#!/usr/bin/env python3
"""Verify historical Kotlin review provenance when short-lived artifacts expire.

Only the original GitHub Actions run, reviewed commit, numbered successful steps
and actual timestamped test output are accepted. This is NOT a rerun or a
replacement/synthetic review artifact. All current build/Android gates are
unchanged; integration still checks the actual reviewed source blob hashes.
"""
import json
import os
import pathlib
import re
import subprocess
import sys

REVIEWS = json.loads(r'''{
  "48042200253": {
    "job": 147394116663,
    "commit": "4ddb44fab40eb0170f886c76d4545bca56981a45",
    "workflow": ".github/workflows/review-189-game-frame-decoder.yml",
    "artifact": "game-frame-189-decoder-review",
    "directory": "game189-decoder-review",
    "steps": [
      {
        "number": 2,
        "name": "Retrieve pinned decoder source"
      },
      {
        "number": 3,
        "name": "Retrieve successful exact game transport evidence"
      },
      {
        "number": 4,
        "name": "Verify pinned source and exact host log"
      },
      {
        "number": 5,
        "name": "Compile and verify actual game frames using Kotlin JVM"
      },
      {
        "number": 6,
        "name": "Retain review evidence only"
      }
    ],
    "markers": [
      "PLAYFORGE_189_KOTLIN_DECODER_OK frames=5 negative_cases=8"
    ]
  },
  "48050588914": {
    "job": 147422981687,
    "commit": "3c393f488f5dfefc005df3a714028e42cfeec63c",
    "workflow": ".github/workflows/review-190-game-frame-stream.yml",
    "artifact": "game-frame-190-stream-review",
    "directory": "game190-stream-review",
    "steps": [
      {
        "number": 2,
        "name": "Retrieve exact staged decoder"
      },
      {
        "number": 3,
        "name": "Retrieve successful 190 host evidence"
      },
      {
        "number": 4,
        "name": "Verify pinned bootstrap and independent disk evidence"
      },
      {
        "number": 5,
        "name": "Compile and test actual streaming transcript and invalid cases"
      },
      {
        "number": 6,
        "name": "Retain review evidence only"
      }
    ],
    "markers": [
      "PLAYFORGE_190_KOTLIN_STREAM_OK frames=5 negative_cases=12"
    ]
  },
  "48074523629": {
    "job": 147505846435,
    "commit": "485f352b817e2d737ef0a911f46bcadfab54e595",
    "workflow": ".github/workflows/review-191-game-control.yml",
    "artifact": "game-control-191-kotlin-review",
    "directory": "game191-control-review",
    "steps": [
      {
        "number": 2,
        "name": "Checkout exact staged Kotlin source"
      },
      {
        "number": 3,
        "name": "Retrieve successful 191 evidence"
      },
      {
        "number": 4,
        "name": "Verify exact bootstrap and independent evidence digests"
      },
      {
        "number": 5,
        "name": "Compile Kotlin and verify transcript, corruption rejection and forward gate"
      },
      {
        "number": 6,
        "name": "Retain review proof only"
      }
    ],
    "markers": [
      "PLAYFORGE_191_KOTLIN_CONTROL_REVIEW_OK evidence_negatives=16 gate=one_shot"
    ]
  },
  "48113260502": {
    "job": 147643725339,
    "commit": "7dc3fc875c18f2c28c36c0ab7c8a64f43a49f041",
    "workflow": ".github/workflows/review-194-game-control.yml",
    "artifact": "game-control-194-kotlin-review",
    "directory": "game194-control-review",
    "steps": [
      {
        "number": 2,
        "name": "Checkout exact staged Kotlin source"
      },
      {
        "number": 3,
        "name": "Retrieve successful 194 evidence"
      },
      {
        "number": 4,
        "name": "Verify exact bootstrap and independent evidence digests"
      },
      {
        "number": 5,
        "name": "Compile Kotlin and verify three images, two recorded movements and separate command gates"
      },
      {
        "number": 6,
        "name": "Retain review proof only"
      }
    ],
    "markers": [
      "PLAYFORGE_194_KOTLIN_CONTROL_REVIEW_OK evidence_negatives=22 gate=two_separate_steps"
    ]
  },
  "48122765542": {
    "job": 147677542964,
    "commit": "603294b2cee9314925bfcdfeda4ea656f7f86406",
    "workflow": ".github/workflows/review-195-game-control.yml",
    "artifact": "game-control-195-kotlin-review",
    "directory": "game195-control-review",
    "steps": [
      {
        "number": 2,
        "name": "Checkout exact staged Kotlin source"
      },
      {
        "number": 3,
        "name": "Retrieve successful 195 evidence"
      },
      {
        "number": 4,
        "name": "Verify exact bootstrap and independent evidence digests"
      },
      {
        "number": 5,
        "name": "Compile Kotlin and verify five images, four recorded movements and separate command gates"
      },
      {
        "number": 6,
        "name": "Retain review proof only"
      }
    ],
    "markers": [
      "PLAYFORGE_195_KOTLIN_CONTROL_REVIEW_OK evidence_negatives=32 gate=four_separate_steps"
    ]
  },
  "48147962855": {
    "job": 147766994082,
    "commit": "f766681813b8c4021528153c37f284dc8e518239",
    "workflow": ".github/workflows/review-197-game-control.yml",
    "artifact": "game-control-197-kotlin-review",
    "directory": "game197-control-review",
    "steps": [
      {
        "number": 2,
        "name": "Checkout exact staged Kotlin source"
      },
      {
        "number": 3,
        "name": "Retrieve successful pinned 197 evidence"
      },
      {
        "number": 4,
        "name": "Verify exact bootstrap and independent recording and RGB digests"
      },
      {
        "number": 5,
        "name": "Compile and test Kotlin choice parser and independent explicit command gates"
      },
      {
        "number": 6,
        "name": "Retain review proof only"
      }
    ],
    "markers": [
      "PLAYFORGE_197_KOTLIN_CONTROL_REVIEW_OK evidence_negatives=41 gate=five_choice_steps"
    ]
  },
  "48158109330": {
    "job": 147802929930,
    "commit": "c3159de8b3fdc7e15d1a1c5ed5e87508d5ea8c70",
    "workflow": ".github/workflows/review-198-game-control.yml",
    "artifact": "game-control-198-kotlin-review",
    "directory": "game198-control-review",
    "steps": [
      {
        "number": 2,
        "name": "Checkout exact staged Kotlin source"
      },
      {
        "number": 3,
        "name": "Retrieve successful pinned 198 evidence"
      },
      {
        "number": 4,
        "name": "Verify exact bootstrap and independent recording and RGB digests"
      },
      {
        "number": 5,
        "name": "Compile and test Kotlin press-release parser and edge gates"
      },
      {
        "number": 6,
        "name": "Retain review proof only"
      }
    ],
    "markers": [
      "PLAYFORGE_198_KOTLIN_CONTROL_REVIEW_OK evidence_negatives=52 gate=five_press_release_steps"
    ]
  },
  "48202778246": {
    "job": 147959055583,
    "commit": "b632fb53caed46ea53cce659a74b62df358cd818",
    "workflow": ".github/workflows/review-199-kotlin-stream.yml",
    "artifact": "game-frame-199-stream-review",
    "directory": "game199-stream-review",
    "steps": [
      {
        "number": 2,
        "name": "Retrieve exact staged decoder"
      },
      {
        "number": 3,
        "name": "Retrieve successful 199 Fix 1 host evidence"
      },
      {
        "number": 4,
        "name": "Verify pinned bootstrap and independent disk evidence"
      },
      {
        "number": 5,
        "name": "Compile and test actual streaming transcript and invalid cases"
      },
      {
        "number": 6,
        "name": "Retain review evidence only"
      }
    ],
    "markers": [
      "PLAYFORGE_199_KOTLIN_STREAM_OK frames=20 negative_cases=13"
    ]
  },
  "48204201683": {
    "job": 147963839554,
    "commit": "de109891915ed40a0c0498db6fd89d92bab21417",
    "workflow": ".github/workflows/review-199-frame-session.yml",
    "artifact": "game-frame-199-session-review",
    "directory": "game199-session-review",
    "steps": [
      {
        "number": 2,
        "name": "Checkout pinned decoder and session adapter"
      },
      {
        "number": 3,
        "name": "Retrieve verified real game transcript"
      },
      {
        "number": 4,
        "name": "Compile and test ordered handoff, replay and cancellation"
      },
      {
        "number": 5,
        "name": "Retain review proof"
      }
    ],
    "markers": [
      "PLAYFORGE_199_SESSION_REVIEW_OK frames=20 ordered_ack=true replay=true"
    ]
  },
  "48276522542": {
    "job": 148207652574,
    "commit": "33d88f9e22170d4530e5c55bf4e934feafd3348e",
    "workflow": ".github/workflows/review-202-hd720-kotlin-stream.yml",
    "artifact": "game-frame-202-hd720-stream-review",
    "directory": "game202-stream-review",
    "steps": [
      {
        "number": 2,
        "name": "Retrieve exact staged decoder"
      },
      {
        "number": 3,
        "name": "Retrieve successful 202 Fix 3 host evidence"
      },
      {
        "number": 4,
        "name": "Verify pinned bootstrap and independent disk evidence"
      },
      {
        "number": 5,
        "name": "Compile and test actual streaming transcript and invalid cases"
      },
      {
        "number": 6,
        "name": "Retain review evidence only"
      }
    ],
    "markers": [
      "PLAYFORGE_202_KOTLIN_STREAM_OK frames=20 negative_cases=13",
      "PLAYFORGE_202_HANDOFF_REVIEW_OK frames=20"
    ]
  },
  "48276959468": {
    "job": 148209132957,
    "commit": "8dae0895bf39af2dcc3914408051b4344ac833db",
    "workflow": ".github/workflows/review-202-hd720-control.yml",
    "artifact": "game-frame-202-hd720-control-review",
    "directory": "game202-control-review",
    "steps": [
      {
        "number": 2,
        "name": "Run actions/checkout@v4"
      },
      {
        "number": 3,
        "name": "Retrieve exact successful HD guest evidence"
      },
      {
        "number": 4,
        "name": "Independently validate six HD captures and recorded commands"
      },
      {
        "number": 5,
        "name": "Test Kotlin control evidence against real transcript and negative cases"
      },
      {
        "number": 6,
        "name": "Run actions/upload-artifact@v4"
      }
    ],
    "markers": [
      "PLAYFORGE_202_KOTLIN_CONTROL_OK frames=6 holds=5 negative_cases=8"
    ]
  },
  "48314457011": {
    "job": 148340015613,
    "commit": "3093bb8582ab3322d6f3ef82ace47b8a0592cb2f",
    "workflow": ".github/workflows/review-209-binary-hd-kotlin.yml",
    "artifact": "review-209-kotlin-binary-hd",
    "directory": "binary209-review",
    "steps": [
      {
        "number": 2,
        "name": "Run actions/checkout@v4"
      },
      {
        "number": 3,
        "name": "Retrieve exact successful binary-only QEMU evidence"
      },
      {
        "number": 4,
        "name": "Independently verify source and reconstruct exact protocol packets"
      },
      {
        "number": 5,
        "name": "Compile and test fragmented input, pixel output and consumer ACK"
      },
      {
        "number": 6,
        "name": "Run actions/upload-artifact@v4"
      }
    ],
    "markers": [
      "PLAYFORGE_209_KOTLIN_BINARY_OK frames=20 malformed=14 lifecycle_cases=3"
    ]
  }
}''')
STAMP = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z ")

def api(path):
    # Job logs contain terminal control sequences. Capture bytes in a pipe only;
    # never render raw logs. The exact timestamped marker check remains mandatory.
    cmd = ["gh", "api"]
    if path.endswith("/logs"):
        cmd.append("--allow-escape-sequences")
    return subprocess.run([*cmd, path], check=True, stdout=subprocess.PIPE, timeout=120).stdout

def require(ok, detail):
    if not ok:
        raise RuntimeError(detail)

def main(run_id):
    repo = os.environ["GITHUB_REPOSITORY"]
    require(repo == "sameerwade99-beep/PlayForge", "unexpected repository")
    spec = REVIEWS[run_id]
    base = f"repos/{repo}/actions"
    run = json.loads(api(f"{base}/runs/{run_id}"))
    require(str(run["id"]) == run_id and run["conclusion"] == "success" and
            run["head_sha"] == spec["commit"] and run["path"] == spec["workflow"],
            f"original run identity or conclusion mismatch: {run_id}")
    job = json.loads(api(f"{base}/jobs/{spec['job']}"))
    require(job["id"] == spec["job"] and str(job["run_id"]) == run_id and
            job["name"] == "review" and job["conclusion"] == "success",
            f"review job identity or conclusion mismatch: {run_id}")
    for expected in spec["steps"]:
        matches = [s for s in job["steps"] if s["number"] == expected["number"]]
        require(len(matches) == 1 and matches[0]["name"] == expected["name"] and
                matches[0]["status"] == "completed" and matches[0]["conclusion"] == "success",
                f"original step did not succeed: {run_id}/{expected}")
    log = api(f"{base}/jobs/{spec['job']}/logs")
    text = log.decode("utf-8")
    output = {STAMP.sub("", line, count=1) for line in text.splitlines() if STAMP.match(line)}
    for marker in spec["markers"]:
        require(marker in output, f"missing original timestamped test output: {marker}")
    directory = pathlib.Path(os.environ["RUNNER_TEMP"]) / spec["directory"]
    directory.mkdir(exist_ok=False)
    (directory / "original-job.log").write_bytes(log)
    (directory / "historical-provenance.json").write_text(json.dumps({
        "scope": "Historical original test output; no fresh guest execution or new test claim.",
        "run_id": run_id, **spec,
    }, indent=2) + "\n")
    print(f"PF339_ORIGINAL_REVIEW_VERIFIED run={run_id} job={spec['job']} sha={spec['commit']}")
    with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as summary:
        summary.write(f"- Historical review [{run_id}](https://github.com/{repo}/actions/runs/{run_id}): pinned original successful job and exact test output verified; no new guest execution.\n")

if __name__ == "__main__":
    require(len(sys.argv) == 2 and sys.argv[1] in REVIEWS, "invalid pinned review run")
    main(sys.argv[1])
