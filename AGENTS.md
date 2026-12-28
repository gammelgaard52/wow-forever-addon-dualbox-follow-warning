# Repository Agent Instructions

- Use Martins `$arbejd-autonomt` skill for development, diagnostics, builds, tests, and PR work. Run checks in separate background processes. Get Martin's explicit permission before controlling or reloading his active window.
- Use a dedicated branch and PR by default. Preserve unrelated work. Obtain explicit owner authorization before merging or deploying.
- Use `$followguard-release-prep` to prepare releases locally. For publication and recovery, see the [release guide](docs/CURSEFORGE.md#publish-and-recover).
- Keep the installable source in a single tracked addon directory named after its TOC. Every tracked file in that directory ships. Store repo documentation, test fixtures, and workflow files outside it. Use ignored `dist/` or system temporary storage for build output.
- Use Forever client evidence for compatibility and Interface claims when working on client behavior. Keep assumptions and live test results distinguishable. Infrastructure work can use synthetic inputs for validation.
- Keep FollowGuard passive and limited to the primary client. Read only supported party distance and identity APIs, discard restricted values, and keep the secondary client independent. Use addon-owned UI for the movable preview.
- Review addon, package, and public distribution changes together. Prepare the applicable SemVer increment and release notes for externally visible changes. Keep addon versions fixed for GitHub-only management changes. Compare actual ZIP files when reviewing packaging changes.
- Keep credentials in GitHub Actions secrets. Owner dispatch of the release workflow on `main` approves its selected distribution channel. Protect tagged packages from replacement and inspect GitHub and CurseForge state before requesting recovery approval.
- Report the checks that ran and any live-client or service validation still pending.
