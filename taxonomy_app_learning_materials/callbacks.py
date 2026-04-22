"""
Dash Frontend Callbacks

Registers logic to respond to user interactions and fetch data safely.

Citation:
Google DeepMind. (2026). Antigravity [Large language model]. Google.

Note: Code generation and refactoring (including edge-case handling, parameter
validation, and robust exception management) was performed with assistance
from Antigravity (Google DeepMind, 2026) in adherence to Northeastern University
standards for AI usage and APA 7th edition formatting.
"""

import concurrent.futures
import logging

import dash
import dash_cytoscape as cyto
import httpx
import pandas as pd
import plotly.express as px
from dash import Input, Output, State, callback, dash_table, dcc, html

from layout import (LINEAGE_STYLESHEET_BASE, THEME, details_layout, error_layout,
                    network_layout, search_layout)

logger = logging.getLogger(__name__)


# Route handler
@callback(Output("page-content", "children"), Input("url", "pathname"))
def display_page(pathname):
    if pathname == "/" or pathname is None:
        return search_layout()
    elif pathname.startswith("/taxa/"):
        try:
            tax_id = int(pathname.split("/")[-1])
            return details_layout(tax_id)
        except ValueError:
            return error_layout()
    elif pathname == "/network":
        return network_layout()
    else:
        return error_layout()


# Search form submission
@callback(
    Output("search-results-store", "data"),
    Input("search-button", "n_clicks"),
    Input("input-keyword", "n_submit"),
    State("input-keyword", "value"),
    State("dropdown-mode", "value"),
    State("accepted-only-checkbox", "value"),
)
def fetch_search_data(n_clicks, n_submit, keyword, mode, accepted_only):
    keyword = keyword or ""

    accepted_bool = True if accepted_only and "yes" in accepted_only else False
    try:
        # Utilize httpx to connect to the FastAPI layer safely
        resp = httpx.get(
            "http://127.0.0.1:8000/search",
            params={
                "keyword": keyword.strip(),
                "mode": mode,
                "items_per_page": 100000,
                "page": 1,
                "accepted_only": accepted_bool,
            },
            timeout=30.0,  # Timeout parameter to prevent hanging stability issues
        )
        resp.raise_for_status()

        data = resp.json()
        results = data.get("results", [])

        if not results:
            return {
                "results": [],
                "error": data.get("message", "No taxa found matching the criteria."),
            }

        # Map IDs to Markdown hyperlink format so DataTables renders them as clickable elements
        for item in results:
            item["tax_id_link"] = f"[{item['tax_id']}](/taxa/{item['tax_id']})"

        return {"results": results, "error": None}

    except httpx.HTTPStatusError as e:
        logger.error(f"HTTP Error querying API: {e}")
        return {
            "results": [],
            "error": f"API Error ({e.response.status_code}): {e.response.text}",
        }
    except httpx.RequestError as e:
        logger.error(f"Network error querying API: {e}")
        return {
            "results": [],
            "error": "Network error: Could not reach the API server. Please try again later.",
        }


@callback(
    Output("results-container", "children"),
    Output("filters-container", "style"),
    Output("category-filter", "options"),
    Output("name-class-filter", "options"),
    Input("search-results-store", "data"),
    Input("category-filter", "value"),
    Input("name-class-filter", "value"),
)
def render_filtered_table(store_data, cat_val, name_val):
    if not store_data:
        return dash.no_update, {"display": "none"}, [], []

    error = store_data.get("error")
    if error:
        err_div = html.Div(
            error,
            style={
                "padding": "10px",
                "backgroundColor": "rgba(231, 76, 60, 0.1)",
                "color": THEME["accent_red"],
                "borderRadius": "4px",
            },
        )
        return err_div, {"display": "none"}, [], []

    results = store_data.get("results", [])
    if not results:
        return html.Div(), {"display": "none"}, [], []

    # Calculate distinct options for UI
    cat_options = sorted(list(set(item.get("category", "Unknown") for item in results)))
    name_options = sorted(
        list(set(item.get("name_class", "Unknown") for item in results))
    )

    # Filter results dynamically
    filtered_results = results
    if cat_val:
        filtered_results = [r for r in filtered_results if r.get("category") == cat_val]
    if name_val:
        filtered_results = [
            r for r in filtered_results if r.get("name_class") == name_val
        ]

    if not filtered_results:
        empty_msg = html.Div(
            "No matches found for the selected filters.",
            style={"padding": "10px", "color": THEME["text_secondary"]},
        )
        return (
            empty_msg,
            {"display": "block", "marginBottom": "20px"},
            [{"label": c, "value": c} for c in cat_options],
            [{"label": n, "value": n} for n in name_options],
        )

    # Generate Data Table
    table = dash_table.DataTable(
        id="search-results-table",
        data=filtered_results,
        columns=[
            {"name": "Tax ID", "id": "tax_id"},
            {"name": "Name", "id": "name_txt"},
            {"name": "Category", "id": "category"},
            {"name": "Name Type", "id": "name_class"},
            {"name": "Parent ID", "id": "parent_tax_id"},
            {"name": "Genome Data", "id": "genome_link", "presentation": "markdown"},
        ],
        style_table={
            "overflowX": "auto",
            "borderRadius": THEME["border_radius"],
            "boxShadow": THEME["shadow"],
        },
        style_cell={
            "textAlign": "left",
            "padding": "4px 10px",
            "fontFamily": THEME["font_family"],
            "fontSize": "14px",
            "lineHeight": "1.2",
            "borderBottom": THEME["glass_border"],
            "color": THEME["text_primary"],
            "backgroundColor": THEME["card_bg"],
        },
        style_header={
            "backgroundColor": THEME["accent_blue"],
            "color": "white",
            "fontWeight": "600",
            "padding": "8px 10px",
            "borderBottom": "none",
            "fontFamily": THEME["font_family"],
        },
        css=[
            {
                "selector": "td.focused",
                "rule": "background-color: transparent !important; outline: none !important;",
            },
            {
                "selector": ".dash-spreadsheet-inner tr:hover td",
                "rule": f'cursor: pointer !important; background-color: rgba(255, 255, 255, 0.08) !important; color: {THEME["text_primary"]} !important;',
            },
            {
                "selector": 'td[data-dash-column="tax_id"]',
                "rule": f'color: {THEME["accent_blue"]} !important; text-decoration: underline !important; cursor: pointer !important;',
            },
        ],
        markdown_options={"link_target": "_self"},
        page_size=100,
        sort_action="native",
    )

    return (
        table,
        {"display": "block", "marginBottom": "20px"},
        [{"label": c, "value": c} for c in cat_options],
        [{"label": n, "value": n} for n in name_options],
    )


