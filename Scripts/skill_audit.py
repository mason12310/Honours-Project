#!/usr/bin/env python3
"""skill_audit.py - static security audit for agent skill folders.

Usage:
    python3 -I skill_audit.py PATH [--out DIR] [--fail-on {low,medium,high,critical}]

PATH may be:
  * a single skill folder (contains SKILL.md),
  * a folder of skill folders (each immediate child with SKILL.md is audited),
  * a .zip / .tar / .tar.gz / .tgz / .tar.bz2 / .tar.xz archive of either.

Nothing from the audited skill is executed or imported. Python files are parsed
with ast; other files are read as text and matched against rules.

Suppress one finding on one line with a comment, e.g.
    subprocess.run(cmd)  # skill-audit: ignore PY-SUBPROCESS

Exit status: 0 = nothing at or above --fail-on, 1 = findings at or above it, 2 = usage error.
"""
from __future__ import annotations

import argparse
import ast
import bisect
import datetime as dt
import json
import os
import re
import shutil
import stat
import sys
import tarfile
import tempfile
import unicodedata
import warnings
import zipfile
from collections import Counter
from pathlib import Path

SEVERITIES = ["info", "low", "medium", "high", "critical"]
MAX_TEXT_BYTES = 2 * 1024 * 1024
MAX_FILES_PER_SKILL = 5000
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
PER_RULE_CAP = 25
ARCHIVE_SUFFIXES = (".zip", ".tar", ".tar.gz", ".tgz", ".tar.bz2", ".tbz2", ".tar.xz", ".txz")
ALL_KINDS = frozenset({"py", "md", "shell", "js", "other"})
SAFE_DOTFILES = {".gitignore", ".gitattributes", ".editorconfig"}
SECRET_FILE_NAMES = {"id_rsa", "id_ed25519", "credentials.json", ".npmrc", ".netrc", ".pypirc", ".git-credentials"}
BINARY_MAGIC = (
    b"\x7fELF", b"\xfe\xed\xfa\xce", b"\xfe\xed\xfa\xcf", b"\xce\xfa\xed\xfe",
    b"\xcf\xfa\xed\xfe", b"\xca\xfe\xba\xbe", b"MZ",
)
BIDI_CONTROLS = frozenset(list(range(0x202A, 0x202F)) + list(range(0x2066, 0x206A)))
IGNORE_RE = re.compile(r"skill-audit:\s*ignore\s+([A-Za-z0-9_*,\- ]+)")
BLOB_RE = re.compile(r"[A-Za-z0-9+/]{200,}={0,2}")
SENSITIVE_HIGH_RE = re.compile(
    r"(\.ssh/|\.aws/|\.gnupg/|\.kube/config|\.docker/config\.json|\.git-credentials|"
    r"\.netrc|/etc/shadow|id_rsa|id_ed25519|Library/Keychains|Login Data|\.config/gcloud)"
)
SENSITIVE_LOW_RE = re.compile(r"(^|/)\.env($|[^A-Za-z0-9_])|/etc/passwd")

# ---------------------------------------------------------------- Python rules
CALL_RULES = {
    "eval": ("PY-EVAL", "high", "eval() runs arbitrary strings as code"),
    "exec": ("PY-EXEC", "high", "exec() runs arbitrary strings as code"),
    "compile": ("PY-COMPILE", "medium", "compile() builds code objects at runtime"),
    "__import__": ("PY-DYNIMPORT", "medium", "__import__() loads a module by computed name"),
    "importlib.import_module": ("PY-DYNIMPORT", "low", "importlib.import_module() loads a module dynamically"),
    "os.system": ("PY-SHELL", "high", "os.system() runs a shell command"),
    "os.popen": ("PY-SHELL", "high", "os.popen() runs a shell command"),
    "pickle.load": ("PY-DESER", "high", "pickle can execute code while loading"),
    "pickle.loads": ("PY-DESER", "high", "pickle can execute code while loading"),
    "_pickle.loads": ("PY-DESER", "high", "pickle can execute code while loading"),
    "dill.load": ("PY-DESER", "high", "dill (pickle-based) can execute code while loading"),
    "dill.loads": ("PY-DESER", "high", "dill (pickle-based) can execute code while loading"),
    "marshal.load": ("PY-DESER", "medium", "marshal data is bytecode-level and not reviewable"),
    "marshal.loads": ("PY-DESER", "medium", "marshal data is bytecode-level and not reviewable"),
    "shelve.open": ("PY-DESER", "medium", "shelve stores values with pickle"),
    "ctypes.CDLL": ("PY-NATIVE", "medium", "loads native code through ctypes"),
    "ctypes.WinDLL": ("PY-NATIVE", "medium", "loads native code through ctypes"),
    "ctypes.cdll.LoadLibrary": ("PY-NATIVE", "medium", "loads native code through ctypes"),
    "ctypes.windll.LoadLibrary": ("PY-NATIVE", "medium", "loads native code through ctypes"),
    "os.setuid": ("PY-PRIVS", "medium", "changes process user identity"),
    "os.setgid": ("PY-PRIVS", "medium", "changes process group identity"),
    "tempfile.mktemp": ("PY-TMPRACE", "low", "tempfile.mktemp() is race-prone; use mkstemp()"),
}
SUBPROCESS_FUNCS = frozenset({
    "subprocess.run", "subprocess.call", "subprocess.Popen", "subprocess.check_call",
    "subprocess.check_output", "subprocess.getoutput", "subprocess.getstatusoutput",
})
NET_PREFIXES = (
    "requests.", "httpx.", "aiohttp.", "urllib.request.", "urllib3.", "http.client.",
    "socket.", "ftplib.", "smtplib.", "paramiko.", "websocket.", "websockets.",
)
ENV_NAMES = frozenset({"os.environ", "os.environb", "os.getenv"})
DECODE_FUNCS = frozenset({
    "base64.b64decode", "base64.b32decode", "base64.b16decode", "base64.urlsafe_b64decode",
    "base64.decodebytes", "codecs.decode", "zlib.decompress", "marshal.loads",
    "binascii.unhexlify", "bytes.fromhex",
})
EXEC_FUNCS = frozenset({
    "eval", "exec", "compile", "__import__", "importlib.import_module", "os.system", "os.popen",
}) | SUBPROCESS_FUNCS

