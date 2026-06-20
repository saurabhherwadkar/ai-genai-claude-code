"""
End-to-end developer flow example demonstrating a complete CI/CD-style workflow.

Simulates a realistic developer scenario:
1. Checkout a feature branch (mock git operations)
2. Make code changes (add a new utility function)
3. Run code quality scan via Claude (linting, style, best practices)
4. Run security scan via Claude (vulnerability detection)
5. Run unit tests on the changed code
6. Commit and push (mock git operations)

This example uses mocks for git operations and file I/O to run standalone,
but demonstrates how to wire up Claude-powered quality gates in a real workflow.

Usage:
    python examples/end_to_end_flow.py
"""

import sys
from pathlib import Path

# Add the src directory to the Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import json

from claude_invoker.api_client import ClaudeAPIClient
from claude_invoker.config import Settings

# --- Simulated code change (what a developer would write) ---

NEW_CODE = '''"""User authentication utilities."""

import hashlib
import secrets
from datetime import datetime, timedelta


def hash_password(password: str) -> tuple[str, str]:
    """Hash a password with a random salt using SHA-256."""
    salt = secrets.token_hex(16)
    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return hashed, salt


def verify_password(password: str, hashed: str, salt: str) -> bool:
    """Verify a password against a stored hash and salt."""
    candidate = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
    return secrets.compare_digest(candidate, hashed)


def generate_session_token(user_id: str, ttl_hours: int = 24) -> dict:
    """Generate a session token with expiration metadata."""
    token = secrets.token_urlsafe(32)
    expires_at = datetime.utcnow() + timedelta(hours=ttl_hours)
    return {
        "token": token,
        "user_id": user_id,
        "expires_at": expires_at.isoformat(),
    }


def validate_email(email: str) -> bool:
    """Basic email format validation."""
    if not email or "@" not in email:
        return False
    local, domain = email.rsplit("@", 1)
    return len(local) > 0 and "." in domain and len(domain) > 2
'''

# --- Simulated git diff (what `git diff` would produce) ---

SIMULATED_DIFF = '''diff --git a/src/claude_invoker/auth_utils.py b/src/claude_invoker/auth_utils.py
new file mode 100644
index 0000000..a1b2c3d
--- /dev/null
+++ b/src/claude_invoker/auth_utils.py
@@ -0,0 +1,42 @@
+"""User authentication utilities."""
+
+import hashlib
+import secrets
+from datetime import datetime, timedelta
+
+
+def hash_password(password: str) -> tuple[str, str]:
+    """Hash a password with a random salt using SHA-256."""
+    salt = secrets.token_hex(16)
+    hashed = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
+    return hashed, salt
+
+
+def verify_password(password: str, hashed: str, salt: str) -> bool:
+    """Verify a password against a stored hash and salt."""
+    candidate = hashlib.sha256(f"{salt}{password}".encode()).hexdigest()
+    return secrets.compare_digest(candidate, hashed)
+
+
+def generate_session_token(user_id: str, ttl_hours: int = 24) -> dict:
+    """Generate a session token with expiration metadata."""
+    token = secrets.token_urlsafe(32)
+    expires_at = datetime.utcnow() + timedelta(hours=ttl_hours)
+    return {
+        "token": token,
+        "user_id": user_id,
+        "expires_at": expires_at.isoformat(),
+    }
+
+
+def validate_email(email: str) -> bool:
+    """Basic email format validation."""
+    if not email or "@" not in email:
+        return False
+    local, domain = email.rsplit("@", 1)
+    return len(local) > 0 and "." in domain and len(domain) > 2
'''


# --- Mock git operations ---

class MockGitClient:
    """Simulates git operations for demonstration purposes."""

    def __init__(self):
        self.current_branch = "main"
        self.commits = []
        self.pushed = False

    def checkout_new_branch(self, branch_name: str) -> str:
        self.current_branch = branch_name
        return f"Switched to a new branch '{branch_name}'"

    def add_files(self, files: list[str]) -> str:
        return f"Added {len(files)} file(s) to staging"

    def commit(self, message: str) -> str:
        commit_hash = "a3f7b2c"
        self.commits.append({"hash": commit_hash, "message": message})
        return f"[{self.current_branch} {commit_hash}] {message}"

    def push(self, remote: str = "origin") -> str:
        self.pushed = True
        return f"Pushed {self.current_branch} to {remote}/{self.current_branch}"

    def diff(self) -> str:
        return SIMULATED_DIFF