@callback(
    Output("macro-cytoscape", "elements"),
    Output("macro-map-container", "style"),
    Input("url", "pathname"),
    Input("search-results-store", "data"),
)
def generate_macro_map(pathname, store_data):
    if pathname != "/network":
        # Don't waste compute if we're not on the network graph page
        return dash.no_update, dash.no_update

    if not store_data or not store_data.get("results"):
        return [], {"display": "none"}

    tax_ids = [item["tax_id"] for item in store_data["results"]]
    try:
        resp = httpx.post(
            "http://127.0.0.1:8000/taxa/multi_lineage", json=tax_ids, timeout=30.0
        )
        resp.raise_for_status()
        data = resp.json()
        return data.get("lineage", []), {
            "display": "block",
            "flexGrow": "1",
            "position": "relative",
        }
    except Exception as e:
        logger.error(f"Failed pulling macro map: {e}")
        return [], {"display": "none"}


@callback(
    Output("macro-cytoscape", "zoom"),
    Output("macro-cytoscape", "layout"),
    Input("btn-zoom-in", "n_clicks"),
    Input("btn-zoom-out", "n_clicks"),
    Input("btn-reset", "n_clicks"),
    Input("btn-layout", "n_clicks"),
    State("macro-cytoscape", "zoom"),
    State("macro-cytoscape", "layout"),
)
def handle_cytoscape_controls(
    zoom_in, zoom_out, reset, cycle_layout, current_zoom, current_layout
):
    ctx = dash.callback_context
    if not ctx.triggered:
        return dash.no_update, dash.no_update

    button_id = ctx.triggered[0]["prop_id"].split(".")[0]

    current_zoom = current_zoom if current_zoom is not None else 1.0
    layout_name = current_layout.get("name", "dagre") if current_layout else "dagre"

    new_zoom = current_zoom
    new_layout = current_layout if current_layout else {"name": "dagre", "padding": 40}

    if button_id == "btn-zoom-in":
        new_zoom += 0.2
    elif button_id == "btn-zoom-out":
        new_zoom -= 0.2
    elif button_id == "btn-layout":
        # Cycle layout
        layouts = ["dagre", "breadthfirst", "cose", "circle", "grid", "concentric"]
        idx = layouts.index(layout_name) if layout_name in layouts else 0
        layout_name = layouts[(idx + 1) % len(layouts)]
        new_layout = {"name": layout_name, "padding": 40}
    elif button_id == "btn-reset":
        import time

        new_layout = {
            "name": layout_name,
            "padding": 50,
            "fit": True,
            "animate": True,
            "refresh": time.time(),
        }  # force refresh

    new_zoom = max(0.04, min(3.0, new_zoom))
    new_layout["nodeDimensionsIncludeLabels"] = True
    new_layout["spacingFactor"] = 1.25
    new_layout["fit"] = True
    return new_zoom, new_layout


def _build_wikipedia_profile(wiki_data):
    """Generate the organism profile UI elements."""
    thumb_url = wiki_data.get("thumbnail")
    extract = wiki_data.get("extract")
    wiki_link = wiki_data.get("source_url")

    image_component = html.Div()
    if thumb_url:
        image_component = html.Img(
            src=thumb_url,
            style={
                "maxHeight": "250px",
                "borderRadius": "12px",
                "boxShadow": "0 4px 15px rgba(0,0,0,0.2)",
                "marginBottom": "20px",
                "maxWidth": "100%",
            },
        )

    desc_component = html.Div()
    if extract:
        desc_component = html.P(
            extract,
            style={
                "fontSize": "16px",
                "lineHeight": "1.6",
                "color": THEME["text_primary"],
                "fontStyle": "italic",
            },
        )

    wiki_link_comp = html.Div()
    if wiki_link:
        wiki_link_comp = html.A(
            "Read more on Wikipedia →",
            href=wiki_link,
            target="_blank",
            style={
                "display": "inline-block",
                "marginTop": "10px",
                "color": THEME["accent_blue"],
                "textDecoration": "none",
                "fontWeight": "bold",
            },
        )

    return image_component, desc_component, wiki_link_comp


