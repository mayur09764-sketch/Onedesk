from urllib.parse import urljoin
from xml.sax.saxutils import escape

from flask import Blueprint, Response, current_app, render_template, request

from .navigation import (
    get_translations,
    navigation_context,
    public_sitemap_paths,
)

pages_bp = Blueprint("pages", __name__)


@pages_bp.app_context_processor
def shared_navigation():
    return navigation_context(request.path)


@pages_bp.get("/")
def home():
    translations = get_translations("hi")
    return render_template(
        "site_home.html",
        page_title=translations["home.title"],
        page_description=translations["home.description"],
    )


@pages_bp.get("/modules")
def modules():
    translations = get_translations("hi")
    return render_template(
        "modules.html",
        page_title=translations["modules.title"],
        page_description=translations["modules.description"],
    )


@pages_bp.get("/sitemap.xml")
def sitemap():
    base_url = current_app.config["APP_BASE_URL"].rstrip("/") + "/"
    entries = "".join(
        f"<url><loc>{escape(urljoin(base_url, path.lstrip('/')))}</loc></url>"
        for path in public_sitemap_paths()
    )
    return Response(
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
        f"{entries}</urlset>",
        mimetype="application/xml",
    )


@pages_bp.get("/robots.txt")
def robots():
    base_url = current_app.config["APP_BASE_URL"].rstrip("/")
    return Response(
        "User-agent: *\n"
        "Disallow: /auth/\n"
        "Disallow: /account/\n"
        "Disallow: /admin/\n"
        f"Sitemap: {base_url}/sitemap.xml\n",
        mimetype="text/plain",
    )


@pages_bp.get("/rti")
def rti_generator():
    return render_template("rti/generator.html")


@pages_bp.get("/rti/authorities")
def rti_authorities():
    return render_template("rti/authorities.html")


@pages_bp.get("/rti/guide")
def rti_guide():
    return render_template("rti/guide.html")