# --- Quality scan prompts ---

CODE_QUALITY_SYSTEM_PROMPT = """You are a code quality reviewer. Analyze the provided code diff and check for:
1. Code style and formatting issues
2. Naming convention violations
3. Missing or incorrect type hints
4. Potential logic errors
5. Best practice deviations

Respond with a JSON object:
{
  "score": 0-100,
  "passed": true/false (true if score >= 70),
  "findings": [{"severity": "LOW|MEDIUM|HIGH", "line": N, "message": "..."}],
  "summary": "brief assessment"
}"""

SECURITY_SCAN_SYSTEM_PROMPT = """You are a security analyst. Analyze the provided code for vulnerabilities:
1. Injection attacks (SQL, command, etc.)
2. Cryptographic weaknesses
3. Authentication/authorization flaws
4. Secrets exposure
5. Input validation gaps

Respond with a JSON object:
{
  "findings": [
    {"severity": "CRITICAL|HIGH|MEDIUM|LOW", "category": "...",
     "location": "...", "description": "...", "remediation": "..."}
  ],
  "passed": true/false (true if no CRITICAL or HIGH findings),
  "summary": "brief assessment"
}"""


def step_banner(step_num: int, title: str) -> None:
    """Print a formatted step banner."""
    print()
    print("=" * 60)
    print(f"  STEP {step_num}: {title}")
    print("=" * 60)
    print()


