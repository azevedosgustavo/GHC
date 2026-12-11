# Security Policy

## Supported Versions

Only the latest release and the `main` branch receive security updates and patches.

| Version | Supported          |
| ------- | ------------------ |
| 0.1.x   | :white_check_mark: |
| < 0.1.0 | :x:                |

## Compatibility & Scope Considerations

GHC is intentionally designed and compiled using an older Python runtime to preserve compatibility with legacy Windows operating systems (**Windows Vista SP2, Windows 7, and Windows 8**), in addition to modern Windows versions.

Because of this deliberate architectural decision, the following are considered **out of scope** unless accompanied by a concrete, reproducible exploit against GHC itself:

- Automated scanner alerts or reports solely pointing out that the target OS (Vista, 7, 8) or the bundled Python runtime has reached End-of-Life (EOL).
- Vulnerabilities inherent to third-party AI providers (such as GitHub Copilot, ChatGPT, Claude, etc.), which must be reported directly to their respective vendors.
- Security exposure, data loss, or unintended system changes resulting from user configuration or permissive execution modes (such as enabling Autopilot or running unverified commands).

## What Is In Scope

We take vulnerabilities in the GHC codebase seriously, especially issues involving:

- Credential or API token exposure (e.g., flaws in local storage or Windows DPAPI handling).
- Bypassing user-selected permission modes (e.g., executing commands in Chat-only or Manual mode without user approval).
- Arbitrary code execution or privilege escalation caused by GHC input handling or file parsing.

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub Issues.**

Instead, please report them privately using **GitHub Private Vulnerability Reporting**: go to the **Security** tab of this repository and click **"Report a vulnerability"**.

When submitting a report, please include:

- The GHC version and Windows version (e.g., Vista SP2, Windows 7, Windows 11).
- A clear description of the issue and potential impact.
- Step-by-step instructions or a minimal proof of concept to reproduce the behavior.

## Response Process

We aim to acknowledge receipt of your report within **5 business days** and provide an initial assessment once the issue is reproduced. Confirmed vulnerabilities will be prioritized and patched as quickly as possible without breaking compatibility for supported legacy systems whenever feasible.
