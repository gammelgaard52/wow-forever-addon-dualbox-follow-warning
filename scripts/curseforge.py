"""Helpers for CurseForge's author catalog and upload API."""
import json
import re
import urllib.request
import uuid

from addon import VERSION_RE

BASE = "https://wow.curseforge.com/api"
REPOSITORY = "gammelgaard52/wow-forever-addon-dualbox-follow-warning"
REPOSITORY_URL = f"https://github.com/{REPOSITORY}"
TAG_RE = "v" + VERSION_RE
RELEASE_TYPES = ("alpha", "beta", "release")
CATALOG_SETTINGS = ("CURSEFORGE_API_TOKEN", "CURSEFORGE_GAME_VERSION_ID",
                    "CURSEFORGE_GAME_VERSION_NAME", "CURSEFORGE_GAME_VERSION_TYPE_ID")


def release_notes(changelog, tag, previous_tag=None):
    """Render one version's notes with source, comparison and release-history links."""
    if not re.fullmatch(TAG_RE, tag):
        raise ValueError("Tag must be vX.Y.Z")
    if previous_tag is not None:
        if (not re.fullmatch(TAG_RE, previous_tag)
                or tuple(map(int, previous_tag[1:].split("."))) >= tuple(map(int, tag[1:].split(".")))):
            raise ValueError("Previous tag must be an earlier version vX.Y.Z")
    sections = re.findall(
        r"(?ms)^##[ \t]+" + re.escape(tag[1:]) + r"[ \t]*\r?\n(.*?)(?=^##[ \t]|\Z)",
        changelog,
    )
    if len(sections) != 1 or not sections[0].strip():
        raise ValueError("Changelog must contain exactly one nonempty section for " + tag)
    full = (f"{REPOSITORY_URL}/compare/{previous_tag}...{tag}" if previous_tag
            else f"{REPOSITORY_URL}/blob/{tag}/CHANGELOG.md")
    return (f"## [{tag[1:]}]({REPOSITORY_URL}/tree/{tag})\n\n"
            f"[Full Changelog]({full})\n\n"
            f"[Previous Releases]({REPOSITORY_URL}/releases)\n\n"
            + sections[0].strip())


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise ValueError("API redirected; verify the official endpoint before retrying")


def api(path, token, body=None, content_type=None):
    headers = {"X-Api-Token": token, "Accept": "application/json"}
    if content_type:
        headers["Content-Type"] = content_type
    request = urllib.request.Request(BASE + path, data=body, headers=headers)
    # Never forward a token through redirects or print response bodies on error.
    with urllib.request.build_opener(NoRedirect()).open(request, timeout=60) as response:
        return json.load(response)


def positive_id(value):
    if not re.fullmatch(r"[1-9][0-9]*", str(value)):
        raise ValueError("Project and version identifiers must be positive integers")
    return int(value)


def check_version(versions, name):
    if not name or not isinstance(versions, list) or any(not isinstance(row, dict) for row in versions):
        raise ValueError("Expected a version name and a game-version catalog")
    matching = [row for row in versions if row.get("name") == name]
    if len(matching) != 1:
        raise ValueError("Game version name is missing or ambiguous in the live catalog")
    row = matching[0]
    return {
        "CURSEFORGE_GAME_VERSION_ID": positive_id(row.get("id", "")),
        "CURSEFORGE_GAME_VERSION_NAME": name,
        "CURSEFORGE_GAME_VERSION_TYPE_ID": positive_id(row.get("gameVersionTypeID", "")),
    }


def require_settings(environ, names):
    missing = [name for name in names if not environ.get(name, "").strip()]
    if missing:
        raise ValueError("Configure GitHub Actions settings: " + ", ".join(missing))


def upload_metadata(versions, version_id, version_name, type_id, name, tag, release_type, changelog):
    version_id, type_id = positive_id(version_id), positive_id(type_id)
    if not isinstance(versions, list) or any(not isinstance(row, dict) for row in versions):
        raise ValueError("Unexpected game-version API response")
    matching = [row for row in versions if row.get("id") == version_id]
    if len(matching) != 1:
        raise ValueError("Configured game version does not exist uniquely in the live catalog")
    row = matching[0]
    if row.get("name") != version_name or row.get("gameVersionTypeID") != type_id:
        raise ValueError("Game version name/type mismatch; verify Forever identifiers")
    if not re.fullmatch(TAG_RE, tag):
        raise ValueError("Tag must be vX.Y.Z")
    if release_type not in RELEASE_TYPES:
        raise ValueError("Invalid release type")
    if not changelog.strip():
        raise ValueError("Changelog must not be empty")
    return {
        "changelog": changelog,
        "changelogType": "markdown",
        "displayName": f"{name}-{tag}",
        "gameVersions": [version_id],
        "releaseType": release_type,
        "isMarkedForManualRelease": False,
    }


def multipart(metadata, filename, data):
    if not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_-]*-" + VERSION_RE + r"\.zip", filename):
        raise ValueError("Expected the versioned addon ZIP filename")
    boundary = "addon-" + uuid.uuid4().hex
    header = (
        "--" + boundary + '\r\nContent-Disposition: form-data; name="metadata"\r\n'
        "Content-Type: application/json\r\n\r\n" + json.dumps(metadata) +
        "\r\n--" + boundary + '\r\nContent-Disposition: form-data; name="file"; '
        f'filename="{filename}"\r\nContent-Type: application/zip\r\n\r\n'
    ).encode("utf-8")
    return header + data + ("\r\n--" + boundary + "--\r\n").encode(), (
        "multipart/form-data; boundary=" + boundary
    )