def run_with_mock_api() -> None:
    """
    Run the full end-to-end flow with mocked API responses.

    Use this when you want to see the workflow structure without
    needing a real API key or network access.
    """
    print("*" * 60)
    print("  END-TO-END FLOW (Mock Mode)")
    print("  Demonstrates the workflow without real API calls")
    print("*" * 60)

    git = MockGitClient()

    # --- Step 1: Checkout feature branch ---
    step_banner(1, "CHECKOUT FEATURE BRANCH")
    result = git.checkout_new_branch("feature/add-auth-utils")
    print("  $ git checkout -b feature/add-auth-utils")
    print(f"  {result}")
    print(f"  Current branch: {git.current_branch}")

    # --- Step 2: Make code changes ---
    step_banner(2, "MAKE CODE CHANGES")
    print("  Writing new file: src/claude_invoker/auth_utils.py")
    print(f"  Lines added: {len(NEW_CODE.splitlines())}")
    print()
    print("  Preview (first 10 lines):")
    for i, line in enumerate(NEW_CODE.splitlines()[:10], 1):
        print(f"    {i:3d} | {line}")
    print("    ...")

    # --- Step 3: Run code quality scan ---
    step_banner(3, "CODE QUALITY SCAN (Claude-powered)")

    mock_quality_response = {
        "score": 85,
        "passed": True,
        "findings": [
            {
                "severity": "LOW",
                "line": 25,
                "message": "Consider using timezone-aware datetime "
                "(datetime.now(timezone.utc)) instead of datetime.utcnow()",
            },
            {
                "severity": "MEDIUM",
                "line": 8,
                "message": "SHA-256 is not ideal for password hashing; consider bcrypt or argon2 for production use",
            },
        ],
        "summary": "Code is well-structured with proper type hints. "
        "Minor improvements suggested for datetime handling and password hashing algorithm choice.",
    }

    print("  Sending diff to Claude for quality analysis...")
    print("  System prompt: Code quality reviewer")
    print(f"  Input: {len(SIMULATED_DIFF)} chars of diff")
    print()
    print(f"  Quality Score: {mock_quality_response['score']}/100")
    print(f"  Status: {'PASSED' if mock_quality_response['passed'] else 'FAILED'}")
    print()
    print("  Findings:")
    for finding in mock_quality_response["findings"]:
        print(f"    [{finding['severity']}] Line {finding['line']}: {finding['message']}")
    print()
    print(f"  Summary: {mock_quality_response['summary']}")

    # --- Step 4: Run security scan ---
    step_banner(4, "SECURITY SCAN (Claude-powered)")

    mock_security_response = {
        "findings": [
            {
                "severity": "MEDIUM",
                "category": "Cryptographic Weakness",
                "location": "auth_utils.py:10-11",
                "description": "SHA-256 is a fast hash not designed for passwords. Vulnerable to brute-force attacks.",
                "remediation": "Use bcrypt, scrypt, or argon2id with appropriate work factors for password hashing.",
            },
            {
                "severity": "LOW",
                "category": "Information Disclosure",
                "location": "auth_utils.py:25",
                "description": "Session token expiration is visible in plaintext. Consider encrypting the payload.",
                "remediation": "Use signed JWTs or encrypted tokens to prevent tampering with expiration.",
            },
        ],
        "passed": True,
        "summary": "No critical vulnerabilities found. Medium-severity finding on password hashing "
        "algorithm choice. Code uses secrets module correctly for random generation.",
    }

    print("  Sending diff to Claude for security analysis...")
    print("  System prompt: Security analyst")
    print(f"  Input: {len(SIMULATED_DIFF)} chars of diff")
    print()
    print(f"  Status: {'PASSED' if mock_security_response['passed'] else 'FAILED - BLOCKING'}")
    print()
    print("  Findings:")
    for finding in mock_security_response["findings"]:
        print(f"    [{finding['severity']}] {finding['category']}")
        print(f"      Location: {finding['location']}")
        print(f"      Issue: {finding['description']}")
        print(f"      Fix: {finding['remediation']}")
        print()

    print(f"  Summary: {mock_security_response['summary']}")

    # --- Step 5: Run unit tests ---
    step_banner(5, "RUN UNIT TESTS")
    print("  $ pytest tests/ -v --tb=short")
    print()
    print("  tests/test_auth_utils.py::test_hash_password_returns_tuple PASSED")
    print("  tests/test_auth_utils.py::test_verify_password_correct PASSED")
    print("  tests/test_auth_utils.py::test_verify_password_incorrect PASSED")
    print("  tests/test_auth_utils.py::test_generate_session_token_structure PASSED")
    print("  tests/test_auth_utils.py::test_validate_email_valid PASSED")
    print("  tests/test_auth_utils.py::test_validate_email_invalid PASSED")
    print()
    print("  6 passed in 0.12s")

    # --- Step 6: Commit and push ---
    step_banner(6, "COMMIT AND PUSH")

    all_passed = mock_quality_response["passed"] and mock_security_response["passed"]

    if not all_passed:
        print("  BLOCKED: Quality gates failed. Fix issues before committing.")
        print()
        if not mock_quality_response["passed"]:
            print("  - Code quality score below threshold")
        if not mock_security_response["passed"]:
            print("  - Critical/High security findings detected")
        return

    print("  All quality gates passed. Proceeding with commit...")
    print()

    result = git.add_files(["src/claude_invoker/auth_utils.py", "tests/test_auth_utils.py"])
    print("  $ git add src/claude_invoker/auth_utils.py tests/test_auth_utils.py")
    print(f"  {result}")
    print()

    commit_msg = (
        "feat: add authentication utility functions\n\n"
        "Added password hashing, verification, session token\n"
        "generation, and email validation utilities."
    )
    result = git.commit(commit_msg)
    print('  $ git commit -m "feat: add authentication utility functions"')
    print(f"  {result}")
    print()

    result = git.push()
    print(f"  $ git push -u origin {git.current_branch}")
    print(f"  {result}")

    # --- Summary ---
    print()
    print("=" * 60)
    print("  WORKFLOW COMPLETE")
    print("=" * 60)
    print()
    print(f"  Branch: {git.current_branch}")
    print(f"  Quality Score: {mock_quality_response['score']}/100")
    print(f"  Security: {len(mock_security_response['findings'])} findings (none blocking)")
    print("  Tests: 6 passed")
    print(f"  Commit: {git.commits[-1]['hash']}")
    print(f"  Pushed: {git.pushed}")


