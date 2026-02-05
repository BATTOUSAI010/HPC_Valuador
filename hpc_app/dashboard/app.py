"""Dash application for the HPC App.

This module defines the user interface and interactive callbacks for
the property valuation tool.  Users can enter a new property,
upload photos, compute valuations using both comparables and a simple
machine learning model, interactively select up to five comparables
for inclusion in the report and export the results.

Due to the complexity of a full production dashboard, the
implementation here focuses on the core functionality.  It uses
Dash, Plotly and Dash Bootstrap Components for the UI components.
"""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import List

import dash
from dash import Dash, dcc, html, Input, Output, State, dash_table
import dash_bootstrap_components as dbc
import pandas as pd

from ..db import init_db, SessionLocal
from ..models import Property, Photo
from ..config import DISTRICTS, PROPERTY_TYPES, OPERATIONS, MEDIA_ROOT
from ..valuation.comparables import select_comparables, compute_statistics, create_valuation
from ..valuation.ml_model import train_model, predict_price


def create_app() -> Dash:
    """Instantiate and configure the Dash application."""
    init_db()  # Ensure DB schema is created

    app = Dash(__name__, external_stylesheets=[dbc.themes.BOOTSTRAP])
    app.title = "HPC App – Valuación Inmobiliaria"

    # Layout components
    form = dbc.Form([
        dbc.Row([
            dbc.Col([
                dbc.Label("Dirección"),
                dbc.Input(id="input-address", placeholder="Av. Ejemplo 123", type="text", required=True),
            ], md=6),
            dbc.Col([
                dbc.Label("Distrito"),
                dcc.Dropdown(
                    id="input-district",
                    options=[{"label": d, "value": d} for d in DISTRICTS],
                    placeholder="Seleccione un distrito",
                ),
            ], md=6),
        ]),
        dbc.Row([
            dbc.Col([
                dbc.Label("Tipo de inmueble"),
                dcc.Dropdown(
                    id="input-type",
                    options=[{"label": t, "value": t} for t in PROPERTY_TYPES],
                    placeholder="Tipo de inmueble",
                ),
            ], md=4),
            dbc.Col([
                dbc.Label("Operación"),
                dcc.Dropdown(
                    id="input-operation",
                    options=[{"label": op, "value": op} for op in OPERATIONS],
                    placeholder="Venta o Alquiler",
                ),
            ], md=4),
            dbc.Col([
                dbc.Label("Área construida (m²)"),
                dbc.Input(id="input-area", type="number", min=1, step=0.1, required=True),
            ], md=4),
        ]),
        dbc.Row([
            dbc.Col([
                dbc.Label("Área total/terreno (m²)"),
                dbc.Input(id="input-area-land", type="number", min=0, step=0.1),
            ], md=4),
            dbc.Col([
                dbc.Label("Dormitorios"),
                dbc.Input(id="input-bedrooms", type="number", min=0, step=1),
            ], md=4),
            dbc.Col([
                dbc.Label("Baños"),
                dbc.Input(id="input-bathrooms", type="number", min=0, step=1),
            ], md=4),
        ]),
        dbc.Row([
            dbc.Col([
                dbc.Label("Estacionamientos"),
                dbc.Input(id="input-parking", type="number", min=0, step=1),
            ], md=4),
            dbc.Col([
                dbc.Label("Antigüedad (años)"),
                dbc.Input(id="input-age", type="number", min=0, step=1),
            ], md=4),
            dbc.Col([
                dbc.Label("Condición"),
                dbc.Input(id="input-condition", type="text"),
            ], md=4),
        ]),
        dbc.Row([
            dbc.Col([
                dbc.Label("Precio de lista"),
                dbc.Input(id="input-price", type="number", min=0, step=1000),
            ], md=4),
            dbc.Col([
                dbc.Label("Moneda"),
                dcc.Dropdown(
                    id="input-currency",
                    options=[{"label": "PEN", "value": "PEN"}, {"label": "USD", "value": "USD"}],
                    placeholder="Moneda del precio",
                ),
            ], md=4),
            dbc.Col([
                dbc.Label("Estado"),
                dbc.Input(id="input-status", type="text", placeholder="Ej. Nuevo, En negociación"),
            ], md=4),
        ]),
        dbc.Row([
            dbc.Col([
                dbc.Label("Descripción"),
                dbc.Textarea(id="input-description", placeholder="Descripción opcional de la propiedad"),
            ]),
        ]),
        dbc.Row([
            dbc.Col([
                dbc.Label("Fotos"),
                dcc.Upload(
                    id="input-photos",
                    children=html.Div(["Arrastre y suelte o haga clic para seleccionar archivos"]),
                    multiple=True,
                ),
                html.Div(id="photos-uploaded-info"),
            ]),
        ]),
        dbc.Row([
            dbc.Col([
                dbc.Button("Guardar Propiedad", id="btn-save", color="primary"),
                dbc.Button("Calcular Valor", id="btn-value", color="success", className="ms-2"),
            ]),
        ]),
    ])

    comparables_table = dash_table.DataTable(
        id="table-comparables",
        columns=[
            {"name": "Dirección", "id": "address"},
            {"name": "Área", "id": "area"},
            {"name": "Precio", "id": "price"},
            {"name": "Precio/m²", "id": "psqm"},
            {"name": "Dorm.", "id": "bedrooms"},
            {"name": "Baños", "id": "bathrooms"},
            {"name": "Estac.", "id": "parking"},
        ],
        data=[],
        row_selectable="multi",
        selected_rows=[],
        page_size=10,
    )

    report_section = html.Div(id="report-output")

    app.layout = dbc.Container([
        html.H1("HPC App – Generador de Informes Inmobiliarios"),
        html.Hr(),
        form,
        html.Hr(),
        html.H3("Comparables"),
        comparables_table,
        dbc.Button("Generar Informe", id="btn-report", color="info", className="mt-2"),
        html.Hr(),
        report_section,
        # Hidden store to keep the ID of the saved property
        dcc.Store(id="saved-property-id"),
    ], fluid=True)

    # Callbacks

    @app.callback(
        Output("photos-uploaded-info", "children"),
        Input("input-photos", "contents"),
        State("input-photos", "filename"),
    )
    def save_photos(list_of_contents, list_of_names):
        """Save uploaded photos to disk and return a message."""
        if list_of_contents is None:
            return ""
        saved_files = []
        for content, name in zip(list_of_contents, list_of_names):
            header, encoded = content.split(",")
            data = base64.b64decode(encoded)
            save_path = MEDIA_ROOT / name
            with open(save_path, "wb") as f:
                f.write(data)
            saved_files.append(str(save_path.name))
        return f"Se han cargado {len(saved_files)} archivo(s)."

    @app.callback(
        Output("saved-property-id", "data"),
        Input("btn-save", "n_clicks"),
        state=[
            State("input-address", "value"),
            State("input-district", "value"),
            State("input-type", "value"),
            State("input-operation", "value"),
            State("input-area", "value"),
            State("input-area-land", "value"),
            State("input-bedrooms", "value"),
            State("input-bathrooms", "value"),
            State("input-parking", "value"),
            State("input-age", "value"),
            State("input-condition", "value"),
            State("input-price", "value"),
            State("input-currency", "value"),
            State("input-status", "value"),
            State("input-description", "value"),
            State("input-photos", "filename"),
        ],
    )
    def save_property(n_clicks, address, district, ptype, operation, area, area_land,
                      bedrooms, bathrooms, parking, age, condition, price, currency, status,
                      description, photo_filenames):
        """Persist the input property to the database and return its ID."""
        if not n_clicks:
            return dash.no_update
        with SessionLocal() as session:
            prop = Property(
                address=address,
                district=district,
                property_type=ptype,
                operation=operation,
                area=area,
                area_land=area_land,
                bedrooms=bedrooms,
                bathrooms=bathrooms,
                parking=parking,
                age=age,
                condition=condition,
                list_price=price,
                list_currency=currency,
                status=status,
                description=description,
            )
            session.add(prop)
            session.commit()
            # Associate photos
            if photo_filenames:
                for name in photo_filenames:
                    prop.photos.append(
                        Photo(file_path=str(MEDIA_ROOT / name), property=prop)
                    )
                session.commit()
            return prop.id

    @app.callback(
        Output("table-comparables", "data"),
        Input("btn-value", "n_clicks"),
        State("saved-property-id", "data"),
    )
    def update_comparables(n_clicks, property_id):
        """Compute comparables for the saved property and populate the table."""
        if not n_clicks or property_id is None:
            return []
        with SessionLocal() as session:
            target = session.query(Property).get(property_id)
            comps = select_comparables(session, target, max_results=50)
            # Build dataframe for DataTable
            rows = []
            for comp in comps:
                rows.append(
                    {
                        "id": comp.id,
                        "address": comp.address,
                        "area": comp.area,
                        "price": comp.list_price,
                        "psqm": round(comp.list_price / comp.area, 2) if comp.area else None,
                        "bedrooms": comp.bedrooms,
                        "bathrooms": comp.bathrooms,
                        "parking": comp.parking,
                    }
                )
            return rows

    @app.callback(
        Output("report-output", "children"),
        Input("btn-report", "n_clicks"),
        State("table-comparables", "data"),
        State("table-comparables", "selected_rows"),
        State("saved-property-id", "data"),
    )
    def generate_report(n_clicks, table_data, selected_rows, property_id):
        """Generate a simple HTML report from selected comparables and valuations."""
        if not n_clicks or property_id is None:
            return ""
        selected_ids = []
        if selected_rows:
            for idx in selected_rows[:5]:  # limit to 5
                selected_ids.append(table_data[idx]["id"])
        with SessionLocal() as session:
            target = session.query(Property).get(property_id)
            # Fetch selected comparables from DB
            comparables = session.query(Property).filter(Property.id.in_(selected_ids)).all() if selected_ids else []
            stats = compute_statistics(comparables) if comparables else None
            model, r2 = train_model(session)
            ml_price = predict_price(model, target)
            # Build a simple HTML summary
            html_parts: List[html.Hr | html.P | html.Table] = []
            html_parts.append(html.H4("Resumen de valoración"))
            html_parts.append(html.P(f"Precio predicho por modelo ML: S/ {ml_price:,.0f}"))
            if stats:
                price_min, price_max, price_sug, psqm_min, psqm_max, psqm_sug = stats
                html_parts.append(html.P(f"Comparables (min): S/ {price_min:,.0f}, (max): S/ {price_max:,.0f}, (sugerido): S/ {price_sug:,.0f}"))
                html_parts.append(html.P(f"Precio por m² sugerido: S/ {psqm_sug:,.0f}"))
            # Table of selected comparables
            if comparables:
                df = pd.DataFrame([
                    {
                        "Dirección": c.address,
                        "Área": c.area,
                        "Dormitorios": c.bedrooms,
                        "Baños": c.bathrooms,
                        "Precio": c.list_price,
                        "Precio/m²": round(c.list_price / c.area, 2) if c.area else None,
                    }
                    for c in comparables
                ])
                table = dash_table.DataTable(
                    columns=[{"name": i, "id": i} for i in df.columns],
                    data=df.to_dict("records"),
                )
                html_parts.append(html.Hr())
                html_parts.append(html.H4("Comparables seleccionados"))
                html_parts.append(table)
            return html.Div(html_parts)

    return app


def main() -> None:
    """Run the Dash application."""
    app = create_app()
    app.run_server(debug=True)


if __name__ == "__main__":
    main()
