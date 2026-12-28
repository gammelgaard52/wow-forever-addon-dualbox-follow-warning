---
name: wow-forever-release
description: Prepare and review Dualbox Follow Warning releases, assess external package and CurseForge changes, and diagnose partial publication or Forever monitoring failures.
---

# WoW Forever release

1. Read the repo's [agent instructions](../../../AGENTS.md) and [release setup](../../../docs/CURSEFORGE.md).
2. Compare the complete public distribution change against the latest release tag. Review actual ZIP bytes for packaging changes and owner-supplied changes to the CurseForge project page when applicable. Classify compatible fixes as patch, compatible features as minor, and breaking changes as major, including before 1.0.
3. Use the committed TOC version for the first release. For subsequent releases, keep an already prepared version if its increment still covers the change. Use `scripts/prepare_release.py` to record the selected version, its reason, the user-facing notes, and the reviewed inputs. Run the release policy, package validation, and offline automation tests against the resulting commit.
4. Report the prepared version, package and validation results. The owner chooses Alpha, Beta or Release and dispatches publication on `main`.
5. After a partial publication failure, inspect the existing GitHub tag, release and asset and the CurseForge file state. Compare the asset bytes against the approved commit and get owner approval for the specific recovery. A timeout may already have created a CurseForge upload.
