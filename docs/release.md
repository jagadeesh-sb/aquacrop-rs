# Releasing aquacrop-rs

Nothing has been released yet. When it is, aquacrop-rs goes out under one
package name on two registries:

| Where | Package name | What users will write |
|---|---|---|
| crates.io | `aquacrop-rs` | `cargo add aquacrop-rs`, then `use aquacrop::...` |
| PyPI | `aquacrop-rs` | `pip install aquacrop-rs`, then `import aquacrop_rs` |

The Rust library keeps the name `aquacrop` (`[lib] name` in `Cargo.toml`).
The name `aquacrop` on PyPI is AquaCrop-OSPy itself.

Status on 24 December 2026: nothing has been published. The crates.io API
and the PyPI API both answered 404 for `aquacrop-rs`. The release workflow
(`.github/workflows/release.yml`) has not run yet, and the Python package in
`python/` is not built yet on `main`.

## What the release workflow does

Pushing a tag `vX.Y.Z` starts `release.yml`. Its jobs:

1. **version**: stops the release unless the tag, without its `v`, equals
   the `version` of `aquacrop-rs` in `Cargo.toml`.
2. **wheels**: builds wheels from `python/` with maturin for Linux x86_64
   (manylinux), macOS arm64, macOS x86_64 and Windows x86_64, installs each
   one and runs `import aquacrop_rs`.
3. **sdist**: builds the source distribution from `python/`.
4. **dist**: checks that there is at least one wheel and the sdist, and
   that every file is named `aquacrop_rs-X.Y.Z...`.
5. **crates-io**: after dist has passed, `cargo publish --locked`, with the
   `CARGO_REGISTRY_TOKEN` secret.
6. **pypi**: after crates-io has passed, uploads to PyPI by trusted
   publishing from the GitHub environment `pypi`. No PyPI token is stored.

Nothing is published until every wheel and the sdist are built and named
right, so a Python failure cannot leave a crates.io version without its
PyPI twin. If crates-io fails, PyPI is not touched. Fix the cause and use
"Re-run failed jobs" on the same run. The two comparisons and this job
order are tested by `scripts/test_release_check.py`, which CI runs.

## One-time setup

The owner does these steps; they need the owner's own sign-ins. On
24 December 2026 the repository had no Actions secrets and no environments.

### crates.io token

1. Sign in at <https://crates.io> with the GitHub account `jagadeesh-sb`.
   Under Account Settings, add and verify an email address; crates.io does
   not accept a publish without one.
2. Account Settings, API Tokens, New Token:
   - name: `github-release-aquacrop-rs`;
   - scopes: `publish-new` and `publish-update`;
   - crates: `aquacrop-rs`;
   - an expiry date you will remember to renew.
3. On GitHub: repository Settings, Secrets and variables, Actions, New
   repository secret. Name `CARGO_REGISTRY_TOKEN`, value the token.

After the first release the crate exists, so the token can be replaced by
one with only `publish-update`.

### PyPI trusted publisher

The PyPI project does not exist yet, so it is added as a pending publisher.

1. Sign in at <https://pypi.org> (two-factor sign-in must be on).
2. Your account, Publishing, "Add a new pending publisher", GitHub:
   - PyPI Project Name: `aquacrop-rs`
   - Owner: `jagadeesh-sb`
   - Repository name: `aquacrop-rs`
   - Workflow name: `release.yml`
   - Environment name: `pypi`
3. A pending publisher does not reserve the name; the first upload does.

### GitHub environment

Repository Settings, Environments, New environment, name `pypi`. Two
optional settings are worth having:

- Required reviewers: yourself. Every PyPI upload then waits for your
  approval in the Actions run.
- Deployment branches and tags: "Selected branches and tags", add the tag
  pattern `v*`.

## Each release

1. On a branch, set the new version in:
   - `Cargo.toml` (`version = "X.Y.Z"`), then run `cargo build` so
     `Cargo.lock` follows; `cargo publish --locked` fails on a stale lock;
   - the Python package in `python/` (where it sets its version);
   - `CITATION.cff` (`version:`, and `date-released:` if present);
   - `CHANGELOG.md`: rename the "unreleased" heading to
     `## X.Y.Z (DD Month YYYY)`.
2. Run the checks:

   ```sh
   cargo test --release
   cargo clippy --all-targets -- -D warnings
   cargo package --list
   cargo publish --dry-run
   ```

3. Open a pull request, wait for CI, merge to `main`.
4. Tag the merge commit on `main` and push the tag:

   ```sh
   git checkout main
   git pull
   git tag -a vX.Y.Z -m "aquacrop-rs X.Y.Z"
   git push origin vX.Y.Z
   ```

5. Watch Actions, Release. Approve the `pypi` job if you set a reviewer.
6. Afterwards:
   - <https://crates.io/crates/aquacrop-rs> shows the version;
   - the docs.rs build passed: <https://docs.rs/crate/aquacrop-rs/latest/builds>;
   - <https://pypi.org/project/aquacrop-rs/> lists the wheels and the sdist;
   - in an empty folder, `cargo new t`, then `cargo add aquacrop-rs` and
     `cargo build` inside `t` succeed, and in a fresh virtual environment
     `pip install aquacrop-rs` then `python -c "import aquacrop_rs"` works;
   - make a GitHub release from the tag. If the Zenodo GitHub integration
     is switched on for the repository beforehand, the release gets a DOI.

Use plain `X.Y.Z` versions. A pre-release such as `0.2.0-rc.1` is spelled
`0.2.0rc1` on PyPI, so the pypi job's file name check would stop it;
pre-releases are not handled yet.

Neither registry takes a version back. A crates.io version can be yanked,
which stops new projects from picking it, but it cannot be deleted or
uploaded again. A PyPI file name can never be reused, even after deletion.

## First-release checklist (0.1.0)

- [ ] The Python package is merged to `main`: `python/pyproject.toml` with
      project name `aquacrop-rs` and module `aquacrop_rs`.
- [ ] If the Python crate depends on the root crate by path, it names the
      package: `aquacrop-rs = { path = ".." }`, or
      `aquacrop = { path = "..", package = "aquacrop-rs" }`. The old name,
      `aquacrop = { path = ".." }` or `package = "aquacrop"`, fails with
      "no matching package named `aquacrop` found".
- [ ] The Python package's version is `0.1.0`.
- [ ] README "Use" section: replace the git dependency and the "not on
      crates.io yet" sentences with `cargo add aquacrop-rs` and the PyPI
      line. The README is the crates.io page and is fixed for each version.
- [ ] `CHANGELOG.md` heading dated; `CITATION.cff` version and date.
- [ ] `CARGO_REGISTRY_TOKEN` secret, PyPI pending publisher and the `pypi`
      environment, as above.
- [ ] `cargo publish --dry-run` passes on `main`. On 24 December 2026, on
      the branch that added this file, it packaged 71 files, under 140 KiB
      compressed; crates.io allows 10 MB.
- [ ] CI on `main` is green, including the reference runs on Linux.
- [ ] The S1 software paper names the crate; the authors decide whether its
      text follows the new package name before submission.
- [ ] Tag `v0.1.0` and follow "Each release" from step 4.