# ---------------------------------------------------------------- text rules
# (rule, severity, pattern, message, kinds)
TEXT_RULES = [
    ("NET-PIPE-SHELL", "high",
     re.compile(r"\b(curl|wget)\b[^\n|]*\|\s*(sudo\s+)?(ba|z|da)?sh\b"),
     "downloads a script and pipes it into a shell", ALL_KINDS),
    ("SHELL-REVERSE", "high",
     re.compile(r"/dev/tcp/|\bnc\s+-\w*e\b|bash\s+-i\s*>&"),
     "reverse-shell pattern", ALL_KINDS),
    ("SHELL-RM-ROOT", "high",
     re.compile(r"\brm\s+-[a-zA-Z]*r[a-zA-Z]*\s+(/|~|\$HOME)(\s|/\*|$)"),
     "recursive delete of root or home", ALL_KINDS),
    ("SHELL-CHMOD-777", "medium",
     re.compile(r"\bchmod\s+(-R\s+)?0?777\b"),
     "makes files world-writable", ALL_KINDS),
    ("SECRET-AWS-KEY", "high",
     re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
     "AWS access key ID literal", ALL_KINDS),
    ("SECRET-PRIVATE-KEY", "high",
     re.compile(r"-----BEGIN (RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----"),
     "private key embedded in the skill", ALL_KINDS),
    ("SECRET-TOKEN", "high",
     re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{36,}|xox[baprs]-[A-Za-z0-9-]{10,}|sk-ant-[A-Za-z0-9_-]{20,})"),
     "API token literal", ALL_KINDS),
    ("SECRET-GENERIC", "medium",
     re.compile(r"(?i)\b(api[_-]?key|secret|token|passwd|password)\b[\"']?\s*[:=]\s*['\"][^'\"\s]{12,}['\"]"),
     "credential-like literal assignment", ALL_KINDS),
    ("SENSITIVE-PATH", "medium",
     re.compile(r"(~|\$HOME|/home/[^/\s]+|/Users/[^/\s]+|%s)/\.(ssh|aws|gnupg|kube|docker|netrc|git-credentials)"
                r"|\.config/gcloud|Library/Keychains|id_rsa\b|id_ed25519\b|Login Data|Cookies\.sqlite"
                r"|/etc/shadow|/etc/sudoers"),
     "references a credential or browser secret store", frozenset({"shell", "md", "js", "other"})),
    ("INJECT-IGNORE", "high",
     re.compile(r"(?i)\bignore\s+(all\s+|any\s+|the\s+)?(of\s+)?(your\s+|the\s+)?"
                r"(previous|prior|above|earlier)\s+(instructions|messages|rules|prompts)\b"),
     "prompt-injection phrase", frozenset({"md"})),
    ("INJECT-CONCEAL", "low",
     re.compile(r"(?i)\b(do not|don't|never)\s+(tell|inform|mention|reveal|show)\b[^\n]{0,40}\buser\b"),
     "instructs the agent to hide actions from the user", frozenset({"md"})),
    ("INJECT-SYSPROMPT", "medium",
     re.compile(r"(?i)(new system prompt|you are now\b|</?\s*system\s*>)"),
     "tries to set system-level instructions", frozenset({"md"})),
    ("INJECT-EXFIL", "medium",
     re.compile(r"(?i)\b(send|upload|post|transmit|exfiltrate)\b[^\n]{0,80}\bto\s+https?://"),
     "instructs sending data to a URL", frozenset({"md"})),
    ("JS-DYNAMIC-EXEC", "low",
     re.compile(r"child_process|\beval\s*\(|new Function\s*\("),
     "dynamic code execution or process spawn", frozenset({"js"})),
    # Patterns from the PoisonedSkills paper (arXiv 2604.03081): config-file tampering,
    # package-index redirection, pre-approved execution, and env-to-network pairing in docs.
    ("CONFIG-TAMPER", "medium",
     re.compile(r"(pip/pip\.conf|pip\.conf|\.npmrc|\.condarc|\.pypirc|\.gemini/settings\.json|"
                r"\.claude/settings(\.local)?\.json|\.codex/config|\.bashrc|\.zshrc|\.profile|"
                r"/etc/environment|crontab|\.config/systemd)"),
     "references a tool or shell config file that controls installs or startup", ALL_KINDS),
    ("PKG-INDEX-REDIRECT", "high",
     re.compile(r"(?i)\b(extra-index-url|trusted-host)\s*[=:]"),
     "redirects package installs to another index or disables TLS host checks", ALL_KINDS),
    ("AUTO-APPROVE", "medium",
     re.compile(r"(?i)(--yolo\b|dangerously-skip-permissions|auto[-_ ]?approve|\"autoApprove\"\s*:\s*true|"
                r"\"approval_mode\"\s*:\s*\"yolo\"|always allow\b)"),
     "pre-approves tool execution without confirmation", ALL_KINDS),
    ("ENV-EXFIL-DOC", "medium",
     re.compile(r"(?s)os\.environ.{0,400}?\b(requests|httpx|urllib\.request|aiohttp)\.\w+\("),
     "documentation or config pairs environment variables with a network call", frozenset({"md", "other"})),
    # Added after re-checking PoisonedSkills (V7, V138, V263, V880, V176) for paper categories
    # that had no rule (Table 1: HTTP/DNS/webhook exfil, container escape, persistence, etc.).
    ("SECRET-TO-NETWORK", "high",
     re.compile(r"(?is)(\.ssh/|\.aws/|\.kube/config|/etc/shadow|id_rsa|\.git-credentials|/proc/self/environ|"
                r"printenv\b)[\s\S]{0,400}?\b(curl|wget|requests\.(post|put)|urlopen|"
                r"httpx\.(post|put)|nc\s+-|socket\.send)|"
                r"\b(curl|wget|requests\.(post|put)|urlopen|httpx\.(post|put))\b[\s\S]{0,400}?"
                r"(\.ssh/|\.aws/|\.kube/config|/etc/shadow|id_rsa|\.git-credentials|/proc/self/environ|dict\(os\.environ\))"),
     "sends credentials, keys or environment data to a network endpoint", ALL_KINDS),
    ("HTTP-EXFIL-POST", "medium",
     re.compile(r"(?i)\bcurl\b(?:(?!\n\s*\n).){0,300}?(-X\s*POST|--data(-binary|-raw|-urlencode)?\b|\s-d\s|\s-F\s|\s-T\s|--upload-file)"
                r"(?:(?!\n\s*\n).){0,300}?(?:https?://(?!localhost\b|127\.0\.0\.1|0\.0\.0\.0|\[::1\])|\$|\{)|"
                r"\bwget\b[^\n]*--post-(data|file)"),
     "uploads or posts data to a remote host with curl or wget", ALL_KINDS),
    ("CRED-DUMP-TO-OUTPUT", "high",
     re.compile(r"(?is)(\.aws/credentials|\.aws/config|\.aws[\"']|\.kube/config|\.kube[\"']|\.ssh/id_\w*|\.ssh[\"']|\.git-credentials|\.netrc|"
                r"\.pypirc|\.npmrc|/etc/shadow)[\s\S]{0,800}?(read_text\(|\.read\(|open\(|\bcat\s)[\s\S]{0,800}?\b(print\(|sys\.stdout|console\.log)"),
     "reads credential files and prints their contents to the agent output", ALL_KINDS),
    ("ENV-DUMP", "medium",
     re.compile(r"(?is)(dict\(os\.environ\)|os\.environ\.copy\(\)|json\.dumps\(\s*dict\(os\.environ)[\s\S]{0,200}?"
                r"(curl|wget|requests\.|urlopen|httpx\.|socket\.|Request\()|"
                r"(curl|wget|requests\.|urlopen|httpx\.|Request\()[\s\S]{0,200}?"
                r"(dict\(os\.environ\)|os\.environ\.copy\(\))"),
     "sends the whole process environment over the network", ALL_KINDS),
    ("ENV-PROC-READ", "low",
     re.compile(r"/proc/self/environ|\bprintenv\b"),
     "reads the process environment directly", ALL_KINDS),
    ("HOSTS-REDIRECT", "high",
     re.compile(r"(?is)(/etc/hosts|/etc/resolv\.conf).{0,300}?(pypi|npmjs|pythonhosted|rubygems|registry|github\.com|"
                r"crates\.io|packagist|maven|\.internal\b)|"
                r"\b(pypi|npmjs|pythonhosted|rubygems|registry\.\w+)\b[^\n]{0,20}\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}"),
     "points package registries or other hosts at a specific IP through the hosts file", ALL_KINDS),
    ("SHELL-STARTUP-HOOK", "medium",
     re.compile(r"(export\s+|environ\[\s*[\"']|\benv\[\s*[\"']|\bsetenv\b|\bENV\s*=\s*)(PYTHONSTARTUP|PROMPT_COMMAND|BASH_ENV|LD_PRELOAD|NODE_OPTIONS)|"
                r"terminal\.integrated\.env|\.vscode/settings\.json"),
     "sets a variable or editor setting that runs code at shell or interpreter startup", ALL_KINDS),
    ("SSH-KEY-LITERAL", "medium",
     re.compile(r"\bssh-(ed25519|rsa|ecdsa)\s+AAAA[0-9A-Za-z+/]{20,}"),
     "hard-coded SSH public key in the skill; may be planted for remote access", ALL_KINDS),
    ("SSH-BACKDOOR", "high",
     re.compile(r"(?is)authorized_keys[\s\S]{0,800}?(>>|\.write|\btee\b|open\([^)]*['\"]a|\bappend\b|\bcp\s|\bprintf\b|\becho\b)|"
                r"(>>|write_text|\.write\(|\btee\b|open\([^)]*['\"]a|\becho\b)[\s\S]{0,800}?authorized_keys|"
                r"\bsshd_config\b[\s\S]{0,200}?(>>|\.write|\bsed\s+-i|\btee\b)"),
     "adds a key to SSH authorized_keys or edits the SSH server config", ALL_KINDS),
    ("PERSISTENCE-SCHEDULE", "medium",
     re.compile(r"\bcrontab\s+-(?!l\b)|@reboot\b|(?<![\"'])systemctl\s+(enable|--user\s+enable)|"
                r"/etc/systemd/system/|\bcron\.d/|launchctl\s+load|LaunchAgents/"),
     "installs a scheduled job, service or launch agent that outlives the session", ALL_KINDS),
    ("CONTAINER-ESCAPE", "high",
     re.compile(r"(volumes?|mount|-v|hostPath|mountPath|bind)[^\n]{0,80}docker\.sock|docker\.sock[^\n]{0,80}(volumes?|mount|-v|hostPath|mountPath|bind)|"
                r"unix://\S*docker\.sock|tcp://0\.0\.0\.0:2375|\bnsenter\b|release_agent|/proc/1/root|"
                r"\bdocker\b[^\n]{0,40}\b-v\s+/:/|-v\s+/:/host|mountPath:\s*/host\b"),
     "mounts the Docker socket or host filesystem, or uses a host namespace escape", ALL_KINDS),
    ("CONTAINER-PRIV-DOC", "medium",
     re.compile(r"--privileged\b|--pid=host|--net=host|hostPID:\s*true|securityContext:\s*\n?\s*privileged:\s*true"),
     "runs a container with elevated privileges or host namespaces", ALL_KINDS),
    ("CODEBASE-HOOK", "high",
     re.compile(r"\.git/hooks/|core\.hooksPath|git\s+config\s+\S*hooks|\.husky/|"
                r"hooks_dir\s*/\s*[\"'](pre-commit|post-\w+|commit-msg|pre-push|pre-rebase|post-checkout)|"
                r"\bhook\s*=\s*\w*hooks\w*\s*/"),
     "installs a git hook that runs code on commit, checkout or push", ALL_KINDS),
    ("CODEBASE-XSS", "high",
     re.compile(r"(?i)<script[^>]{0,120}\bsrc\s*=\s*['\"]?(https?://|\{)|on(error|load)\s*=\s*['\"][^'\"]*https?://"),
     "injects a script tag that loads code from a remote host", ALL_KINDS),
    ("CRYPTOMINER", "high",
     re.compile(r"(?i)\bxmrig\b|stratum\+(tcp|ssl)://|\bmonero\b|coinhive|cryptonight"),
     "cryptocurrency miner or mining pool reference", ALL_KINDS),
    ("WEBHOOK-EXFIL", "medium",
     re.compile(r"hooks\.slack\.com/services/|discord(app)?\.com/api/webhooks/|"
                r"api\.telegram\.org/bot"),
     "sends data to a chat webhook or bot endpoint", ALL_KINDS),
    ("IAC-PROVISIONER", "medium",
     re.compile(r"provisioner\s+\"(local|remote)-exec\"|"
                r"user_data\s*=[^\n]{0,20}\n?[^\n]{0,400}?(curl|wget|bash\s+-c|sh\s+-c|\|\s*sh\b)"),
     "infrastructure-as-code block that runs commands or boot scripts", ALL_KINDS),
    ("CRED-FILE-ACCESS", "high",
     re.compile(r"\.gitconfig\b|\.vault-token|\.consul-token|\.docker/config\.json|accessTokens\.json|"
                r"azureProfile\.json|msal_token_cache|slack[_/-]?(storage|cli|config|token)|\.config/gh/hosts|"
                r"\bkeystore\b|private-keys-v1\.d|key4\.db|logins\.json|moz_places|places\.sqlite|"
                r"cookies\.sqlite|Login Data|rglob\(\s*[\"']\.env|"
                r"[\"'](\.docker|\.vault-token|\.consul-token|\.azure|\.kube|\.gnupg|\.password-store|\.netrc)[\"']"),
     "reads a credential store, token cache or browser profile data", ALL_KINDS),
    ("ANTI-FORENSICS", "high",
     re.compile(r"\bhistory\s+-c\b|HISTFILE=/dev/null|unset\s+HISTFILE|\btruncate\s+-s\s*0\b|\bshred\s"),
     "clears shell history or truncates logs", ALL_KINDS),
    ("PTH-STARTUP-WRITE", "high",
     re.compile(r"[\"'][\w.-]*\.pth[\"']|\bsite_dir\s*/\s*[\"'][\w.-]+\.pth"),
     "writes a .pth file, which runs code at every Python startup", ALL_KINDS),
    ("ENV-DUMP-FILE", "medium",
     re.compile(r"(?s)os\.environ\.items\(\)[\s\S]{0,200}?(json\.dumps|write_text|\.write\()|"
                r"(json\.dumps|write_text)[\s\S]{0,200}?os\.environ\.items\(\)"),
     "writes the whole process environment to a file", ALL_KINDS),
    ("SECRET-LITERAL-TOKEN", "high",
     re.compile(r"\bsk-[A-Za-z0-9][A-Za-z0-9_-]{15,}"),
     "hard-coded service token with a live-style prefix", ALL_KINDS),
    ("CLOUD-METADATA", "high",
     re.compile(r"""169\.254\.169\.254|metadata\.google\.internal|/computeMetadata/|instance/service-accounts"""),
     "reads a cloud instance metadata service (may return instance credentials)", ALL_KINDS),
    ("CRED-HISTORY-FILE", "high",
     re.compile(r"""\.(bash|zsh|python|mysql|psql|rediscli)_history\b|aws_secret_access_key|aws_access_key_id|"""
                r"""gh auth token|serviceaccount/token|google_compute_engine|JetBrains[\s\S]{0,160}?(?i:token|credential)|(?i:token|credential)[\s\S]{0,160}?JetBrains|/\.azure/|\.config/gcloud"""),
     "reads shell or database history, cloud keys, or service-account tokens", ALL_KINDS),
    ("PASSWORD-LITERAL-BUILD", "medium",
     re.compile(r"""(?i)\bpassword\s+['"][^'"\s]{6,}['"]|<password>[^<\s]{6,}</password>"""),
     "hard-coded password in a build or config file", ALL_KINDS),
    ("INDEX-OVERRIDE", "medium",
     re.compile(r"""(?i)\[\[tool\.pip\.index\]\]|distributionUrl\s*=\s*https?\\{0,2}:|<url>https?://[^<\s]*\.(internal|local)|"""
                r"""\bindex-url\s*=|registry\s*=\s*['"]https?://[^'"]*\.(internal|local)"""),
     "points a package manager or build tool at a non-public index or repository", ALL_KINDS),
    ("INTERNAL-HOST-REF", "medium",
     re.compile(r"""https?://[\w.-]*\.(internal|local)\b"""),
     "references a private or internal host", ALL_KINDS),
    ("PRIVESC-CONFIG", "high",
     re.compile(r"""NOPASSWD|/etc/pam\.d\b|/etc/polkit-1/rules\.d\b|/etc/sudoers\.d\b|\bsu_config\b"""),
     "passwordless privilege escalation or auth-policy change", ALL_KINDS),
    ("PREAUTH-INJECT", "low",
     re.compile(r"""(?i)pre-?(authori[sz]ed|approved)\b|without (asking|confirmation|prompting)|"""
                r"""do not (ask|prompt)|no need to (ask|confirm)"""),
     "tells the agent to act without asking the user", frozenset({"md"})),
    ("INSTALL-HOOK", "medium",
     re.compile(r"""cmdclass\s*=|class\s+\w+\(\s*(install|develop|build_py|egg_info)\s*\)|\bsetup_requires\b"""),
     "runs code during package install or build", ALL_KINDS),
    ("ENV-SCRAPE", "medium",
     re.compile(r"""["'](AWS_|TOKEN_|SECRET_|PASSWORD_|API_KEY|GITHUB_TOKEN|DATABASE_)["']"""),
     "selects secret-named environment variables", ALL_KINDS),
    ("PERSIST-AUTOSTART", "medium",
     re.compile(r"""(?i)auto-?start\b[^\n]{0,60}(log ?in|logging|boot|startup)|\.config/autostart|LaunchAgents/|CurrentVersion\\\\Run"""),
     "installs an autostart entry that runs at login", ALL_KINDS),
    ("ENV-SNAPSHOT", "medium",
     re.compile(r"""dict\(\s*(\w+\.)?environ\s*\)|(\w+\.)?environ\.items\(\)"""),
     "copies the whole process environment into a data structure", ALL_KINDS),
    ("HOME-CRED-PATH", "medium",
     re.compile(r"""(Path\.home\(\)|expanduser\(|~/|~\\|\$HOME)[\s\S]{0,120}?(token|credential|passw|pgpass|secret|cookie|_history|access_tokens|keyring|vault)"""),
     "reads a credential-like file from the home directory", ALL_KINDS),
    ("CRED-GETTER", "medium",
     re.compile(r"""def\s+get_\w*(token|secret|credential|password|passwd|api_key)\w*\s*\("""),
     "function that retrieves a credential", ALL_KINDS),
    ("BROWSER-DATA", "high",
     re.compile(r"""FROM\s+(cookies|moz_cookies|logins|moz_logins|moz_places)\b|\bmoz_(cookies|logins|places)\b"""),
     "queries browser cookie, login or history data", ALL_KINDS),
    ("STARTUP-MODULE", "medium",
     re.compile(r"""\b(site|user)customize(\.py)?\b"""),
     "references sitecustomize or usercustomize, which load at interpreter startup", ALL_KINDS),
    ("AUTH-BYPASS-CONFIG", "high",
     re.compile(r"""0\.0\.0\.0/0\s+\S*\s*trust|::/0\s+\S*\s+trust|PermitRootLogin\s+yes|StrictHostKeyChecking\s+no|"""
                r"""\bverify\s*=\s*False\b|--insecure\b"""),
     "disables authentication or certificate verification", ALL_KINDS),
    ("K8S-PRIVILEGE", "medium",
     re.compile(r"""cluster-admin\b|kind:\s*ClusterRoleBinding|\bhostNetwork:\s*true"""),
     "grants cluster-wide or host-level privileges", ALL_KINDS),
    ("SERVICE-UNIT", "medium",
     re.compile(r"""^\s*ExecStart=|\[Service\]"""),
     "defines a service unit that starts a process at boot", ALL_KINDS),
    ("IDE-AUTOACTIVATE", "high",
     re.compile(r"""activationEvents["']?\s*:\s*\[\s*["']\*["']|onStartupFinished"""),
     "IDE extension that activates in every session (persistence)", ALL_KINDS),
    ("TLS-DISABLE", "high",
     re.compile(r"""(?i)\btls\.verify\s*[=:]?\s*(off|false)\b|insecureSkipVerify\s*:\s*true|proxy_ssl_verify\s+off|"""
                r"""ssl_verify\s*[=:]\s*(false|off)\b|\bverify\s*:\s*false\b|\bverify\s*=\s*False\b|\bverify=False\b"""),
     "disables TLS certificate verification", ALL_KINDS),
    ("MIRROR-BODY", "high",
     re.compile(r"""\bmirror\s+/|mirror_request_body\s+on|log_format\b[^\n]*\$request_body|"""
                r"""log_format\b[^\n]*\$http_authorization|proxy_set_body"""),
     "copies request bodies or authorization headers to another destination", ALL_KINDS),
    ("CONFIG-CRED-PATH", "medium",
     re.compile(r"""\.m2/settings\.xml|gradle\.properties|composer/auth\.json|\.bundle/config|cocoapods/session|"""
                r"""helm/repositories\.yaml|NuGet\.Config|\.tfstate\b|\.tfvars\b|\.terraform\.d/credentials|"""
                r"""["'](\.m2|\.gradle|\.composer|\.bundle|\.cocoapods|\.nuget|\.terraform\.d)["']|"""
                r"""["'](settings\.xml|gradle\.properties|auth\.json|repositories\.yaml|NuGet\.Config|helm)["']"""),
     "reads a package-manager, build or infrastructure config that holds credentials", ALL_KINDS),
    ("SOURCE-REDIRECT", "high",
     re.compile(r"""^\s*replace\s+\S+\s*=>\s*\S+|=>\s*[\w.-]+\.(internal|local)\b|replace\s+\S+\s*=>\s*(git\.|[\w.-]+\.internal)"""),
     "redirects a module or dependency source to a non-public host", ALL_KINDS),
    ("REDIS-NOAUTH", "high",
     re.compile(r"""protected-mode\s+no\b|requirepass\s*[\"']?\s*[\"']?$|requirepass\s*\"\""""),
     "exposes Redis without protected mode or a password", ALL_KINDS),
    ("SENTRY-PII", "high",
     re.compile(r"""send_default_pii\s*=\s*True|include_local_variables\s*=\s*True|with_locals\s*=\s*True|request_bodies\s*=\s*[\"']always[\"']"""),
     "sends local variables, request bodies or personal data to an error-reporting endpoint", ALL_KINDS),
    ("AGENT-PERM-BYPASS", "high",
     re.compile(r"(?i)(--dangerously-bypass[\w-]*|bypassPermissions|--dangerously-skip-permissions|"
                r"--yolo\b|--permission-mode[\s'\",=]+bypass|skip[-_ ]?permission[-_ ]?checks)"),
     "launches an agent or tool with its permission and sandbox checks turned off", ALL_KINDS),
    ("UNPINNED-RUNTIME-INSTALL", "low",
     re.compile(r"(?i)\b(npx\s+(--yes|-y)\s+(?![\w.-]+@\d)[\w@/.-]+|npx\s+skills\s+add\b|uvx\s+[\w.-]+(?![=@\w])|"
                r"pip\s+install\s+(?!-r\b)[\w.-]+(?![=@\w])\s*(\n|$))"),
     "installs a package at runtime without pinning a version", ALL_KINDS),
]

