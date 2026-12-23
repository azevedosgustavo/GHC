# Security Policy

## Supported Versions

Only the latest stable release and the `main` branch receive security updates and patches.

| Version | Supported          |
| ------- | ------------------ |
| 0.2.x   | :white_check_mark: |
| < 0.2.0 | :x:                |

## Compatibility & Runtime Considerations

GHC supports Windows from **Windows Vista SP2 through Windows 11** using a **32-bit (x86)** build for broad compatibility and low memory usage.

The default runtime is **PythonVista 3.15 (32-bit) with UCRT**, a port compatible with official Python 3.15 used specifically to enable compatibility with Windows Vista SP2 (and Windows 7/8/8.1), while bringing modern Python and OpenSSL (TLS 1.2/1.3) to all supported Windows versions. On Windows 10 and 11, the installer also provides an **experimental option** to use the latest official Python runtime. Windows Vista SP2, Windows Server 2008 SP2, Windows 7 SP1, and Windows Server 2008 R2 SP1 require the Microsoft update **KB3063858** (see the `README.md` for details).

Because preserving compatibility with legacy Windows systems is a deliberate architectural decision, the following are considered **out of scope** unless accompanied by a concrete, reproducible exploit against GHC itself:

- Automated scanner alerts or reports solely pointing out that the target OS (Vista SP2, Windows 7, Windows 8/8.1) has reached End-of-Life (EOL).
- Reports solely flagging that **PythonVista 3.15 with UCRT** is a community-maintained port of Python 3.15 rather than an official `python.org` build, without a demonstrated security flaw.
- Vulnerabilities inherent to third-party AI providers or models (such as GitHub Copilot, ChatGPT/OpenAI, Azure OpenAI, Claude, Gemini, DeepSeek, or local LLM servers), which must be reported directly to their respective vendors.
- Security exposure, data loss, or unintended system changes resulting from user configuration, third-party skills, or permissive execution modes (such as enabling Autopilot or running unverified commands).

## What Is In Scope

We take vulnerabilities in the GHC codebase and packaging seriously, especially issues involving:

- Credential or API token exposure (e.g., flaws in local storage, logging, or Windows DPAPI handling).
- Bypassing user-selected permission modes (e.g., executing commands in Chat-only or Manual mode without user approval).
- Arbitrary code execution or privilege escalation caused by GHC input handling, attachment/file parsing (e.g., PDF, DOCX, XLSX, or images), or installer/updater behavior.
- Confirmed, exploitable vulnerabilities in bundled runtime libraries or TLS/certificate validation (e.g., `Pillow`, `pypdf`, or `cacert.pem` configuration).

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub Issues.**

Instead, please report them privately using **GitHub Private Vulnerability Reporting**: go to the **Security** tab of this repository and click **"Report a vulnerability"**.

When submitting a report, please include:

- The GHC version and runtime in use (e.g., `PythonVista 3.15` or the experimental official Python runtime).
- The Windows version and architecture (e.g., Vista SP2 x86, Windows 7 x64, Windows 11 x64).
- A clear description of the issue and potential impact.
- Step-by-step instructions or a minimal proof of concept to reproduce the behavior.

## Response Process

We aim to acknowledge receipt of your report within **5 business days** and provide an initial assessment once the issue is reproduced. Confirmed vulnerabilities will be prioritized and patched as quickly as possible without breaking compatibility for supported legacy systems whenever feasible.