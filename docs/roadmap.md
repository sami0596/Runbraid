# Roadmap

## Done In v0.1

- YAML loop definitions
- manual provider
- local check commands
- retry on failed checks
- max-iteration safety stop
- markdown reports
- pytest coverage for core behavior

## Done In v0.2

- stronger loop validation
- optional JSON reports
- dry-run mode
- check confirmation with `safety.confirm_checks`
- reusable example loops for features, bugfixes, tests, and refactors
- template documentation
- readable CLI status and report output

## Done In v0.2.1

- documentation drift cleanup
- clearer README status and audience sections
- clearer loop schema reference
- `runbraid schema` machine-readable schema description
- packaging metadata review

## Done In v0.3

- generic `command` provider for local agent CLIs and scripts
- provider command timeout handling
- provider command stdout, stderr, exit code, timing, and duration reporting
- `safety.confirm_provider` separate from check confirmation
- command-provider example using a safe local fake agent
- README visual polish and clearer provider status

## Done In v0.3.1

- provider command allow/deny policies
- check command allow/deny policies
- executable path normalization for policy matching
- dry-run command safety preview
- policy results in markdown and JSON reports
- safety-hardened command provider example

## Done In v0.4

- checkpoint writing during normal runs
- resume from checkpoint with loop/provider validation
- checkpoint CLI flags: `--resume`, `--checkpoint-path`, and `--no-checkpoint`
- checkpoint metadata in markdown and JSON reports
- checkpoint and resume documentation

## Done In v0.4.1

- release-readiness documentation polish
- version drift cleanup across docs, package metadata, and schema output
- repository basics: `.gitignore`, changelog, contributing guide, security policy, and code of conduct
- docs overview page for public GitHub readers
- README safe-first-run and project maturity sections

## Next

- structured step outputs
- richer failure summaries
- first-class adapters if the generic command provider is not enough
- JSON schema file generation if external tooling needs it
- more examples for common project types