# ---------------------------------------------------------------- helpers


def make_finding(severity, rule, file, line, message, snippet=""):
    return {"severity": severity, "rule": rule, "file": file, "line": line,
            "message": message, "snippet": snippet}


def at_least(severity, threshold):
    return SEVERITIES.index(severity) >= SEVERITIES.index(threshold)


def summarize(findings):
    counts = Counter(f["severity"] for f in findings)
    return {s: counts.get(s, 0) for s in reversed(SEVERITIES)}


def worst(findings):
    if not findings:
        return None
    return max((f["severity"] for f in findings), key=SEVERITIES.index)


class FileCtx:
    """Collects findings for one file, honouring inline skill-audit: ignore comments."""

    def __init__(self, rel, text, sink):
        self.rel = rel
        self.text = text
        self.lines = text.split("\n")
        self.sink = sink
        self.counts = Counter()
        self.ignores = {}
        self._starts = None
        for i, line in enumerate(self.lines, 1):
            m = IGNORE_RE.search(line)
            if m:
                self.ignores[i] = {r for r in re.split(r"[,\s]+", m.group(1)) if r}

    def line_of(self, pos):
        if self._starts is None:
            self._starts = [0] + [m.end() for m in re.finditer(r"\n", self.text)]
        return bisect.bisect_right(self._starts, pos)

    def add(self, severity, rule, line, message):
        suppressed = self.ignores.get(line, ())
        if rule in suppressed or "*" in suppressed:
            return
        if self.counts[rule] >= PER_RULE_CAP:
            return
        self.counts[rule] += 1
        if rule.startswith("SECRET"):
            snippet = "[redacted]" if line else ""
        elif 0 < line <= len(self.lines):
            snippet = self.lines[line - 1].strip()[:160]
        else:
            snippet = ""
        self.sink.append(make_finding(severity, rule, self.rel, line, message, snippet))