def _build_nomenclature_list(names_data):
    """Generate the alternative names UI list."""
    grouped_names = {}
    for name in names_data:
        n_class = name.get("class", "Alternative Name")
        if n_class == "scientific name":
            continue  # we already show it at the top
        n_txt = name.get("txt", "")
        if n_class not in grouped_names:
            grouped_names[n_class] = []
        grouped_names[n_class].append(n_txt)

    names_display = []
    for n_class, n_list in grouped_names.items():
        formatted_class = n_class.replace("_", " ").title()
        names_display.append(
            html.Div(
                [
                    html.Strong(
                        f"{formatted_class}:",
                        style={
                            "display": "block",
                            "color": THEME["accent_blue"],
                            "marginTop": "8px",
                            "fontSize": "14px",
                            "textTransform": "uppercase",
                            "letterSpacing": "0.5px",
                        },
                    ),
                    html.Div(
                        ", ".join(n_list),
                        style={"color": THEME["text_primary"], "fontSize": "15px"},
                    ),
                ]
            )
        )
    return names_display


def _build_header_badges(rank, tax_id):
    """Generate the rank and tax id header badges."""
    return html.Div(
        [
            html.Span(
                f"RANK: {rank}",
                style={
                    "backgroundColor": THEME["accent_blue"],
                    "color": "white",
                    "padding": "6px 14px",
                    "borderRadius": "20px",
                    "fontSize": "12px",
                    "fontWeight": "600",
                    "marginRight": "12px",
                    "textTransform": "uppercase",
                    "boxShadow": "0 2px 8px rgba(93, 156, 236, 0.3)",
                    "fontFamily": THEME["font_family"],
                },
            ),
            html.Span(
                f"TAX ID: {tax_id}",
                style={
                    "backgroundColor": THEME["text_secondary"],
                    "color": "white",
                    "padding": "6px 14px",
                    "borderRadius": "20px",
                    "fontSize": "12px",
                    "fontWeight": "600",
                    "boxShadow": "0 2px 8px rgba(127, 140, 141, 0.3)",
                    "fontFamily": THEME["font_family"],
                },
            ),
        ],
        style={"display": "flex", "alignItems": "center", "marginTop": "10px"},
    )


