# Research roadmap (proposed)

**Publication scope:** This is a documentation-only academic portfolio update to the public stable v1.0 baseline. The v1.1 and v1.2e features, candidate weights, audio assets, field datasets and associated development code described here are local research work, not included in this update. Installation instructions apply to v1.0 only.

## Release gate for v1.2.0-alpha

Preserve stable v1.0 default and existing source-code rights. Review third-party
asset licenses and dataset/weight provenance; audit all unpublished commit
history and tracked/untracked files before any public push. The four Somali WAVs
are already in local commit history, so excluding them from the next commit alone
does not prevent disclosure. Review a clean branch strategy if rights remain unclear.

Review the merged model card, preserving the original stable run record. Validate README
links, screenshots, installation instructions and the Mermaid diagram. Stage
only explicit reviewed paths, exclude unrelated local documents, datasets and
video output, and inspect the staged diff. Obtain owner approval before commit,
push, merge or creating a pre-release. Do not rewrite or delete existing history.

## Next research gates

1. Recover and independently reproduce the reported grouped internal evaluation.
2. Freeze a separate, representative, rights-cleared external challenge set.
3. Investigate crop gating and unsupported inputs, uncertainty and calibration
   with independent validation. Compare uncertainty methods at equal coverage.
4. Assess capture shift across devices, lighting, sources and disease classes.
5. Measure latency/memory on target devices; distinguish local execution from
   remote-host connectivity requirements.
6. Review Somali text and speech with intended users and native speakers.
7. Consider additional crops only after the maize evaluation gates are met.

No release milestone is a claim of field deployment, farmer impact or diagnostic certainty.