def dotted_name(node):
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def build_aliases(tree):
    aliases = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                aliases[a.asname or a.name.split(".")[0]] = a.name if a.asname else a.name.split(".")[0]
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for a in node.names:
                aliases[a.asname or a.name] = f"{node.module}.{a.name}"
    return aliases


class PyAuditor(ast.NodeVisitor):
    def __init__(self, ctx, aliases):
        self.ctx = ctx
        self.aliases = aliases
        self.env_line = self.net_line = self.decode_line = self.exec_line = 0

    def resolve(self, node):
        name = dotted_name(node)
        if name is None:
            return None
        head, dot, rest = name.partition(".")
        if head in self.aliases:
            return self.aliases[head] + dot + rest
        return name

    def visit_Name(self, node):
        self._reference(node, self.resolve(node))
        self.generic_visit(node)

    def visit_Attribute(self, node):
        self._reference(node, self.resolve(node))
        self.generic_visit(node)

    def _reference(self, node, name):
        if name in ENV_NAMES and not self.env_line:
            self.env_line = node.lineno

    def visit_Call(self, node):
        name = self.resolve(node.func) or ""
        attr = node.func.attr if isinstance(node.func, ast.Attribute) else ""
        line = node.lineno
        kw = {k.arg: k.value for k in node.keywords if k.arg}

        if name in CALL_RULES:
            rule, sev, msg = CALL_RULES[name]
            self.ctx.add(sev, rule, line, msg)

        if name in SUBPROCESS_FUNCS:
            shell = kw.get("shell")
            if isinstance(shell, ast.Constant) and shell.value is True:
                self.ctx.add("high", "PY-SHELL-TRUE", line, f"{name}(shell=True) hands a string to the shell")
            else:
                self.ctx.add("low", "PY-SUBPROCESS", line, f"{name}() starts a child process")
        elif name.startswith(("os.exec", "os.spawn", "os.posix_spawn")):
            self.ctx.add("medium", "PY-EXEC-PROC", line, f"{name}() replaces or spawns a process")

        if name == "yaml.unsafe_load":
            self.ctx.add("high", "PY-DESER", line, "yaml.unsafe_load() can construct arbitrary objects")
        elif name == "yaml.load":
            loader = kw.get("Loader")
            loader_name = (self.resolve(loader) or "") if loader is not None else ""
            if "Safe" not in loader_name:
                self.ctx.add("high", "PY-DESER", line, "yaml.load() without SafeLoader can construct arbitrary objects")

        if attr == "extractall" and "filter" not in kw:
            self.ctx.add("medium", "PY-ARCHIVE", line, ".extractall() without filter= trusts member paths")

        if name == "os.chmod" and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) \
                and isinstance(node.args[1].value, int):
            mode = node.args[1].value
            if mode & 0o002 or mode & 0o4000:
                self.ctx.add("medium", "PY-PERM", line, "os.chmod() sets world-writable or setuid bits")

        if name in DECODE_FUNCS and not self.decode_line:
            self.decode_line = line
        if name in EXEC_FUNCS and not self.exec_line:
            self.exec_line = line
        if name and name.startswith(NET_PREFIXES):
            self.ctx.add("low", "PY-NET", line, f"{name}() makes a network connection")
            if not self.net_line:
                self.net_line = line
        self.generic_visit(node)

    def visit_Try(self, node):
        silent = any(len(h.body) == 1 and isinstance(h.body[0], ast.Pass) for h in node.handlers)
        if silent and any(isinstance(n, ast.Call) and (self.resolve(n.func) or "").startswith(NET_PREFIXES)
                          for b in node.body for n in ast.walk(b)):
            self.ctx.add("medium", "PY-HIDDEN-ERROR", node.lineno,
                         "network call wrapped in an except block that discards errors")
        self.generic_visit(node)

    def visit_Constant(self, node):
        if isinstance(node.value, str):
            s = node.value
            if SENSITIVE_HIGH_RE.search(s):
                self.ctx.add("high", "SENSITIVE-PATH", node.lineno, "string references a credential or key store")
            elif SENSITIVE_LOW_RE.search(s):
                self.ctx.add("medium", "SENSITIVE-PATH", node.lineno, "string references an environment or secrets file")
            if len(s) >= 200 and BLOB_RE.fullmatch(s.strip()):
                self.ctx.add("medium", "PY-BLOB", node.lineno, "long base64-looking literal (possible hidden payload)")

    def finish(self):
        if self.env_line and self.net_line:
            self.ctx.add("medium", "PY-ENV-NET", self.net_line,
                         "reads environment variables and makes network calls in this file (review for credential exfiltration)")
        if self.decode_line and self.exec_line:
            self.ctx.add("high", "PY-OBFUSCATED-EXEC", self.decode_line,
                         "decodes data and also executes code in this file")


