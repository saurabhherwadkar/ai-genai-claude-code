# CI/CD Integration Guide

Claude-powered automation pipelines for code review, security scanning, test generation, documentation generation, and PR validation.

---

## End-to-End Flow

```mermaid
graph TD
    A[Developer pushes code / opens PR] --> B{CI/CD Platform Trigger}
    B --> C[Generate Git Diff]
    C --> D[Code Review Script]
    C --> E[Security Scan Script]
    C --> F[Test Generation Script]
    C --> G[PR Validation Script]
    D --> H[Post PR Comment / Artifact]
    E --> I{Critical Findings?}
    I -->|Yes| J[Fail Pipeline]
    I -->|No| K[Pass]
    F --> L[Generated Test Files]
    G --> M{Score >= Threshold?}
    M -->|Yes| K
    M -->|No| J
    N[Merge to main] --> O[Generate Documentation]
```

---

## Table of Contents

1. [Supported CI/CD Platforms](#supported-cicd-platforms)
2. [Shared Scripts](#shared-scripts)
3. [Setup Instructions](#setup-instructions)
4. [Platform-Specific Configuration](#platform-specific-configuration)
5. [Security Considerations](#security-considerations)

---

## Supported CI/CD Platforms

| Platform | Config File | Directory |
|----------|-------------|-----------|
| **GitHub Actions** | `claude-code-review.yml` | `cicd/github/` |
| **GitLab CI/CD** | `.gitlab-ci.yml` | `cicd/gitlab/` |
| **Azure DevOps** | `azure-pipelines.yml` | `cicd/azure-devops/` |
| **Jenkins** | `Jenkinsfile` | `cicd/jenkins/` |
| **Bitbucket Pipelines** | `bitbucket-pipelines.yml` | `cicd/bitbucket/` |
| **CircleCI** | `config.yml` | `cicd/circleci/` |
| **AWS CodeBuild** | `buildspec.yml` | `cicd/aws-codebuild/` |
| **Google Cloud Build** | `cloudbuild.yaml` | `cicd/google-cloud-build/` |
| **Travis CI** | `.travis.yml` | `cicd/travis/` |
| **Drone CI** | `.drone.yml` | `cicd/drone/` |
| **Tekton (Kubernetes)** | `pipeline.yaml` | `cicd/tekton/` |

---

## Shared Scripts

All platforms invoke the same Python scripts located in `cicd/scripts/`:

| Script | Purpose | Trigger |
|--------|---------|---------|
| `code_review.py` | Sends git diff to Claude for code review feedback | Pull request |
| `security_scan.py` | Analyzes code changes for security vulnerabilities | Pull request |
| `generate_tests.py` | Generates unit tests for changed source files | Pull request (src changes) |
| `generate_docs.py` | Generates documentation for changed modules | Merge to main |
| `validate_pr.py` | Validates PR title, description, and commit quality | Pull request |

### Script Arguments

```bash
# Code Review
python cicd/scripts/code_review.py \
  --diff-file pr_diff.txt \
  --output-format markdown \
  --max-diff-lines 5000

# Security Scan
python cicd/scripts/security_scan.py \
  --diff-file pr_diff.txt \
  --fail-on-high \
  --output-file results.json

# Test Generation
python cicd/scripts/generate_tests.py \
  --changed-files src/module_a.py src/module_b.py \
  --output-dir tests/generated

# Documentation Generation
python cicd/scripts/generate_docs.py \
  --changed-files src/module_a.py \
  --output-dir docs/generated

# PR Validation
python cicd/scripts/validate_pr.py \
  --title "feat: add user authentication" \
  --description "Implements OAuth2 login flow..." \
  --commits-file commits.txt \
  --min-score 60
```

---

## Setup Instructions

### 1. Store the API Key as a Secret

Every platform requires `ANTHROPIC_API_KEY` to be stored as a secret/encrypted variable:

| Platform | Where to Configure |
|----------|-------------------|
| GitHub Actions | Repository > Settings > Secrets > Actions |
| GitLab CI | Settings > CI/CD > Variables (masked + protected) |
| Azure DevOps | Pipelines > Library > Variable Groups |
| Jenkins | Manage Jenkins > Credentials > Secret text |
| Bitbucket | Repository Settings > Pipelines > Variables (secured) |
| CircleCI | Project Settings > Environment Variables |
| AWS CodeBuild | Secrets Manager or SSM Parameter Store |
| Google Cloud Build | Secret Manager |
| Travis CI | Repository Settings > Environment Variables (hidden) |
| Drone CI | Repository > Secrets |
| Tekton | Kubernetes Secret (`kubectl create secret generic`) |

### 2. Copy the Pipeline Configuration

Copy the relevant config file to the expected location for your platform:

```bash
# GitHub Actions
cp cicd/github/claude-code-review.yml .github/workflows/claude-code-review.yml

# GitLab CI (append or replace)
cp cicd/gitlab/.gitlab-ci.yml .gitlab-ci.yml

# Azure DevOps
cp cicd/azure-devops/azure-pipelines.yml azure-pipelines.yml

# Jenkins
cp cicd/jenkins/Jenkinsfile Jenkinsfile

# Bitbucket Pipelines
cp cicd/bitbucket/bitbucket-pipelines.yml bitbucket-pipelines.yml

# CircleCI
mkdir -p .circleci && cp cicd/circleci/config.yml .circleci/config.yml

# Travis CI
cp cicd/travis/.travis.yml .travis.yml

# Drone CI
cp cicd/drone/.drone.yml .drone.yml

# Tekton
kubectl apply -f cicd/tekton/pipeline.yaml
```

### 3. Verify Locally

Test the scripts locally before pushing to CI:

```bash
# Generate a test diff
git diff HEAD~1 > test_diff.txt

# Run code review locally
poetry run python cicd/scripts/code_review.py --diff-file test_diff.txt --output-format text

# Run security scan locally
poetry run python cicd/scripts/security_scan.py --diff-file test_diff.txt
```

---

## Platform-Specific Configuration

### GitHub Actions
- Place the workflow file at `.github/workflows/claude-code-review.yml`
- Uses `actions/github-script` to post review comments directly on the PR
- Runs code review, security scan, and PR validation as parallel jobs

### GitLab CI
- Uses `extends: .python-setup` for DRY job configuration
- Merge request rules control when jobs trigger
- Artifacts expire after 7-30 days depending on the job

### Azure DevOps
- Uses stages for logical grouping (CodeReview, SecurityScan, PRValidation)
- Stages run in parallel by default (`dependsOn: []`)
- Artifacts published via `PublishBuildArtifacts` task

### Jenkins
- Uses declarative pipeline syntax with a Docker agent
- Credentials bound via the `credentials()` helper
- `archiveArtifacts` stores results for review

### AWS CodeBuild
- Integrate with CodePipeline for PR-triggered builds
- API key stored in Secrets Manager (recommended) or SSM Parameter Store
- Results stored as S3 artifacts

### Google Cloud Build
- Uses Secret Manager for the API key
- Grant `secretmanager.secretAccessor` role to the Cloud Build service account
- Artifacts stored in Cloud Storage

### Tekton
- Native Kubernetes approach using Tasks and Pipelines
- API key stored as a Kubernetes Secret
- Tasks run in parallel within the Pipeline

---

## Security Considerations

1. **Never hardcode API keys** - Always use the platform's secrets management.
2. **Limit diff size** - The `--max-diff-lines` flag prevents sending enormous diffs to the API.
3. **Review before merge** - Claude's findings are advisory; a human should verify critical findings.
4. **Cost control** - Each pipeline run consumes API tokens. Monitor usage via the Anthropic Console.
5. **Rate limiting** - Add retry logic or concurrency limits if running many pipelines simultaneously.
6. **Sensitive code** - Be aware that code diffs are sent to the Anthropic API. Review Anthropic's data retention policies for your compliance requirements.