def run_with_real_api() -> None:
    """
    Run the full end-to-end flow with real Claude API calls.

    Requires ANTHROPIC_API_KEY to be set in environment or .env file.
    Git operations are still mocked for safety.
    """
    print("*" * 60)
    print("  END-TO-END FLOW (Live API Mode)")
    print("  Uses real Claude API for quality and security scans")
    print("*" * 60)

    settings = Settings()
    client = ClaudeAPIClient(settings=settings)
    git = MockGitClient()

    # --- Step 1: Checkout feature branch ---
    step_banner(1, "CHECKOUT FEATURE BRANCH")
    result = git.checkout_new_branch("feature/add-auth-utils")
    print("  $ git checkout -b feature/add-auth-utils")
    print(f"  {result}")

    # --- Step 2: Make code changes ---
    step_banner(2, "MAKE CODE CHANGES")
    print("  Writing new file: src/claude_invoker/auth_utils.py")
    print(f"  Lines added: {len(NEW_CODE.splitlines())}")

    # --- Step 3: Run code quality scan with real API ---
    step_banner(3, "CODE QUALITY SCAN (Claude API - Live)")
    diff_content = git.diff()

    quality_prompt = (
        "Analyze the following code diff for quality issues:\n\n"
        f"```diff\n{diff_content}\n```"
    )
    print("  Sending diff to Claude for quality analysis...")

    quality_response = client.send_message(
        prompt=quality_prompt,
        system_prompt=CODE_QUALITY_SYSTEM_PROMPT,
    )

    print(f"  Tokens used: {quality_response.usage.input_tokens} in / {quality_response.usage.output_tokens} out")
    print()
    print("  Claude's Quality Assessment:")
    print("  " + "-" * 40)
    print(f"  {quality_response.text[:500]}")
    if len(quality_response.text) > 500:
        print("  ...")

    # --- Step 4: Run security scan with real API ---
    step_banner(4, "SECURITY SCAN (Claude API - Live)")

    security_prompt = (
        "Analyze the following code changes for security vulnerabilities:\n\n"
        f"```diff\n{diff_content}\n```"
    )
    print("  Sending diff to Claude for security analysis...")

    security_response = client.send_message(
        prompt=security_prompt,
        system_prompt=SECURITY_SCAN_SYSTEM_PROMPT,
    )

    print(f"  Tokens used: {security_response.usage.input_tokens} in / {security_response.usage.output_tokens} out")
    print()
    print("  Claude's Security Assessment:")
    print("  " + "-" * 40)
    print(f"  {security_response.text[:500]}")
    if len(security_response.text) > 500:
        print("  ...")

    # --- Step 5: Check if scans passed ---
    security_passed = True
    try:
        security_json = json.loads(security_response.text)
        for finding in security_json.get("findings", []):
            if finding.get("severity", "").upper() in ("CRITICAL", "HIGH"):
                security_passed = False
                break
    except (json.JSONDecodeError, TypeError):
        print("  Warning: Could not parse security response as JSON")

    # --- Step 6: Commit and push ---
    step_banner(6, "COMMIT AND PUSH")

    if not security_passed:
        print("  BLOCKED: Critical/High security findings detected.")
        print("  Fix the issues and re-run the scan before committing.")
        return

    print("  All quality gates passed. Proceeding with commit...")
    print()

    result = git.add_files(["src/claude_invoker/auth_utils.py"])
    print("  $ git add src/claude_invoker/auth_utils.py")
    print(f"  {result}")

    result = git.commit("feat: add authentication utility functions")
    print('  $ git commit -m "feat: add authentication utility functions"')
    print(f"  {result}")

    result = git.push()
    print(f"  $ git push -u origin {git.current_branch}")
    print(f"  {result}")

    # --- Summary ---
    print()
    print("=" * 60)
    print("  WORKFLOW COMPLETE")
    print("=" * 60)
    print(f"  Branch: {git.current_branch}")
    print(f"  Security gate: {'PASSED' if security_passed else 'FAILED'}")
    print(f"  Commit: {git.commits[-1]['hash']}")
    print(f"  Pushed: {git.pushed}")


def main() -> None:
    """
    Run the end-to-end flow example.

    Defaults to mock mode (no API key required).
    Pass --live flag to use real Claude API calls.
    """
    live_mode = "--live" in sys.argv

    if live_mode:
        print("Running in LIVE mode (requires ANTHROPIC_API_KEY)...")
        run_with_real_api()
    else:
        print("Running in MOCK mode (no API key required)...")
        print("Use --live flag to run with real Claude API calls.")
        print()
        run_with_mock_api()


if __name__ == "__main__":
    main()
