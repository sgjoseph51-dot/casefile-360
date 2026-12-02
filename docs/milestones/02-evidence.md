# Milestone 2: evidence upload and hashing

Where CASEFILE stops being a case tracker and starts being a forensics tool. A file goes in, its SHA-256 fingerprint is recorded, and the platform can say later whether those bytes ever changed.

## What was built

| File | Job |
| --- | --- |
| `backend/models/evidence_model.py` | Rows in and out of the `evidence` table |
| `backend/services/evidence_service.py` | Identify, hash, store, verify |
| `backend/routes/evidence.py` | Upload, list, detail, verify, download |
| `backend/templates/evidence*.html` | The three screens |
| `tests/test_evidence_upload.py` | 30 tests |

Five screens are reachable: the evidence list for a case, an upload form, a detail page per file, a verification result, and a download.

## The evidence journey, steps 1 to 4

`docs/architecture/architecture.md` describes ten steps from upload to timeline. This milestone implements the first four, and the order they run in is deliberate.

1. **Upload** — the route receives the file and hands it to the service.
2. **Identify** — the type is worked out from the filename.
3. **Hash** — the file is written to disk, then hashed **from disk**.
4. **Record** — the row is written.

Step 3 is the one worth defending in an interview. The file is hashed after it is written, not as it arrives, so the recorded hash describes the stored bytes. Hash the incoming stream instead and a later verification compares the file against a hash of something else — which would pass when it should fail.

## Decisions and why

**SHA-256, not MD5 or SHA-1.** Both older algorithms have practical collision attacks: two different files can be constructed to share a hash. For evidence that defeats the purpose, because the hash exists to change when the bytes change.

**Hashed in 64 KB chunks.** A disk image would otherwise have to fit in memory before it could be hashed.

**The stored copy is named after its evidence ID.** `NC-001-E03.log`, not `authentication.log`. Two uploads with the same name therefore cannot overwrite each other, and a hostile filename cannot steer the write.

**Filenames are stripped before use.** An uploaded filename is attacker-controlled. `../../../etc/passwd` joined to an upload folder writes outside it. `safe_filename()` keeps only the last path segment and only characters that cannot change a path's meaning. Eight tests cover this.

**Duplicates are detected by hash, not by name.** The same bytes under a different name are the same evidence. A second copy would put the same events on the timeline twice.

**Downloads are forced to save.** `as_attachment=True` with `mimetype="application/octet-stream"`. This is a control, not a convenience: `invoice.html` in this very case redirects to a credential-harvesting page, and serving it inline would run the attacker's markup inside the investigation tool, in the analyst's session.

**Paths are stored relative to the repo.** The database still makes sense if the project folder moves.

**Writes go to a temporary name first.** A failure partway through cannot leave a half-written file sitting under a real evidence ID.

## Testing it

```
python -m pytest -q
python backend/app.py
```

Expect **69 passed**. Then, in the browser:

1. Open a case and follow **View evidence**.
2. Upload `evidence/authentication.log`.
3. Check the SHA-256 against `evidence/MANIFEST.csv` — they match.
4. Press **Re-verify hash**. It reports the file unchanged.
5. Edit the stored copy under `backend/uploads/`, then verify again. It now reports a mismatch and shows both hashes.

Step 5 is the demo. It is the question evidence hashing exists to answer, and it takes ten seconds to show.

## Questions to be ready for

- Why is the file hashed after being written rather than as it arrives?
- Why SHA-256 rather than MD5?
- What happens if someone uploads a file called `../../../etc/passwd`?
- Why does the download force a save instead of opening in the browser?
- How do you know two uploads are the same file?
- Does hashing prove the evidence is authentic? *(No. It proves the bytes have not changed since you received them. It says nothing about what happened before that, which is what chain of custody is for.)*

## What is not here

Parsing. Every row's `parse_status` is `pending`. Milestone 3 turns these nine files into normalized events, which is what the timeline needs.

---
All organizations, people, systems and data referenced here are fictional and exist only for the CASEFILE portfolio project.
