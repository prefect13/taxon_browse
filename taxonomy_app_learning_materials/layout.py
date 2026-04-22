"""
Dash Frontend Layout

This module defines the UI structure of the web application.

Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import traceback

import dash
import dash_cytoscape as cyto
from dash import dcc, html

# Load advanced hierarchical layouts like dagre for DAG-based evolutionary networks
cyto.load_extra_layouts()

# Ergonomic Theme Dictionary
THEME = {
    "bg": "#12161A",  # Dark muted slate
    "card_bg": "#1A2128",  # Slightly lighter dark slate
    "text_primary": "#D1D5DB",  # Soft off-white
    "text_secondary": "#808B96",  # Muted slate gray
    "accent_blue": "#45648A",  # Muted slate blue
    "accent_green": "#4A7A66",  # Muted forest green
    "accent_red": "#8A4A4A",  # Muted brick red
    "font_family": '"Inter", "Outfit", "Open Sans", sans-serif',
    "border_radius": "16px",
    "shadow": "0 8px 30px rgba(0, 0, 0, 0.4)",
    "glass_bg": "rgba(26, 33, 40, 0.85)",
    "glass_border": "1px solid rgba(255, 255, 255, 0.08)",
}

LINEAGE_STYLESHEET_BASE = [
    {
        "selector": "node",
        "style": {
            "content": "data(label)",
            "text-valign": "center",
            "text-halign": "center",
            "text-wrap": "wrap",
            "text-max-width": "180px",
            "font-size": "18px",
            "min-zoomed-font-size": "12px",
            "font-family": THEME["font_family"],
            "background-color": THEME["accent_blue"],
            "color": "#FFFFFF",
            "font-weight": "700",
            "text-outline-color": "#000000",
            "text-outline-width": "1.5px",
            "width": "label",
            "height": "label",
            "padding": "12px",
            "shape": "roundrectangle",
            "underlay-color": "#000000",
            "underlay-padding": "4px",
            "underlay-opacity": 0.3,
            "underlay-shape": "roundrectangle",
            "border-width": "2px",
            "border-color": "rgba(255,255,255,0.2)",
            "transition-property": "border-color, border-width, padding",
            "transition-duration": "0.3s",
        },
    },
    {
        "selector": "node[photo_url]",
        "style": {"background-image": "data(photo_url)", "background-fit": "cover"},
    },
    {
        "selector": "node:hover",
        "style": {
            "padding": "16px",
            "z-index": 9999,
            "border-color": THEME["accent_blue"],
            "border-width": "4px",
        },
    },
    {"selector": 'node[rank = "species"]', "style": {"background-color": "#3A775D"}},
    {"selector": 'node[rank = "genus"]', "style": {"background-color": "#355B8B"}},
    {"selector": 'node[rank = "family"]', "style": {"background-color": "#694F9A"}},
    {"selector": 'node[rank = "order"]', "style": {"background-color": "#9E4574"}},
    {"selector": 'node[rank = "class"]', "style": {"background-color": "#9C6E2A"}},
    {"selector": 'node[rank = "phylum"]', "style": {"background-color": "#8B7224"}},
    {"selector": 'node[rank = "kingdom"]', "style": {"background-color": "#9E3C3C"}},
    {
        "selector": 'node[rank = "superkingdom"]',
        "style": {"background-color": "#4A4C8A"},
    },
    {
        "selector": "edge",
        "style": {
            "curve-style": "unbundled-bezier",
            "target-arrow-shape": "triangle",
            "line-color": "rgba(255,255,255,0.15)",
            "target-arrow-color": "rgba(255,255,255,0.15)",
            "width": 2,
        },
    },
]

# Core dash app bootstrap
try:
    external_stylesheets = [
        "https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Outfit:wght@400;600;800&display=swap"
    ]
    app = dash.Dash(
        __name__,
        suppress_callback_exceptions=True,
        external_stylesheets=external_stylesheets,
    )
except Exception:
    print(f"Error initializing Dash App: {traceback.format_exc()}")

app.layout = html.Div(
    style={"backgroundColor": THEME["bg"], "minHeight": "100vh", "padding": "10px"},
    children=[
        dcc.Location(id="url", refresh=False),
        html.Div(
            [
                dcc.Link(
                    html.H1(
                        "Taxonomy Browser",
                        style={
                            "textAlign": "center",
                            "fontFamily": THEME["font_family"],
                            "color": THEME["text_primary"],
                            "padding": "20px",
                            "margin": "0",
                            "fontWeight": "800",
                        },
                    ),
                    href="/",
                    style={"textDecoration": "none"},
                ),
                html.Hr(
                    style={
                        "borderColor": "rgba(255,255,255,0.05)",
                        "borderBottom": "none",
                        "marginTop": "0",
                    }
                ),
            ]
        ),
        # State Container
        dcc.Store(id="search-results-store", storage_type="local"),
        html.Div(
            id="page-content",
            style={
                "margin": "20px auto",
                "maxWidth": "1200px",
                "fontFamily": THEME["font_family"],
            },
        ),
    ],
)


def search_layout():
    """Generates the primary search interface safely."""
    return html.Div(
        style={
            "background": THEME["glass_bg"],
            "backdropFilter": "blur(10px)",
            "borderRadius": THEME["border_radius"],
            "padding": "30px",
            "boxShadow": THEME["shadow"],
            "border": THEME["glass_border"],
        },
        children=[
            html.Div(
                [
                    dcc.Input(
                        id="input-keyword",
                        type="text",
                        placeholder="Search taxa...",
                        style={
                            "padding": "12px 16px",
                            "width": "40%",
                            "marginRight": "15px",
                            "boxSizing": "border-box",
                            "height": "44px",
                            "verticalAlign": "middle",
                            "borderRadius": "8px",
                            "border": THEME["glass_border"],
                            "backgroundColor": THEME["card_bg"],
                            "color": THEME["text_primary"],
                            "fontFamily": THEME["font_family"],
                            "fontSize": "16px",
                        },
                    ),
                    dcc.Dropdown(
                        id="dropdown-mode",
                        options=[
                            {"label": "Contains", "value": "contains"},
                            {"label": "Starts With", "value": "starts_with"},
                            {"label": "Ends With", "value": "ends_with"},
                        ],
                        value="contains",
                        clearable=False,
                        style={
                            "width": "180px",
                            "display": "inline-block",
                            "verticalAlign": "middle",
                            "marginRight": "15px",
                            "fontFamily": THEME["font_family"],
                        },
                    ),
                    dcc.Checklist(
                        id="accepted-only-checkbox",
                        options=[
                            {"label": " Accepted Scientific Names Only", "value": "yes"}
                        ],
                        value=[],
                        style={
                            "display": "inline-block",
                            "fontFamily": THEME["font_family"],
                            "color": THEME["text_primary"],
                            "marginRight": "15px",
                            "fontWeight": "600",
                        },
                    ),
                    html.Button(
                        "Search",
                        id="search-button",
                        n_clicks=0,
                        style={
                            "padding": "0 24px",
                            "height": "44px",
                            "backgroundColor": THEME["accent_blue"],
                            "color": "white",
                            "border": "none",
                            "borderRadius": "8px",
                            "cursor": "pointer",
                            "marginRight": "15px",
                            "fontFamily": THEME["font_family"],
                            "fontWeight": "600",
                        },
                    ),
                    dcc.Link(
                        html.Button(
                            "🗺️ View Search Network",
                            id="build-map-btn",
                            n_clicks=0,
                            style={
                                "padding": "0 24px",
                                "height": "44px",
                                "backgroundColor": THEME["accent_green"],
                                "color": "white",
                                "border": "none",
                                "borderRadius": "8px",
                                "cursor": "pointer",
                                "fontFamily": THEME["font_family"],
                                "fontWeight": "600",
                            },
                        ),
                        href="/network",
                        target="_blank",
                    ),
                ],
                style={
                    "display": "flex",
                    "alignItems": "center",
                    "marginBottom": "30px",
                },
            ),
            # Client-Side Dropdown Filters
            html.Div(
                id="filters-container",
                style={"display": "none"},
                children=[
                    html.Div(
                        [
                            html.Label(
                                "Filter Category:",
                                style={
                                    "fontSize": "14px",
                                    "fontWeight": "600",
                                    "marginRight": "10px",
                                    "color": THEME["text_primary"],
                                },
                            ),
                            dcc.Dropdown(
                                id="category-filter",
                                clearable=True,
                                placeholder="All",
                                style={
                                    "width": "220px",
                                    "marginRight": "30px",
                                    "fontFamily": THEME["font_family"],
                                },
                            ),
                        ],
                        style={"display": "inline-flex", "alignItems": "center"},
                    ),
                    html.Div(
                        [
                            html.Label(
                                "Filter Name Type:",
                                style={
                                    "fontSize": "14px",
                                    "fontWeight": "600",
                                    "marginRight": "10px",
                                    "color": THEME["text_primary"],
                                },
                            ),
                            dcc.Dropdown(
                                id="name-class-filter",
                                clearable=True,
                                placeholder="All",
                                style={
                                    "width": "220px",
                                    "fontFamily": THEME["font_family"],
                                },
                            ),
                        ],
                        style={"display": "inline-flex", "alignItems": "center"},
                    ),
                ],
            ),
            # Output container
            html.Div(
                id="results-container", style={"marginTop": "30px", "minHeight": "80vh"}
            ),
            # Attribution Footer
            html.Div(
                [
                    html.Hr(
                        style={
                            "borderColor": "rgba(255,255,255,0.05)",
                            "marginTop": "40px",
                            "borderBottom": "none",
                        }
                    ),
                    html.P(
                        "Data provided by NCBI Taxonomy and Wikipedia REST API. Code generation assisted by Antigravity (Google DeepMind).",
                        style={
                            "textAlign": "center",
                            "color": THEME["text_secondary"],
                            "fontSize": "13px",
                            "marginTop": "20px",
                        },
                    ),
                ]
            ),
        ],
    )


def network_layout():
    """Generates the isolated cytoscape search network view."""
    return html.Div(
        id="map-loading-container",
        style={
            "height": "100vh",
            "overflow": "hidden",
            "display": "flex",
            "flexDirection": "column",
        },
        children=[
            html.Div(
                [
                    html.H2(
                        "Evolutionary Lineage Relational Map",
                        style={
                            "textAlign": "center",
                            "fontFamily": THEME["font_family"],
                            "color": THEME["text_primary"],
                            "padding": "10px 0",
                            "margin": "0",
                            "fontWeight": "600",
                        },
                    ),
                    html.Hr(
                        style={
                            "borderColor": "rgba(255,255,255,0.05)",
                            "borderBottom": "none",
                            "margin": "0",
                        }
                    ),
                ],
                style={"flexShrink": "0"},
            ),
            dcc.Loading(
                id="loading-map",
                type="circle",
                parent_style={
                    "flexGrow": "1",
                    "position": "relative",
                    "display": "flex",
                    "flexDirection": "column",
                },
                children=html.Div(
                    id="macro-map-container",
                    style={
                        "display": "none",
                        "position": "relative",
                        "flexGrow": "1",
                        "height": "100%",
                    },
                    children=[
                        # Floating UI Controls Panel
                        html.Div(
                            [
                                html.H4(
                                    "Keyboard Controls",
                                    style={
                                        "margin": "0 0 10px 0",
                                        "fontSize": "14px",
                                        "color": THEME["text_primary"],
                                        "fontWeight": "600",
                                    },
                                ),
                                html.Div(
                                    [
                                        html.Button(
                                            "Reset View [R]",
                                            id="btn-reset",
                                            n_clicks=0,
                                            style={
                                                "width": "100%",
                                                "padding": "8px",
                                                "marginBottom": "5px",
                                                "backgroundColor": THEME["accent_blue"],
                                                "color": "white",
                                                "border": "none",
                                                "borderRadius": "6px",
                                                "cursor": "pointer",
                                                "fontFamily": THEME["font_family"],
                                                "fontSize": "12px",
                                                "fontWeight": "600",
                                            },
                                        ),
                                        html.Button(
                                            "Zoom In [+]",
                                            id="btn-zoom-in",
                                            n_clicks=0,
                                            style={
                                                "width": "48%",
                                                "padding": "8px",
                                                "marginBottom": "5px",
                                                "marginRight": "4%",
                                                "backgroundColor": THEME["card_bg"],
                                                "color": THEME["text_primary"],
                                                "border": THEME["glass_border"],
                                                "borderRadius": "6px",
                                                "cursor": "pointer",
                                                "fontFamily": THEME["font_family"],
                                                "fontSize": "12px",
                                                "fontWeight": "600",
                                            },
                                        ),
                                        html.Button(
                                            "Zoom Out [-]",
                                            id="btn-zoom-out",
                                            n_clicks=0,
                                            style={
                                                "width": "48%",
                                                "padding": "8px",
                                                "marginBottom": "5px",
                                                "backgroundColor": THEME["card_bg"],
                                                "color": THEME["text_primary"],
                                                "border": THEME["glass_border"],
                                                "borderRadius": "6px",
                                                "cursor": "pointer",
                                                "fontFamily": THEME["font_family"],
                                                "fontSize": "12px",
                                                "fontWeight": "600",
                                            },
                                        ),
                                        html.Button(
                                            "Cycle Layout [L]",
                                            id="btn-layout",
                                            n_clicks=0,
                                            style={
                                                "width": "100%",
                                                "padding": "8px",
                                                "backgroundColor": THEME[
                                                    "accent_green"
                                                ],
                                                "color": "white",
                                                "border": "none",
                                                "borderRadius": "6px",
                                                "cursor": "pointer",
                                                "fontFamily": THEME["font_family"],
                                                "fontSize": "12px",
                                                "fontWeight": "600",
                                            },
                                        ),
                                    ],
                                    style={"display": "flex", "flexWrap": "wrap"},
                                ),
                            ],
                            style={
                                "position": "absolute",
                                "bottom": "30px",
                                "left": "30px",
                                "zIndex": 1000,
                                "background": THEME["glass_bg"],
                                "backdropFilter": "blur(10px)",
                                "borderRadius": THEME["border_radius"],
                                "padding": "15px",
                                "boxShadow": THEME["shadow"],
                                "border": THEME["glass_border"],
                                "width": "200px",
                            },
                        ),
                        cyto.Cytoscape(
                            id="macro-cytoscape",
                            layout={
                                "name": "dagre",
                                "animate": True,
                                "padding": 40,
                                "nodeDimensionsIncludeLabels": True,
                                "spacingFactor": 1.25,
                                "fit": True,
                            },
                            style={
                                "width": "100vw",
                                "height": "100%",
                                "backgroundColor": THEME["bg"],
                                "border": "none",
                            },
                            minZoom=0.04,
                            maxZoom=3.0,
                            zoom=1,
                            elements=[],
                            stylesheet=[
                                {
                                    "selector": "node",
                                    "style": {
                                        "label": "data(label)",
                                        "text-valign": "center",
                                        "text-halign": "center",
                                        "text-wrap": "wrap",
                                        "text-max-width": "180px",
                                        "font-size": "18px",
                                        "min-zoomed-font-size": "12px",
                                        "font-family": THEME["font_family"],
                                        "background-color": THEME["accent_blue"],
                                        "color": "#FFFFFF",
                                        "font-weight": "700",
                                        "text-outline-color": "#000000",
                                        "text-outline-width": "1.5px",
                                        "width": "label",
                                        "height": "label",
                                        "padding": "12px",
                                        "shape": "roundrectangle",
                                        "underlay-color": "#000000",
                                        "underlay-padding": "4px",
                                        "underlay-opacity": 0.3,
                                        "underlay-shape": "roundrectangle",
                                        "border-width": "2px",
                                        "border-color": "rgba(255,255,255,0.2)",
                                        "transition-property": "border-color, border-width, padding",
                                        "transition-duration": "0.3s",
                                    },
                                },
                                {
                                    "selector": "node[photo_url]",
                                    "style": {
                                        "background-image": "data(photo_url)",
                                        "background-fit": "cover",
                                    },
                                },
                                {
                                    "selector": "node:hover",
                                    "style": {
                                        "padding": "16px",
                                        "z-index": 9999,
                                        "border-color": THEME["accent_blue"],
                                        "border-width": "4px",
                                    },
                                },
                                {
                                    "selector": 'node[rank = "species"]',
                                    "style": {"background-color": "#3A775D"},
                                },
                                {
                                    "selector": 'node[rank = "genus"]',
                                    "style": {"background-color": "#355B8B"},
                                },
                                {
                                    "selector": 'node[rank = "family"]',
                                    "style": {"background-color": "#694F9A"},
                                },
                                {
                                    "selector": 'node[rank = "order"]',
                                    "style": {"background-color": "#9E4574"},
                                },
                                {
                                    "selector": 'node[rank = "class"]',
                                    "style": {"background-color": "#9C6E2A"},
                                },
                                {
                                    "selector": 'node[rank = "phylum"]',
                                    "style": {"background-color": "#8B7224"},
                                },
                                {
                                    "selector": 'node[rank = "kingdom"]',
                                    "style": {"background-color": "#9E3C3C"},
                                },
                                {
                                    "selector": 'node[rank = "superkingdom"]',
                                    "style": {"background-color": "#4A4C8A"},
                                },
                                {
                                    "selector": 'node[is_target = "True"]',
                                    "style": {
                                        "background-color": THEME["accent_red"],
                                        "border-width": "4px",
                                        "border-color": THEME["accent_red"],
                                        "underlay-color": THEME["accent_red"],
                                        "underlay-padding": "8px",
                                        "underlay-opacity": 0.6,
                                    },
                                },
                                {
                                    "selector": 'node[is_target = "True"]:hover',
                                    "style": {"padding": "16px"},
                                },
                                {
                                    "selector": "edge",
                                    "style": {
                                        "line-color": "rgba(255,255,255,0.15)",
                                        "target-arrow-color": "rgba(255,255,255,0.15)",
                                        "target-arrow-shape": "vee",
                                        "curve-style": "unbundled-bezier",
                                        "width": 2,
                                    },
                                },
                            ],
                        ),
                    ],
                ),
            ),
        ],
    )


def details_layout(tax_id: int):
    """Generates the modern glassmorphic profile page for an individual taxon."""
    return html.Div(
        id="details-container",
        style={"minHeight": "80vh"},
        children=[
            html.Div(
                style={"background": "transparent", "fontFamily": THEME["font_family"]},
                children=[
                    dcc.Link(
                        "← Back to Search",
                        href="/",
                        style={
                            "color": THEME["text_secondary"],
                            "textDecoration": "none",
                            "fontWeight": "600",
                            "padding": "8px 16px",
                            "backgroundColor": THEME["card_bg"],
                            "borderRadius": "20px",
                            "boxShadow": "0 2px 10px rgba(0,0,0,0.05)",
                            "display": "inline-block",
                            "marginBottom": "20px",
                            "transition": "0.2s",
                        },
                    ),
                    # We use a loading state so the async Wikipedia fetch doesn't look bad
                    dcc.Loading(
                        id="loading-details",
                        type="circle",
                        color="#3498DB",
                        children=html.Div(id="taxon-details-content"),
                    ),
                ],
            ),
            # Hidden div to pass the specific requested tax_id to the callback accurately
            html.Div(
                id="tax-id-store", children=str(tax_id), style={"display": "none"}
            ),
        ],
    )


def error_layout():
    """Fallback UI for routing failures."""
    return html.Div(
        [
            html.H2("404: Page not found", style={"color": "#E74C3C"}),
            html.P("The requested resource could not be located safely."),
        ]
    )