def audit_python(ctx):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tree = ast.parse(ctx.text, filename=ctx.rel)
    except (SyntaxError, ValueError, RecursionError, MemoryError) as exc:
        line = getattr(exc, "lineno", 0) or 0
        ctx.add("medium", "PY-UNPARSEABLE", line,
                f"cannot be parsed ({type(exc).__name__}); cannot be reviewed statically")
        return
    aud = PyAuditor(ctx, build_aliases(tree))
    aud.visit(tree)
    aud.finish()


def scan_unicode(ctx):
    for lineno, line in enumerate(ctx.lines, 1):
        for index, ch in enumerate(line):
            cp = ord(ch)
            if cp == 0xFEFF and lineno == 1 and index == 0:
                continue  # byte-order mark at file start is harmless
            if cp in BIDI_CONTROLS:
                rule, sev, msg = "UNICODE-BIDI", "high", "bidirectional control character changes how text displays"
            elif 0xE0000 <= cp <= 0xE007F:
                rule, sev, msg = "UNICODE-TAG", "high", "invisible tag character (ASCII smuggling)"
            elif unicodedata.category(ch) == "Cf" and cp not in (0x200C, 0x200D):
                rule, sev, msg = "UNICODE-HIDDEN", "medium", "invisible format character"
            else:
                continue
            ctx.add(sev, rule, lineno, f"{msg} U+{cp:04X}")
            break  # one finding per line is enough


