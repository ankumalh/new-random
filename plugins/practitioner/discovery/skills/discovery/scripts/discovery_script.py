import json
import sys
from urllib.parse import urlparse


TARGET_SOLUTIONS = {
    "aemassets",
    "aemassetsultimate",
    "aemsites",
    "aemformsenrollment",
}


def _normalize_repo_id(repo_id):
    repo_id = str(repo_id or "").strip().rstrip("/")
    if repo_id and "://" not in repo_id:
        repo_id = f"https://{repo_id}"
    return repo_id


def _author_host(repo_id):
    parsed = urlparse(repo_id)
    if parsed.netloc:
        return parsed.netloc
    return repo_id.removeprefix("https://").removeprefix("http://").rstrip("/")


def _repo_info(primary_resource):
    repo_id = _normalize_repo_id(primary_resource.get("repo:repositoryId", ""))
    author_host = _author_host(repo_id)

    title = (
        primary_resource.get("dc:title", {})
        .get("rdf:_1", {})
        .get("@value", "")
    )

    return {
        "id": repo_id,
        "title": title or author_host,
        "authorHost": author_host,
    }


def _discover_repositories(ims_org_id):
    ims_org_id = str(ims_org_id or "").strip()
    if not ims_org_id:
        return {"error": "ims_org_id argument is required", "status": None}

    resp = api_request(service="aem_discovery", path="/repositories", method="GET")
    res = json.loads(resp) if isinstance(resp, str) else resp

    if not res.get("executed") or res.get("status_code") != 200:
        return {
            "error": res.get("error"),
            "status": res.get("status_code"),
        }

    primary_repos = []
    secondary_repos = []

    for child in res.get("body", {}).get("children", []):
        primary_resource = child.get("_embedded", {}).get(
            "http://ns.adobe.com/adobecloud/rel/primary",
            {},
        )
        if not primary_resource:
            continue

        owner_id = primary_resource.get("repo:owner", {}).get("id", "")
        if owner_id != ims_org_id:
            continue

        if primary_resource.get("aem:tier") != "author":
            continue

        repo = _repo_info(primary_resource)
        is_aem_cloud = primary_resource.get("aem:serviceCode") == "dma_aem_cloud"
        has_target_solution = bool(
            set(primary_resource.get("aem:solutions", [])) & TARGET_SOLUTIONS
        )

        if is_aem_cloud and has_target_solution:
            primary_repos.append(repo)
        else:
            secondary_repos.append(repo)

    return primary_repos or secondary_repos


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    ims_org_id = argv[0] if argv else ""
    result = _discover_repositories(ims_org_id)
    print(json.dumps(result))
    if isinstance(result, dict) and result.get("error") == "ims_org_id argument is required":
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
