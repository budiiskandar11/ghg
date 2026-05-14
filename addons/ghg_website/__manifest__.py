{
    "name": "GHG Website",
    "summary": "Halaman website GHG (materi konsep inventarisasi karbon).",
    "version": "19.0.1.0.7",
    "category": "Sustainability",
    "author": "project_ghg",
    "license": "LGPL-3",
    "depends": ["website", "ghg_base"],
    "data": [
        "data/ghg_carbon_concepts_page.xml",
        "data/ghg_public_footprint_page.xml",
        "data/ghg_website_menu.xml",
    ],
    "assets": {
        "web.assets_frontend": [
            "ghg_website/static/src/scss/carbon_concepts_page.scss",
            "ghg_website/static/src/scss/public_carbon_dashboard.scss",
            "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css",
            "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js",
            "ghg_website/static/src/js/public_carbon_map.js",
        ],
    },
    "installable": True,
    "application": False,
}
