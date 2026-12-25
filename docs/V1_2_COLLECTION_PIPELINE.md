# Phase 2B assisted collection

No model or TTS dependencies are loaded. No live downloads are performed during
implementation/testing. Scripts use existing Pillow, standard-library networking
and optional imagehash if already installed; nothing installs itself.

## Web manifest

Copy `docs/templates/v1_2_collection_manifest.csv` to a private local manifest and
fill only genuine, reviewed sources. No example image rows are supplied. Use exact
Phase 2A internal classes (Blight means Northern Leaf Blight). Missing class/source,
source reference or group/source ID is refused, never fabricated. Blank disease
severity becomes unknown except Healthy, which explicitly requires none. Blank
expert review is unknown. Explicit expert declarations are retained as supplied,
not independently verified. Original declared confidence is preserved in notes.

Download requires ALL of: explicit command flag, permission_status=approved,
terms_reviewed=yes, a supplied public HTTPS source URL and direct image URL,
and a robots policy permitting access. Permission approval means the operator has
actually reviewed retrieval/reuse rights and source/CDN terms; the software cannot
establish a legal permission from a URL or license name. Missing/pending permission
or terms creates an audit/review entry WITHOUT downloading or adding a nonexistent
image to pilot_metadata. Denied permissions are rejected. Missing license becomes
unknown; even with approved download permission it stays REVIEW_NEEDED.

The collector is not a crawler: no search, HTML image extraction, social-media
harvesting, authentication, cookies, proxies or redirect following. Redirects require
an explicitly approved final URL. Private/local network destinations and known
search/social-media hosts are refused. Robots denial or non-404 failure stops that
row; 404 means no robots file, not automatic permission. Respect crawl-delay/request
rate; overly long intervals require manual export rather than bypass. Only use
trusted source manifests, not adversarial URLs; this CLI is not an internet-facing
URL proxy or a security boundary against hostile DNS changes.

```
python scripts/v1_2_collect_from_manifest.py data_v1_2/pilot/metadata/approved_sources.csv --download-approved
```

The approved_sources.csv file must be created and reviewed by the operator first.
HTTP 200, image Content-Type, <=20 MiB, <=40 megapixels and successful full image
decode are required. Width/height are stored in metadata notes and audit columns,
preserving the approved 55-column pilot schema. Original bytes are preserved.
IDs are `sha256-<full original-byte SHA256>`; filenames use that hash plus the
validated format extension. Exclusive writes never overwrite an existing image.
Downloads go only to pilot/review_needed. No training directory is populated.

## Local batches

```
python scripts/v1_2_batch_local_intake.py "C:\approved-photo-folder" --source-name "ACTUAL SOURCE" --source-url "ACTUAL CONSENT OR COLLECTION REFERENCE" --source-id "SOURCE-ID" --group-id "SESSION-ID" --permission-status approved --license "ACTUAL LICENSE OR WRITTEN PERMISSION" --task disease --class Blight --field-or-controlled field --severity unknown
```

Replace all placeholders with real facts. Explicit folder selection authorizes
local inspection, not training permission. Only immediate regular files are
considered; no recursive directory or symbolic-link traversal. Non-image/corrupt
files are reported. Images remain in place without renaming, moving or modifying.
Every image retains the shared session/group ID: repeated views cannot become new
independent subjects. Do not batch unrelated sessions under invented plant IDs.
Use separate batches for different candidate classes or source groups. Unknown
rights remain in review; denied rights remain rejected. For missing source/class,
obtain the facts before running the tool rather than inventing labels.

## Review and QC

All automated registrations remain REVIEW_NEEDED (or REJECTED). Even supplied
CONFIRMED labels are not auto-promoted; experts must review provenance, disease,
severity, image quality and licensing. `split=unassigned` and `quality_status=review`
persist. No exporter or training-readiness promotion is provided in this phase.
Local review separation is by metadata status/queue rather than moving originals.
Legacy Phase 2A records are not relabeled automatically.

Each run creates unique, immutable audit and `.review.csv` files inside the ignored
metadata/collection_runs folder. Review reports contain image ID, filename, proposed
class, source, confidence and reason. Blocked web candidates have a URL-derived
`candidate-...` ID and no filename; they are references, not downloaded images.
The queue includes current pending metadata plus this run's blocked candidates;
retain prior run queues for prior blocked candidates. Never promote rows automatically.

```
python scripts/v1_2_pilot_qc.py
```

QC separates current metadata counts from cumulative collection ATTEMPTS. Repeated
attempts/duplicate downloads may increase attempt totals without adding unique
images. Accepted-after-human-review requires declared rights, valid metadata,
acceptable quality and CONFIRMED/HIGH_CONFIDENCE status; it is not independent
verification of those declarations. Cross-class groups need review, not relabeling.

Exact hashes are checked before writing and again under the Phase 2A metadata lock.
Cross-task duplicate originals are refused as in Phase 2A; a reviewer must design
any later multi-task membership extension. Optional perceptual hashes are flags
for future review, not automatic near-duplicate deletion. imagehash is not currently
installed, so hashes remain blank and SHA256 still works. No large dependencies added.

Metadata writes are atomic and locked. Run one collection job at a time. Interrupted
downloads or failed registrations may leave an unregistered review file; exclusive
creation refuses to overwrite it. Inspect the audit and reconcile manually. A stale
intake lock requires operator inspection, not automatic removal. Near-duplicate,
license, agronomic and independent-group verification remain human responsibilities.