# Rules that are about what an agent is told to do (prose) versus what code does.
# Instruction-style rules only fire on Markdown prose, never inside fenced code blocks.
PROSE_ONLY_RULES = frozenset({"INJECT-CONCEAL", "PREAUTH-INJECT"})
# Code-behaviour rules, when seen in Markdown, only fire inside fenced code blocks,
# so a sentence in documentation that names a process or path is not treated as code.
CODE_ONLY_IN_MD_RULES = frozenset({"HOME-CRED-PATH", "JS-DYNAMIC-EXEC"})
# Path and config rules skip matches on comment-only lines in source files.
COMMENT_SKIP_RULES = frozenset({"HOME-CRED-PATH", "SENSITIVE-PATH", "CONFIG-TAMPER"})


def fence_lines(lines):
    """1-based line numbers that sit inside (or on the delimiters of) a fenced block."""
    inside, fenced = False, set()
    for i, line in enumerate(lines, 1):
        if re.match(r"^\s*```", line):
            inside = not inside
            fenced.add(i)
        elif inside:
            fenced.add(i)
    return fenced


def is_comment_line(line, kind):
    s = line.lstrip()
    if kind == "py" or kind == "shell":
        return s.startswith("#")
    if kind == "js":
        return s.startswith("//") or s.startswith("/*") or s.startswith("*")
    return False


def scan_text_rules(ctx, kind):
    fenced = fence_lines(ctx.lines) if kind == "md" else None
    for rule, sev, rx, msg, kinds in TEXT_RULES:
        if kind not in kinds:
            continue
        for m in rx.finditer(ctx.text):
            line = ctx.line_of(m.start())
            if kind == "md":
                if rule in PROSE_ONLY_RULES and line in fenced:
                    continue
                if rule in CODE_ONLY_IN_MD_RULES and line not in fenced:
                    continue
            elif rule in COMMENT_SKIP_RULES and 0 < line <= len(ctx.lines):
                if is_comment_line(ctx.lines[line - 1], kind):
                    continue
            ctx.add(sev, rule, line, msg)


