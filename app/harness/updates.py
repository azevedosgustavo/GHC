"""Check official GitHub releases and download, never execute, their installer."""
import json
import os
import re
import tempfile
import urllib.error
import urllib.parse
import urllib.request

from . import __version__
from .uiTranslations import t

API = "https://api.github.com/repos/azevedosgustavo/GHC/releases/latest"
LICENSE_FILE = "License.md"
LICENSE_API = "https://api.github.com/repos/azevedosgustavo/GHC/contents/" + LICENSE_FILE
MAX_RELEASE_BYTES = 2 * 1024 * 1024
MAX_LICENSE_METADATA_BYTES = 128 * 1024
MAX_SETUP_BYTES = 500 * 1024 * 1024


def version(value):
    match = re.fullmatch(r"v?(\d+)\.(\d+)\.(\d+)", value)
    if not match:
        raise ValueError(t("updates.error_version_unrecognized", value=value))
    return tuple(int(part) for part in match.groups())


def _latest_release():
    request = urllib.request.Request(API, headers={"User-Agent": "GHC-updater",
                                                   "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read(MAX_RELEASE_BYTES + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise RuntimeError(t("updates.error_release_not_found")) from e
        raise
    if len(data) > MAX_RELEASE_BYTES:
        raise ValueError(t("updates.error_release_size"))
    release = json.loads(data.decode("utf-8"))
    if not isinstance(release, dict) or not isinstance(release.get("tag_name"), str):
        raise ValueError(t("updates.error_release_invalid"))
    version(release["tag_name"])
    return release


def latest_release_version():
    return _latest_release()["tag_name"]


def license_document_url():
    request = urllib.request.Request(LICENSE_API, headers={"User-Agent": "GHC",
                                                          "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            data = response.read(MAX_LICENSE_METADATA_BYTES + 1)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise
    if len(data) > MAX_LICENSE_METADATA_BYTES:
        raise ValueError(t("updates.error_license_size"))
    document = json.loads(data.decode("utf-8"))
    if not isinstance(document, dict) or document.get("path") != LICENSE_FILE:
        raise ValueError(t("updates.error_license_invalid"))
    if document.get("type") != "file":
        return None
    size = document.get("size")
    if not isinstance(size, int) or size < 0:
        raise ValueError(t("updates.error_license_len_invalid"))
    if size == 0:
        return None
    url = document.get("html_url")
    parsed = urllib.parse.urlsplit(url) if isinstance(url, str) else None
    if (parsed is None or parsed.scheme != "https" or parsed.netloc != "github.com" or
            not parsed.path.startswith("/azevedosgustavo/GHC/blob/") or
            not parsed.path.endswith("/" + LICENSE_FILE) or parsed.query or parsed.fragment):
        raise ValueError(t("updates.error_license_url_invalid"))
    return url


def check_latest():
    release = _latest_release()
    tag = release["tag_name"]
    if version(tag) <= version(__version__):
        return None
    assets = release.get("assets")
    if not isinstance(assets, list):
        raise ValueError(t("updates.error_release_assets_invalid"))
    expected = "https://github.com/azevedosgustavo/GHC/releases/download/%s/GHC-Setup.exe" % tag
    for asset in assets:
        if (isinstance(asset, dict) and asset.get("name") == "GHC-Setup.exe" and
                asset.get("browser_download_url") == expected):
            return {"version": tag, "url": expected}
    raise ValueError(t("updates.error_release_no_setup", tag=tag))


def _allowed_download_url(url):
    try:
        p = urllib.parse.urlsplit(url)
        return (p.scheme == "https" and p.hostname in ("github.com", "release-assets.githubusercontent.com",
                "objects.githubusercontent.com") and p.username is None and p.password is None and
                p.port in (None, 443))
    except ValueError:
        return False


class _DownloadRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not _allowed_download_url(newurl):
            raise ValueError(t("updates.error_redirect_blocked", url=newurl))
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def download_setup(url, destination):
    parsed = urllib.parse.urlsplit(url)
    if (not _allowed_download_url(url) or parsed.hostname != "github.com" or parsed.query or parsed.fragment or
            not re.fullmatch(r"/azevedosgustavo/GHC/releases/download/v?\d+\.\d+\.\d+/GHC-Setup\.exe",
                             parsed.path)):
        raise ValueError(t("updates.error_installer_url_invalid"))
    if not os.path.isabs(destination):
        raise ValueError(t("updates.error_installer_dest_relative"))
    fd, temporary = tempfile.mkstemp(prefix=".ghc-download-", suffix=".tmp",
                                      dir=os.path.dirname(destination))
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "GHC-updater"})
        with os.fdopen(fd, "wb") as target:
            fd = None
            with urllib.request.build_opener(_DownloadRedirect()).open(request, timeout=60) as response:
                length = response.headers.get("Content-Length")
                if length is not None:
                    try:
                        expected_size = int(length)
                    except ValueError as e:
                        raise ValueError(t("updates.error_installer_size_invalid")) from e
                    if expected_size <= 0 or expected_size > MAX_SETUP_BYTES:
                        raise ValueError(t("updates.error_installer_size_limit"))
                else:
                    expected_size = None
                total = 0
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    total += len(chunk)
                    if total > MAX_SETUP_BYTES:
                        raise ValueError(t("updates.error_installer_too_large"))
                    target.write(chunk)
                if total == 0:
                    raise ValueError(t("updates.error_installer_empty"))
                if expected_size is not None and total != expected_size:
                    raise ValueError(t("updates.error_installer_incomplete"))
        os.replace(temporary, destination)
    except Exception as e:
        if fd is not None:
            os.close(fd)
        try:
            os.remove(temporary)
        except OSError as cleanup:
            raise OSError(t("updates.error_cleanup_failed", error=e, path=temporary, cleanup=cleanup)) from e
        raise