@callback(
    Output("taxon-details-content", "children"), Input("tax-id-store", "children")
)
def populate_taxon_details(tax_id):
    if not tax_id:
        dash.exceptions.PreventUpdate()

    try:
        # Fetch details and lineage concurrently to optimize resource utilization and reduce latency
        with concurrent.futures.ThreadPoolExecutor() as executor:
            future_details = executor.submit(
                httpx.get, f"http://127.0.0.1:8000/taxa?tax_id={tax_id}", timeout=10.0
            )
            future_lineage = executor.submit(
                httpx.get, f"http://127.0.0.1:8000/taxa/{tax_id}/lineage", timeout=5.0
            )

            resp = future_details.result()
            resp.raise_for_status()
            data = resp.json()

            lineage_resp = future_lineage.result()

        wiki_data = data.get("wikipedia", {})
        sci_name = data.get("scientific_name", "Unknown Organism")

        image_component, desc_component, wiki_link_comp = _build_wikipedia_profile(
            wiki_data
        )
        names_display = _build_nomenclature_list(data.get("names", []))
        header_badges = _build_header_badges(data.get("rank", "Unknown"), tax_id)

        # Fetch lineage network data
        cyto_elements = []
        try:
            if lineage_resp.status_code == 200:
                cyto_elements = lineage_resp.json().get("lineage", [])
        except Exception as e:
            logger.error(f"Error parsing lineage: {e}")

        cyto_component = html.Div()
        if cyto_elements:
            cyto_stylesheet = list(LINEAGE_STYLESHEET_BASE)
            cyto_stylesheet.extend(
                [
                    {
                        "selector": f'[id = "{tax_id}"]',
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
                        "selector": f'[id = "{tax_id}"]:hover',
                        "style": {"padding": "16px"},
                    },
                ]
            )

            cyto_component = html.Div(
                [
                    html.H3(
                        "Evolutionary Lineage",
                        style={
                            "fontSize": "20px",
                            "marginTop": "30px",
                            "borderBottom": f'2px solid {THEME["accent_red"]}',
                            "paddingBottom": "8px",
                            "color": THEME["text_primary"],
                            "display": "inline-block",
                        },
                    ),
                    html.P(
                        "Interactive visual mapping of the organism's taxonomic path up to the hierarchy root.",
                        style={
                            "color": THEME["text_secondary"],
                            "fontSize": "14px",
                            "marginTop": "-5px",
                            "marginBottom": "15px",
                        },
                    ),
                    cyto.Cytoscape(
                        id="cytoscape-lineage",
                        elements=cyto_elements,
                        style={
                            "width": "100%",
                            "height": "400px",
                            "backgroundColor": THEME["glass_bg"],
                            "borderRadius": THEME["border_radius"],
                            "border": THEME["glass_border"],
                            "boxShadow": THEME["shadow"],
                        },
                        layout={
                            "name": "dagre",
                            "animate": True,
                            "padding": 40,
                            "spacingFactor": 1.25,
                        },
                        minZoom=0.5,
                        maxZoom=2.5,
                        stylesheet=cyto_stylesheet,
                    ),
                ]
            )

        cons_status = data.get("conservation_status")
        cons_badge = (
            html.Span(
                f"IUCN: {cons_status}",
                style={
                    "backgroundColor": "#E74C3C",
                    "color": "white",
                    "padding": "4px 10px",
                    "borderRadius": "12px",
                    "fontSize": "12px",
                    "fontWeight": "bold",
                    "marginRight": "8px",
                },
            )
            if cons_status
            else ""
        )

        pop_trend = data.get("population_trend")
        pop_badge = (
            html.Span(
                f"Trend: {pop_trend}",
                style={
                    "backgroundColor": "#F39C12",
                    "color": "white",
                    "padding": "4px 10px",
                    "borderRadius": "12px",
                    "fontSize": "12px",
                    "fontWeight": "bold",
                    "marginRight": "8px",
                },
            )
            if pop_trend
            else ""
        )

        hab_str = (
            "🐟 Marine"
            if data.get("marine_flag")
            else "🌲 Terrestrial" if data.get("terrestrial_flag") else "Unknown"
        )
        hab_badge = html.Span(
            f"Habitat: {hab_str}",
            style={
                "backgroundColor": "#27AE60",
                "color": "white",
                "padding": "4px 10px",
                "borderRadius": "12px",
                "fontSize": "12px",
                "fontWeight": "bold",
            },
        )

        otol_id = data.get("otol_id")
        otol_badge = (
            html.Span(
                f"OToL ID: {otol_id}",
                style={
                    "backgroundColor": "#8E44AD",
                    "color": "white",
                    "padding": "4px 10px",
                    "borderRadius": "12px",
                    "fontSize": "12px",
                    "fontWeight": "bold",
                    "marginLeft": "8px",
                },
            )
            if otol_id
            else ""
        )

        children_data = data.get("children", [])
        if children_data:
            children_table_ui = dash_table.DataTable(
                data=children_data,
                columns=[
                    {"name": "Tax ID", "id": "tax_id"},
                    {"name": "Rank", "id": "rank"},
                    {"name": "Scientific Name", "id": "scientific_name"},
                ],
                style_table={
                    "overflowX": "auto",
                    "borderRadius": THEME["border_radius"],
                },
                style_cell={
                    "backgroundColor": "rgba(255,255,255,0.05)",
                    "color": THEME["text_secondary"],
                    "border": "1px solid rgba(255,255,255,0.1)",
                    "padding": "10px",
                    "textAlign": "left",
                },
                style_header={
                    "backgroundColor": "rgba(255,255,255,0.1)",
                    "color": THEME["text_primary"],
                    "fontWeight": "bold",
                    "border": "1px solid rgba(255,255,255,0.2)",
                },
                page_size=10,
            )
        else:
            children_table_ui = html.P(
                "No sub-taxa registered for this organism.",
                style={"color": THEME["text_secondary"], "fontStyle": "italic"},
            )

        proteins = data.get("proteins", [])
        if proteins:
            protein_elements = []
            for p in proteins:
                protein_elements.append(
                    html.Details(
                        [
                            html.Summary(
                                f"🧬 {p['uniprot_id']}: {p['name']}",
                                style={
                                    "color": THEME["text_primary"],
                                    "fontSize": "16px",
                                    "fontWeight": "600",
                                    "cursor": "pointer",
                                    "margin": "10px 0",
                                },
                            ),
                            html.Iframe(
                                src=f"https://alphafold.ebi.ac.uk/entry/{p['uniprot_id']}",
                                style={
                                    "width": "100%",
                                    "height": "800px",
                                    "border": "none",
                                    "borderRadius": "8px",
                                    "marginTop": "10px",
                                    "backgroundColor": "#FFFFFF",
                                },
                            ),
                        ],
                        style={
                            "borderBottom": THEME["glass_border"],
                            "paddingBottom": "15px",
                        },
                        open=True,
                    )
                )
            proteins_ui = html.Div(protein_elements)
        else:
            proteins_ui = html.P(
                "No structural proteomics data mapped.",
                style={"color": THEME["text_secondary"], "fontStyle": "italic"},
            )

        return html.Div(
            [
                html.Div(
                    [
                        html.H2(
                            f"{sci_name}",
                            style={
                                "margin": "0",
                                "fontSize": "36px",
                                "fontWeight": "800",
                                "color": THEME["text_primary"],
                                "fontFamily": THEME["font_family"],
                            },
                        ),
                        header_badges,
                        html.Div(
                            [cons_badge, pop_badge, hab_badge, otol_badge],
                            style={"marginTop": "15px"},
                        ),
                    ],
                    style={
                        "borderBottom": THEME["glass_border"],
                        "paddingBottom": "15px",
                        "marginBottom": "30px",
                    },
                ),
                dcc.Tabs(
                    id="profile-tabs",
                    value="tab-overview",
                    colors={
                        "border": "transparent",
                        "primary": THEME["accent_blue"],
                        "background": "transparent",
                    },
                    children=[
                        dcc.Tab(
                            label="Overview",
                            value="tab-overview",
                            style={
                                "backgroundColor": "rgba(255,255,255,0.05)",
                                "color": THEME["text_secondary"],
                                "border": "none",
                                "borderBottom": "2px solid transparent",
                                "padding": "15px",
                            },
                            selected_style={
                                "backgroundColor": "rgba(255,255,255,0.1)",
                                "color": THEME["text_primary"],
                                "border": "none",
                                "borderBottom": f'2px solid {THEME["accent_blue"]}',
                                "fontWeight": "bold",
                                "padding": "15px",
                            },
                            children=[
                                html.Div(
                                    [
                                        html.Div(
                                            [
                                                html.H3(
                                                    "Organism Profile",
                                                    style={
                                                        "fontSize": "18px",
                                                        "textTransform": "uppercase",
                                                        "letterSpacing": "1px",
                                                        "borderBottom": f'2px solid {THEME["accent_blue"]}',
                                                        "paddingBottom": "8px",
                                                        "marginBottom": "20px",
                                                        "color": THEME[
                                                            "text_secondary"
                                                        ],
                                                    },
                                                ),
                                                image_component,
                                                desc_component,
                                                wiki_link_comp,
                                            ],
                                            style={
                                                "flex": "1.5",
                                                "marginRight": "30px",
                                                "minWidth": "300px",
                                                "background": THEME["glass_bg"],
                                                "padding": "30px",
                                                "borderRadius": THEME["border_radius"],
                                                "boxShadow": THEME["shadow"],
                                                "border": THEME["glass_border"],
                                            },
                                        ),
                                        html.Div(
                                            [
                                                html.H3(
                                                    "Nomenclature",
                                                    style={
                                                        "fontSize": "18px",
                                                        "textTransform": "uppercase",
                                                        "letterSpacing": "1px",
                                                        "borderBottom": f'2px solid {THEME["accent_green"]}',
                                                        "paddingBottom": "8px",
                                                        "marginBottom": "20px",
                                                        "color": THEME[
                                                            "text_secondary"
                                                        ],
                                                    },
                                                ),
                                                html.Div(
                                                    [
                                                        html.H4(
                                                            "Taxonomy Names",
                                                            style={
                                                                "color": THEME[
                                                                    "text_primary"
                                                                ],
                                                                "margin": "0 0 10px 0",
                                                            },
                                                        ),
                                                        html.Div(
                                                            (
                                                                names_display
                                                                if names_display
                                                                else html.P(
                                                                    "No alternative names logged.",
                                                                    style={
                                                                        "color": THEME[
                                                                            "text_secondary"
                                                                        ],
                                                                        "fontStyle": "italic",
                                                                    },
                                                                )
                                                            ),
                                                            style={
                                                                "maxHeight": "400px",
                                                                "overflowY": "auto",
                                                                "paddingRight": "10px",
                                                            },
                                                        ),
                                                    ]
                                                ),
                                            ],
                                            style={
                                                "flex": "1",
                                                "background": THEME["glass_bg"],
                                                "padding": "30px",
                                                "borderRadius": THEME["border_radius"],
                                                "minWidth": "250px",
                                                "boxShadow": THEME["shadow"],
                                                "border": THEME["glass_border"],
                                            },
                                        ),
                                    ],
                                    style={
                                        "display": "flex",
                                        "flexWrap": "wrap",
                                        "alignItems": "flex-start",
                                        "gap": "20px",
                                        "marginTop": "20px",
                                    },
                                )
                            ],
                        ),
                        dcc.Tab(
                            label="Sub-Taxa",
                            value="tab-children",
                            style={
                                "backgroundColor": "rgba(255,255,255,0.05)",
                                "color": THEME["text_secondary"],
                                "border": "none",
                                "borderBottom": "2px solid transparent",
                                "padding": "15px",
                            },
                            selected_style={
                                "backgroundColor": "rgba(255,255,255,0.1)",
                                "color": THEME["text_primary"],
                                "border": "none",
                                "borderBottom": f'2px solid {THEME["accent_green"]}',
                                "fontWeight": "bold",
                                "padding": "15px",
                            },
                            children=[
                                html.Div(
                                    [
                                        html.H3(
                                            "Direct Sub-Taxa",
                                            style={
                                                "fontSize": "20px",
                                                "marginTop": "20px",
                                                "borderBottom": f'2px solid {THEME["accent_green"]}',
                                                "paddingBottom": "8px",
                                                "color": THEME["text_primary"],
                                                "display": "inline-block",
                                            },
                                        ),
                                        html.P(
                                            "Immediate taxonomic children associated with this organism.",
                                            style={
                                                "color": THEME["text_secondary"],
                                                "fontSize": "14px",
                                                "marginTop": "-5px",
                                                "marginBottom": "15px",
                                            },
                                        ),
                                        html.Div(
                                            children_table_ui, style={"width": "100%"}
                                        ),
                                    ],
                                    style={
                                        "marginTop": "20px",
                                        "background": THEME["glass_bg"],
                                        "padding": "20px",
                                        "borderRadius": THEME["border_radius"],
                                        "boxShadow": THEME["shadow"],
                                        "border": THEME["glass_border"],
                                    },
                                )
                            ],
                        ),
                        dcc.Tab(
                            label="Proteomics Models",
                            value="tab-proteomics",
                            style={
                                "backgroundColor": "rgba(255,255,255,0.05)",
                                "color": THEME["text_secondary"],
                                "border": "none",
                                "borderBottom": "2px solid transparent",
                                "padding": "15px",
                            },
                            selected_style={
                                "backgroundColor": "rgba(255,255,255,0.1)",
                                "color": THEME["text_primary"],
                                "border": "none",
                                "borderBottom": f'2px solid {THEME["accent_green"]}',
                                "fontWeight": "bold",
                                "padding": "15px",
                            },
                            children=[
                                html.Div(
                                    [
                                        html.H3(
                                            "Associated Proteomics",
                                            style={
                                                "fontSize": "20px",
                                                "marginTop": "20px",
                                                "borderBottom": f'2px solid {THEME["accent_green"]}',
                                                "paddingBottom": "8px",
                                                "color": THEME["text_primary"],
                                                "display": "inline-block",
                                            },
                                        ),
                                        html.P(
                                            "DeepMind AlphaFold 3D protein structure models for this organism.",
                                            style={
                                                "color": THEME["text_secondary"],
                                                "fontSize": "14px",
                                                "marginTop": "-5px",
                                                "marginBottom": "15px",
                                            },
                                        ),
                                        html.Div(proteins_ui, style={"width": "100%"}),
                                    ],
                                    style={
                                        "marginTop": "20px",
                                        "background": THEME["glass_bg"],
                                        "padding": "20px",
                                        "borderRadius": THEME["border_radius"],
                                        "boxShadow": THEME["shadow"],
                                        "border": THEME["glass_border"],
                                    },
                                )
                            ],
                        ),
                        dcc.Tab(
                            label="Evolutionary Lineage",
                            value="tab-lineage",
                            style={
                                "backgroundColor": "rgba(255,255,255,0.05)",
                                "color": THEME["text_secondary"],
                                "border": "none",
                                "borderBottom": "2px solid transparent",
                                "padding": "15px",
                            },
                            selected_style={
                                "backgroundColor": "rgba(255,255,255,0.1)",
                                "color": THEME["text_primary"],
                                "border": "none",
                                "borderBottom": f'2px solid {THEME["accent_red"]}',
                                "fontWeight": "bold",
                                "padding": "15px",
                            },
                            children=[cyto_component],
                        ),
                        dcc.Tab(
                            label="Geographic Distribution",
                            value="tab-geography",
                            style={
                                "backgroundColor": "rgba(255,255,255,0.05)",
                                "color": THEME["text_secondary"],
                                "border": "none",
                                "borderBottom": "2px solid transparent",
                                "padding": "15px",
                            },
                            selected_style={
                                "backgroundColor": "rgba(255,255,255,0.1)",
                                "color": THEME["text_primary"],
                                "border": "none",
                                "borderBottom": f'2px solid {THEME["accent_blue"]}',
                                "fontWeight": "bold",
                                "padding": "15px",
                            },
                            children=[
                                html.Div(
                                    [
                                        html.H3(
                                            "Geographic Distribution",
                                            style={
                                                "fontSize": "20px",
                                                "marginTop": "20px",
                                                "borderBottom": f'2px solid {THEME["accent_blue"]}',
                                                "paddingBottom": "8px",
                                                "color": THEME["text_primary"],
                                                "display": "inline-block",
                                            },
                                        ),
                                        html.P(
                                            "Real-world physical occurrences (GBIF) and genomic sequencing sample origins (ENA).",
                                            style={
                                                "color": THEME["text_secondary"],
                                                "fontSize": "14px",
                                                "marginTop": "-5px",
                                                "marginBottom": "15px",
                                            },
                                        ),
                                        dcc.Loading(
                                            id="loading-geography",
                                            type="dot",
                                            color=THEME["accent_blue"],
                                            children=html.Div(id="geography-container"),
                                        ),
                                    ],
                                    style={
                                        "marginTop": "20px",
                                        "background": THEME["glass_bg"],
                                        "padding": "20px",
                                        "borderRadius": THEME["border_radius"],
                                        "boxShadow": THEME["shadow"],
                                        "border": THEME["glass_border"],
                                    },
                                )
                            ],
                        ),
                        dcc.Tab(
                            label="Literature & HPC Integration",
                            value="tab-literature",
                            style={
                                "backgroundColor": "rgba(255,255,255,0.05)",
                                "color": THEME["text_secondary"],
                                "border": "none",
                                "borderBottom": "2px solid transparent",
                                "padding": "15px",
                            },
                            selected_style={
                                "backgroundColor": "rgba(255,255,255,0.1)",
                                "color": THEME["text_primary"],
                                "border": "none",
                                "borderBottom": f'2px solid {THEME["accent_green"]}',
                                "fontWeight": "bold",
                                "padding": "15px",
                            },
                            children=[
                                html.Div(
                                    [
                                        html.Div(
                                            [
                                                html.H3(
                                                    "Academic Literature Feed",
                                                    style={
                                                        "fontSize": "20px",
                                                        "marginTop": "20px",
                                                        "borderBottom": f'2px solid {THEME["accent_green"]}',
                                                        "paddingBottom": "8px",
                                                        "color": THEME["text_primary"],
                                                        "display": "inline-block",
                                                    },
                                                ),
                                                html.P(
                                                    "Recent publications from Europe PMC mentioning this organism.",
                                                    style={
                                                        "color": THEME[
                                                            "text_secondary"
                                                        ],
                                                        "fontSize": "14px",
                                                        "marginTop": "-5px",
                                                        "marginBottom": "15px",
                                                    },
                                                ),
                                                dcc.Loading(
                                                    id="loading-references",
                                                    type="dot",
                                                    color=THEME["accent_blue"],
                                                    children=html.Div(
                                                        id="references-container"
                                                    ),
                                                ),
                                            ],
                                            style={
                                                "marginTop": "20px",
                                                "background": THEME["glass_bg"],
                                                "padding": "20px",
                                                "borderRadius": THEME["border_radius"],
                                                "boxShadow": THEME["shadow"],
                                                "border": THEME["glass_border"],
                                            },
                                        ),
                                        html.Div(
                                            [
                                                html.H3(
                                                    "HPC Genomic Integration",
                                                    style={
                                                        "fontSize": "20px",
                                                        "marginTop": "20px",
                                                        "borderBottom": f'2px solid {THEME["accent_red"]}',
                                                        "paddingBottom": "8px",
                                                        "color": THEME["text_primary"],
                                                        "display": "inline-block",
                                                    },
                                                ),
                                                html.P(
                                                    "Automated terminal commands for cluster deployment.",
                                                    style={
                                                        "color": THEME[
                                                            "text_secondary"
                                                        ],
                                                        "fontSize": "14px",
                                                        "marginTop": "-5px",
                                                        "marginBottom": "15px",
                                                    },
                                                ),
                                                html.Div(
                                                    [
                                                        html.H4(
                                                            "NCBI Datasets CLI",
                                                            style={
                                                                "color": THEME[
                                                                    "text_primary"
                                                                ],
                                                                "margin": "0 0 5px 0",
                                                                "fontSize": "14px",
                                                            },
                                                        ),
                                                        html.Pre(
                                                            f"datasets download genome taxon {tax_id} --include gff3,rna,cds,protein,genome",
                                                            style={
                                                                "backgroundColor": "#000000",
                                                                "color": "#00FF00",
                                                                "padding": "10px",
                                                                "borderRadius": "6px",
                                                                "overflowX": "auto",
                                                                "fontSize": "12px",
                                                                "border": "1px solid #333333",
                                                                "fontFamily": "monospace",
                                                            },
                                                        ),
                                                        html.H4(
                                                            "Wget Direct API Download",
                                                            style={
                                                                "color": THEME[
                                                                    "text_primary"
                                                                ],
                                                                "margin": "15px 0 5px 0",
                                                                "fontSize": "14px",
                                                            },
                                                        ),
                                                        html.Pre(
                                                            f'wget -O genome_{tax_id}.zip "https://api.ncbi.nlm.nih.gov/datasets/v2alpha/genome/taxon/{tax_id}/download"',
                                                            style={
                                                                "backgroundColor": "#000000",
                                                                "color": "#00FF00",
                                                                "padding": "10px",
                                                                "borderRadius": "6px",
                                                                "overflowX": "auto",
                                                                "fontSize": "12px",
                                                                "border": "1px solid #333333",
                                                                "fontFamily": "monospace",
                                                            },
                                                        ),
                                                        html.P(
                                                            "Use these commands on your login node to rapidly download the raw genome assembly files into your working directory.",
                                                            style={
                                                                "color": THEME[
                                                                    "text_secondary"
                                                                ],
                                                                "fontSize": "12px",
                                                                "marginTop": "15px",
                                                            },
                                                        ),
                                                    ]
                                                ),
                                            ],
                                            style={
                                                "marginTop": "20px",
                                                "background": THEME["glass_bg"],
                                                "padding": "20px",
                                                "borderRadius": THEME["border_radius"],
                                                "boxShadow": THEME["shadow"],
                                                "border": THEME["glass_border"],
                                            },
                                        ),
                                    ]
                                )
                            ],
                        ),
                    ],
                ),
            ]
        )

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            return html.Div(
                "Taxon not found in the database.", style={"color": THEME["accent_red"]}
            )
        return html.Div(
            f"API Error fetching details: {e}", style={"color": THEME["accent_red"]}
        )
    except Exception as e:
        logger.error(f"Error rendering details page: {e}")
        return html.Div(
            "An unexpected error occurred while rendering the taxon profile.",
            style={"color": THEME["accent_red"]},
        )