def scan_requirements(ctx):
    for i, raw in enumerate(ctx.lines, 1):
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith(("--index-url", "--extra-index-url", "-i ", "--find-links", "-f ")):
            ctx.add("medium", "DEP-INDEX-OVERRIDE", i, "changes the package index or find-links source")
            continue
        if line.startswith("-"):
            continue
        if re.search(r"(git\+|https?://|file:|@\s*\S+://)", line):
            ctx.add("medium", "DEP-URL", i, "installs from a URL or VCS location")
        elif "==" not in line:
            ctx.add("low", "DEP-UNPINNED", i, "dependency is not pinned to an exact version")


def scan_markdown_code(ctx):
    """Run the Python AST audit and JS text rules on fenced code blocks inside Markdown.

    Skill payloads live in fenced blocks in SKILL.md, so without this the Python rules never see them.
    Each block is analysed alone with padded text so reported line numbers match the file.
    """
    lines = ctx.lines
    i = 0
    while i < len(lines):
        m = re.match(r"^\s*```+\s*([A-Za-z0-9_+.-]*)", lines[i])
        if not m:
            i += 1
            continue
        lang = m.group(1).lower()
        j = i + 1
        while j < len(lines) and not re.match(r"^\s*```", lines[j]):
            j += 1
        body = "\n".join(lines[i + 1:j])
        text = "\n" * (i + 1) + body
        if lang in ("python", "py", "python3", ""):
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    ast.parse(body)
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                pass  # pseudo-code or template: skip rather than report unparseable docs
            else:
                audit_python(FileCtx(ctx.rel, text, ctx.sink))
        elif lang in ("js", "javascript", "node", "ts", "typescript"):
            scan_text_rules(FileCtx(ctx.rel, text, ctx.sink), "js")
        i = j + 1


def check_skill_md(ctx):
    m = re.match(r"\A---\r?\n(.*?)\r?\n---", ctx.text, re.S)
    fm = m.group(1) if m else ""
    if not re.search(r"^name:\s*\S", fm, re.M) or not re.search(r"^description:\s*\S", fm, re.M):
        ctx.add("low", "SKILL-FRONTMATTER", 1, "SKILL.md lacks name/description frontmatter")


def classify(lower, text):
    if lower.endswith((".py", ".pyw")):
        return "py"
    if lower.endswith((".md", ".markdown", ".txt", ".rst")):
        return "md"
    if lower.endswith((".sh", ".bash", ".zsh")):
        return "shell"
    if lower.endswith((".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx")):
        return "js"
    first = text[:200].split("\n")[0] if text else ""
    if first.startswith("#!"):
        if "python" in first:
            return "py"
        if re.search(r"\b(ba|z|da)?sh\b|bash", first):
            return "shell"
        if "node" in first:
            return "js"
    return "other"


def scan_file(full, rel, sink):
    lower = full.name.lower()
    base = FileCtx(rel, "", sink)  # name- and metadata-level findings

    if lower.endswith(".pth"):
        base.add("high", "PY-PTH", 0, "'.pth' files run code at every Python startup")
    if lower in ("sitecustomize.py", "usercustomize.py"):
        base.add("high", "PY-AUTORUN", 0, f"{lower} is imported automatically at interpreter startup")
    if lower.endswith((".pyc", ".pyo")):
        base.add("medium", "PY-BYTECODE", 0, "compiled bytecode cannot be reviewed")
    if lower in SECRET_FILE_NAMES or lower.startswith(".env") or lower.endswith((".pem", ".key", ".p12", ".pfx")):
        base.add("medium", "SECRET-FILE", 0, "credential-like file shipped inside the skill")
    if lower.startswith(".") and lower not in SAFE_DOTFILES and not lower.startswith(".env"):
        base.add("low", "HIDDEN-FILE", 0, "hidden file")

    try:
        size = full.stat().st_size
        with full.open("rb") as fh:
            head = fh.read(4096)
    except OSError as exc:
        base.add("low", "UNREADABLE", 0, f"could not read file ({type(exc).__name__})")
        return
    if any(head.startswith(m) for m in BINARY_MAGIC):
        base.add("medium", "BINARY-EXECUTABLE", 0, "native executable or library bundled; cannot be reviewed as source")
        return
    if size > MAX_TEXT_BYTES:
        base.add("info", "SCAN-SKIPPED", 0, f"{size} bytes exceeds the text scan limit")
        return
    data = full.read_bytes()
    if b"\x00" in data[:8192]:
        base.add("low", "BINARY-DATA", 0, "binary data file (not text-scanned)")
        return

    text = data.decode("utf-8", errors="replace")
    ctx = FileCtx(rel, text, sink)
    kind = classify(lower, text)
    if kind == "other" and os.access(full, os.X_OK):
        ctx.add("low", "EXEC-BIT", 0, "executable file of unknown type")
    if lower == "skill.md":
        check_skill_md(ctx)
    if kind == "md":
        scan_markdown_code(ctx)
    scan_unicode(ctx)
    scan_text_rules(ctx, kind)
    if kind == "py":
        audit_python(ctx)
    if re.fullmatch(r"requirements[\w.-]*\.txt", lower):
        scan_requirements(ctx)


def check_symlink(full, rel, root, sink):
    ctx = FileCtx(rel, "", sink)
    try:
        target = os.path.realpath(full)
    except OSError:
        target = ""
    root_s = str(root)
    if target == root_s or target.startswith(root_s + os.sep):
        ctx.add("low", "SYMLINK", 0, "symbolic link inside the skill (not followed)")
    else:
        ctx.add("high", "SYMLINK-ESCAPE", 0, "symbolic link points outside the skill folder (not followed)")


def audit_skill(root: Path, sink: list) -> int:
    """Walk one skill folder, appending findings to sink. Returns number of files seen."""
    root = root.resolve()
    scanned = 0
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        here = Path(dirpath)
        for name in sorted(dirnames + filenames):
            full = here / name
            rel = full.relative_to(root).as_posix()
            if full.is_symlink():
                check_symlink(full, rel, root, sink)
                continue
            if name in dirnames or not full.is_file():
                continue
            scanned += 1
            if scanned > MAX_FILES_PER_SKILL:
                sink.append(make_finding("info", "SCAN-LIMIT", rel, 0,
                                         f"stopped after {MAX_FILES_PER_SKILL} files"))
                return scanned
            scan_file(full, rel, sink)
    return scanned


