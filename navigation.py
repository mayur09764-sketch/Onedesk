import json
from functools import lru_cache
from pathlib import Path


_NAV_FILE = Path(__file__).with_name("nav.json")
_I18N_DIR = Path(__file__).with_name("static") / "i18n"


@lru_cache(maxsize=1)
def get_navigation():
    with _NAV_FILE.open(encoding="utf-8") as file:
        return json.load(file)


@lru_cache(maxsize=2)
def get_translations(language):
    if language not in {"hi", "en"}:
        language = "hi"
    with (_I18N_DIR / f"{language}.json").open(encoding="utf-8") as file:
        return json.load(file)


def module_for_path(path):
    modules = get_navigation()["modules"]
    matches = [
        module
        for module in modules
        if module.get("available")
        and module.get("path")
        and (
            path == module.get("match_prefix", module["path"])
            or path.startswith(module.get("match_prefix", module["path"]) + "/")
        )
    ]
    return max(matches, key=lambda module: len(module["path"]), default=None)


def navigation_context(path):
    navigation = get_navigation()
    modules = {module["id"]: module for module in navigation["modules"]}
    groups = []
    for group in navigation["groups"]:
        items = []
        for reference in group["items"]:
            module = modules[reference["module"]]
            page = next(
                (
                    candidate
                    for candidate in module["pages"]
                    if candidate["id"] == reference.get("page", "home")
                ),
                None,
            )
            items.append(
                {
                    **module,
                    "link_path": page["path"] if page else module.get("path"),
                    "link_title_key": (
                        page["title_key"] if page else module["title_key"]
                    ),
                }
            )
        groups.append({**group, "items": items})

    active_module = module_for_path(path)
    active_page = None
    if active_module:
        active_page = next(
            (page for page in active_module["pages"] if page["path"] == path),
            None,
        )
        if active_page is None and active_module["pages"]:
            active_page = active_module["pages"][0]

    return {
        "navigation": navigation,
        "navigation_groups": groups,
        "navigation_modules": navigation["modules"],
        "active_module": active_module,
        "active_page": active_page,
        "ui_hi": get_translations("hi"),
    }


def public_sitemap_paths():
    paths = ["/", "/modules"]
    for module in get_navigation()["modules"]:
        if not module.get("available") or module.get("noindex"):
            continue
        for page in module["pages"]:
            if page.get("sitemap", True) and not page["path"].startswith(
                ("/auth", "/account", "/admin")
            ):
                paths.append(page["path"])
    return list(dict.fromkeys(paths))