@callback(Output("references-container", "children"), Input("tax-id-store", "children"))
def populate_references(tax_id):
    if not tax_id:
        dash.exceptions.PreventUpdate()

    try:
        resp = httpx.get(
            f"http://127.0.0.1:8000/taxa/{tax_id}/references", timeout=12.0
        )
        resp.raise_for_status()
        data = resp.json()

        references = data.get("references", [])
        if not references:
            return html.Div(
                "No recent academic literature found for this organism.",
                style={
                    "color": THEME["text_secondary"],
                    "fontStyle": "italic",
                    "padding": "20px",
                    "background": THEME["glass_bg"],
                    "borderRadius": THEME["border_radius"],
                },
            )

        cards = []
        years = []
        for ref in references:
            title_comp = html.H4(
                ref["title"],
                style={
                    "margin": "0 0 10px 0",
                    "fontSize": "16px",
                    "color": THEME["text_primary"],
                },
            )
            if ref["url"]:
                title_comp = html.A(
                    ref["title"],
                    href=ref["url"],
                    target="_blank",
                    style={
                        "margin": "0 0 10px 0",
                        "fontSize": "16px",
                        "color": THEME["accent_blue"],
                        "textDecoration": "none",
                        "fontWeight": "600",
                    },
                )

            card = html.Div(
                [
                    title_comp,
                    html.Div(
                        f"Authors: {ref['authors']}",
                        style={
                            "fontSize": "14px",
                            "color": THEME["text_secondary"],
                            "marginBottom": "5px",
                        },
                    ),
                    html.Div(
                        [
                            html.Span(
                                ref["journal"],
                                style={"fontWeight": "600", "marginRight": "10px"},
                            ),
                            html.Span(ref["year"]),
                        ],
                        style={"fontSize": "13px", "color": THEME["text_secondary"]},
                    ),
                ],
                style={
                    "background": THEME["card_bg"],
                    "padding": "20px",
                    "borderRadius": THEME["border_radius"],
                    "boxShadow": "0 4px 15px rgba(0,0,0,0.2)",
                    "marginBottom": "15px",
                    "borderLeft": f'4px solid {THEME["accent_blue"]}',
                },
            )
            cards.append(card)

            # Extract year for histogram
            try:
                yr = int(ref["year"])
                years.append(yr)
            except (ValueError, TypeError):
                pass

        # Build histogram
        hist_comp = html.Div()
        if years:
            hist_fig = px.histogram(
                x=years,
                nbins=max(10, min(100, len(set(years)))),
                labels={"x": "Year", "y": "Publications"},
                title="Publications timeline",
            )
            hist_fig.update_layout(
                margin=dict(l=20, r=20, t=40, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font_family=THEME["font_family"],
                height=200,
                xaxis=dict(tickformat="d"),
            )
            hist_fig.update_traces(marker_color=THEME["accent_green"])
            hist_comp = dcc.Graph(figure=hist_fig, config={"displayModeBar": False})

        return html.Div(
            [
                hist_comp,
                html.Div(
                    cards,
                    style={
                        "maxHeight": "400px",
                        "overflowY": "auto",
                        "paddingRight": "10px",
                        "marginTop": "20px",
                    },
                ),
            ]
        )

    except Exception as e:
        logger.error(f"Error fetching references: {e}")
        return html.Div(
            "Could not load literature feed at this time.",
            style={"color": THEME["accent_red"], "padding": "20px"},
        )


@callback(Output("geography-container", "children"), Input("tax-id-store", "children"))
def populate_geography(tax_id):
    if not tax_id:
        dash.exceptions.PreventUpdate()

    try:
        import concurrent.futures

        occurrences = []
        samples = []

        def fetch_occ():
            try:
                r = httpx.get(
                    f"http://127.0.0.1:8000/taxa/{tax_id}/occurrences", timeout=12.0
                )
                if r.status_code == 200:
                    return r.json().get("occurrences", [])
            except Exception:
                pass
            return []

        def fetch_sam():
            try:
                r = httpx.get(
                    f"http://127.0.0.1:8000/taxa/{tax_id}/samples", timeout=12.0
                )
                if r.status_code == 200:
                    return r.json().get("samples", [])
            except Exception:
                pass
            return []

        with concurrent.futures.ThreadPoolExecutor() as executor:
            fut_occ = executor.submit(fetch_occ)
            fut_sam = executor.submit(fetch_sam)
            occurrences = fut_occ.result()
            samples = fut_sam.result()

        records = []
        for o in occurrences:
            records.append(
                {
                    "lat": o["lat"],
                    "lon": o["lon"],
                    "country": o.get("country", "Unknown"),
                    "source": "GBIF Sightings",
                    "info": "GBIF",
                }
            )
        for s in samples:
            acc = s.get("accession", "")
            records.append(
                {
                    "lat": s["lat"],
                    "lon": s["lon"],
                    "country": s.get("country", "Unknown"),
                    "source": "ENA Samples",
                    "info": f"ENA: {acc}",
                }
            )

        if not records:
            return html.Div(
                "No geographic or sample locations found.",
                style={
                    "color": THEME["text_secondary"],
                    "fontStyle": "italic",
                    "padding": "20px",
                    "background": THEME["glass_bg"],
                    "borderRadius": THEME["border_radius"],
                },
            )

        df = pd.DataFrame(records)

        fig = px.scatter_geo(
            df,
            lat="lat",
            lon="lon",
            color="source",
            hover_name="country",
            hover_data=["info"],
            projection="natural earth",
            color_discrete_map={
                "GBIF Sightings": THEME["accent_blue"],
                "ENA Samples": THEME["accent_green"],
            },
        )
        fig.update_traces(marker=dict(size=6, opacity=0.7))
        fig.update_layout(
            margin=dict(l=0, r=0, t=0, b=0),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            geo=dict(bgcolor="rgba(0,0,0,0)", showland=True, landcolor="#1A2128"),
            height=400,
            legend=dict(
                yanchor="top",
                y=0.99,
                xanchor="left",
                x=0.01,
                font=dict(color=THEME["text_primary"]),
                bgcolor="rgba(0,0,0,0.5)",
                title_text="",
            ),
        )

        return dcc.Graph(figure=fig, config={"displayModeBar": False})

    except Exception as e:
        logger.error(f"Error fetching occurrences/samples: {e}")
        return html.Div(
            "Could not load map at this time.",
            style={"color": THEME["accent_red"], "padding": "20px"},
        )


@callback(
    Output("url", "pathname", allow_duplicate=True),
    Output("search-results-table", "active_cell"),
    Input("search-results-table", "active_cell"),
    State("search-results-table", "data"),
    prevent_initial_call=True,
)
def navigate_from_table(active_cell, data):
    if active_cell and data:
        row_id = active_cell["row"]
        if row_id < len(data):
            tax_id = data[row_id].get("tax_id")
            if tax_id:
                # Fire the redirect routing logic and reset active_cell to prevent UI lockup
                return f"/taxa/{tax_id}", None
    raise dash.exceptions.PreventUpdate()
