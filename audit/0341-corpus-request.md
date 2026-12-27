# Corpus request #1529: text not recovered

## Request text

Not available. The stream of session #1528 was not staged, so `title`, `what`, `why` and `unblocks` cannot be quoted from the last version of `.session/requests.json`.

The title alone is recorded in `iterations/0330.json` (`owner_requests.open`, number 1529): "Approve the download of two more public LabVIEW projects as test data". This is not taken from the stream. `what`, `why` and `unblocks` were not found.

## Repositories

None can be listed: no address, licence or condition was found. Do not add any repository to `policy/prepare.sh` on the basis of this file.

## Evidence

- Stream file and tool call: none. `.session/exports/manifest.json` gives `status: unavailable` for the stream of #1528 ("no matching artifact in the current Actions catalogue: pruned by stream_retention_iterations, expired, or never uploaded"); `.session/streams/` does not exist.
- `.github/loop/request-state/1529.json`: `approved`, decided 2026-12-27T12:20:24Z, `proposal_sha` `80e8afcd57c55b7d12e8092825feb4ce05bf5a0b370dffdda3794f5ce5fd0bac`. It holds no request text.
- `.github/loop/data/session-reports/1528/`: both snapshots mention the question, without addresses or licences. They list four release artifacts (`apply.py`, `pair_probe.py`, `priority.md`, `zip_probe.py`), which were not staged here and were not read.
- The frozen text was published as issue #1529. This session cannot read it.
