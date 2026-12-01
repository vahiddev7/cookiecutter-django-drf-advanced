# Releases and versioning

This page describes how versions of the Cookiecutter template are published and how generated projects should pin and upgrade the template.

## Versioning

Published versions use Semantic Versioning and tags in the form `vMAJOR.MINOR.PATCH`.

- **MAJOR**: incompatible changes to prompts, generated project structure, configuration contracts, or documented behavior.
- **MINOR**: backward-compatible features, integrations, and optional capabilities.
- **PATCH**: backward-compatible fixes, dependency corrections, documentation improvements, and CI maintenance.

For a project generator, compatibility includes both the prompt interface and the files emitted for supported option combinations.

## Publishing a release

1. Merge reviewed changes into `master` after required CI checks pass.
2. Update `CHANGELOG.md` with user-visible changes.
3. Create and push an annotated semantic-version tag.
4. The release workflow generates minimal and full-featured projects, validates key generated files and Docker Compose configuration, and checks documentation.
5. If validation succeeds, GitHub creates a Release from the tag with generated release notes.

Example:

```bash
git checkout master
git pull --ff-only
git tag -a v0.1.0 -m "Release v0.1.0"
git push origin v0.1.0
```

Do not create a tag for an unreviewed or failing commit. A failed validation blocks publication; existing releases are not overwritten.

## Using a pinned template version

For reproducible project generation, use a published release tag rather than the moving default branch:

```bash
cookiecutter https://github.com/vahiddev7/cookiecutter-django-drf-advanced --checkout v0.1.0
```

Replace the example tag with a published version and review the release notes before adopting it.

## Updating an existing generated project

Cookiecutter does not automatically synchronize a generated project with later template releases. Do not regenerate over an existing application as an upgrade strategy. Compare the release notes and template diff, then apply relevant changes deliberately while preserving application code, deployment configuration, and secrets.

## Support and release artifacts

GitHub Releases provide the source archive and generated release notes for each tag. Report reproducible defects with the affected release tag, Python version, operating system, and sanitized Cookiecutter answers.