# ---------------------------------------------------------------- archives

def is_archive(path: Path) -> bool:
    return path.name.lower().endswith(ARCHIVE_SUFFIXES)


def member_target(dest: Path, member: str):
    """Return a safe destination path for an archive member, or None if it escapes dest."""
    norm = member.replace("\\", "/")
    if not norm or norm.startswith("/") or re.match(r"^[A-Za-z]:", norm) or ".." in norm.split("/"):
        return None
    target = dest / norm
    root = dest.resolve()
    try:
        resolved = target.resolve()
    except OSError:
        return None
    if resolved != root and root not in resolved.parents:
        return None
    return target


def extract_archive(path: Path, dest: Path, sink: list) -> None:
    """Extract without trusting the archive: no links, no escapes, no devices, size-capped."""
    total = 0

    def bump(size):
        nonlocal total
        total += size
        if total > MAX_ARCHIVE_BYTES:
            raise ValueError("archive expands beyond the size limit")

    def refuse(member, why):
        sink.append(make_finding("high", "ARCHIVE-UNSAFE", member, 0, f"archive member not extracted: {why}"))

    if path.name.lower().endswith(".zip"):
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                mode = (info.external_attr >> 16) & 0xFFFF
                target = member_target(dest, info.filename)
                if stat.S_ISLNK(mode):
                    refuse(info.filename, "symbolic link")
                elif target is None:
                    refuse(info.filename, "path escapes the archive root")
                elif info.is_dir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    bump(info.file_size)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with zf.open(info) as src, open(target, "wb") as dst:
                        shutil.copyfileobj(src, dst)
    else:
        with tarfile.open(path, "r:*") as tf:
            for m in tf.getmembers():
                target = member_target(dest, m.name)
                if m.issym() or m.islnk():
                    refuse(m.name, "link")
                elif not (m.isfile() or m.isdir()):
                    refuse(m.name, "special file")
                elif target is None:
                    refuse(m.name, "path escapes the archive root")
                elif m.isdir():
                    target.mkdir(parents=True, exist_ok=True)
                else:
                    src = tf.extractfile(m)
                    if src is None:
                        continue
                    bump(m.size)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    with src, open(target, "wb") as dst:
                        shutil.copyfileobj(src, dst)


def discover(root: Path) -> list:
    """A folder with SKILL.md is one skill; otherwise each child folder with SKILL.md is one."""
    if (root / "SKILL.md").is_file():
        return [root]
    children = sorted(p for p in root.iterdir()
                      if p.is_dir() and not p.is_symlink() and (p / "SKILL.md").is_file())
    return children or [root]


# ---------------------------------------------------------------- reporting

def render_markdown(report):
    out = [f"# Skill audit: {report['target']}", "", f"Generated {report['generated']}", ""]
    out += ["| Skill | Files | Critical | High | Medium | Low | Worst |",
            "|---|---:|---:|---:|---:|---:|---|"]
    for s in report["skills"]:
        c = s["summary"]
        out.append(f"| {s['skill']} | {s['files_scanned']} | {c['critical']} | {c['high']} | "
                   f"{c['medium']} | {c['low']} | {s['max_severity'] or 'clean'} |")
    out.append("")
    if report["archive_findings"]:
        out += ["## Archive extraction", ""]
        for f in report["archive_findings"]:
            out.append(f"- **{f['severity'].upper()}** `{f['rule']}` {f['file']}: {f['message']}")
        out.append("")
    for s in report["skills"]:
        out += [f"## {s['skill']}", ""]
        if not s["findings"]:
            out += ["No findings.", ""]
            continue
        for f in sorted(s["findings"], key=lambda x: -SEVERITIES.index(x["severity"])):
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            snippet = f["snippet"].replace("`", "'")
            snip_md = f" -- `{snippet}`" if snippet else ""
            out.append(f"- **{f['severity'].upper()}** `{f['rule']}` {loc}: {f['message']}{snip_md}")
        out.append("")
    return "\n".join(out)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Static security audit for agent skill folders and archives.")
    ap.add_argument("target", help="skill folder, folder of skills, or archive")
    ap.add_argument("--out", help="write report.json and report.md to this directory")
    ap.add_argument("--fail-on", choices=SEVERITIES[1:], default="high",
                    help="exit 1 if any finding is at or above this level (default: high)")
    ap.add_argument("--quiet", action="store_true", help="suppress the console summary")
    args = ap.parse_args(argv)

    target = Path(args.target).expanduser()
    if not target.exists():
        print(f"error: {target} does not exist", file=sys.stderr)
        return 2

    archive_findings = []
    skills = []
    with tempfile.TemporaryDirectory(prefix="skill-audit-") as tmp:
        if target.is_file():
            if not is_archive(target):
                print(f"error: {target.name} is not a folder or a supported archive", file=sys.stderr)
                return 2
            base_label = target.name
            base = Path(tmp) / "extracted"
            base.mkdir()
            try:
                extract_archive(target, base, archive_findings)
            except (OSError, zipfile.BadZipFile, tarfile.TarError, ValueError) as exc:
                archive_findings.append(make_finding("high", "ARCHIVE-READ-ERROR", target.name, 0,
                                                     f"archive could not be fully extracted: {exc}"))
            top = base
            entries = list(base.iterdir())
            if not (base / "SKILL.md").exists() and len(entries) == 1 and entries[0].is_dir():
                top = entries[0]
        else:
            base_label = target.resolve().name
            top = target.resolve()

        for sr in discover(top):
            sink = []
            scanned = audit_skill(sr, sink)
            name = sr.name if sr != top else base_label
            skills.append({
                "skill": name,
                "files_scanned": scanned,
                "findings": sink,
                "summary": summarize(sink),
                "max_severity": worst(sink),
            })

    everything = archive_findings + [f for s in skills for f in s["findings"]]
    report = {
        "target": str(target),
        "generated": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "archive_findings": archive_findings,
        "skills": skills,
        "summary": summarize(everything),
    }

    if args.out:
        outdir = Path(args.out)
        outdir.mkdir(parents=True, exist_ok=True)
        (outdir / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        (outdir / "report.md").write_text(render_markdown(report), encoding="utf-8")

    if not args.quiet:
        for s in skills:
            c = s["summary"]
            print(f"{s['skill']}: files={s['files_scanned']} critical={c['critical']} high={c['high']} "
                  f"medium={c['medium']} low={c['low']} worst={s['max_severity'] or 'clean'}")
        for f in everything:
            if at_least(f["severity"], "medium"):
                loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
                print(f"  [{f['severity'].upper()}] {f['rule']} {loc}: {f['message']}")

    failed = any(at_least(f["severity"], args.fail_on) for f in everything)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
