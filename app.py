# app.py — AeroRoute Optimizer — Version PFE Finale (CORRIGÉE COMPLÈTE)
import streamlit as st
from streamlit_folium import st_folium
import folium
import pandas as pd
import time
import math
from datetime import datetime, timedelta
import io

# ----------------------------
# Configuration
# ----------------------------
st.set_page_config(page_title="AeroRoute Optimizer", layout="wide", page_icon="✈️")

# Arrière-plan aéronautique – CORRIGÉ
st.markdown("""
    <style>
    .main { 
        background-color: #e0f0ff;
        background-image: url("https://cdn.pixabay.com/photo/2016/11/22/23/27/airplane-1851065_1280.png");
        background-size: 15%;
        background-repeat: no-repeat;
        background-position: right top;
        background-attachment: fixed;
    }
    h1, h2, h3 { color: #003366; font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; }
    .stButton > button {
        background-color: #0057b8;
        color: white;
        border-radius: 8px;
    }
    </style>
""", unsafe_allow_html=True)

# Langues – CLÉS CORRIGÉES (sans espaces)
LANG = st.sidebar.selectbox("Langue / Language", ["Français", "English"])
txt = {
    "fr": {
        "title": "AeroRoute Optimizer",
        "login": "Se connecter",
        "access_denied": "Accès refusé",
        "username": "Nom d’utilisateur",
        "password": "Mot de passe",
        "supplier": "Fournisseur : Hamburg – Allemagne 🇩🇪",
        "optimize": "Optimiser le coût de transport",
        "results": "Voir les résultats",
        "history": "Historique des commandes",
        "add_client": "Ajouter un client",
        "client_name": "Nom du client",
        "city": "Ville",
        "country": "Pays",
        "part": "Pièce",
        "weight_kg": "Poids (kg)",
        "sla_value": "Valeur du délai",
        "sla_unit": "Unité",
        "urgent": "Urgent ?",
        "add_order": "Ajouter la commande",
        "delete_order": "Supprimer",
        "map_before": "Carte logistique",
        "map_after": "Résultats optimisés",
        "urgent_alert": "⚠️ Commande urgente non traitée !",
        "stock": "Stock des pièces",
        "part_name": "Pièce",
        "quantity": "Quantité disponible",
        "finish_optimization": "Terminer l’optimisation",
        "total_cost": "Coût total",
        "total_co2": "CO₂ total (kg)",
        "sla_respected_pct": "% SLA respectés",
        "export_history": "Exporter l’historique en Excel",
        "client": "Client",
        "city_country": "Ville, Pays",
        "distance_km": "Distance (km)",
        "mode": "Mode",
        "cost_eur": "Coût (€)",
        "co2_kg": "CO₂ (kg)",
        "delay": "Délai",
        "delivery_date": "Date de livraison",
        "sla_respected": "SLA respecté ?",
        "group_id": "Groupe",
        "type": "Type",
        "pending_orders": "Commandes en attente",
        "no_optimization": "Aucune optimisation lancée.",
        "savings": "Économie totale",
        "before_opt": "Avant optimisation",
        "after_opt": "Après optimisation",
        "low_stock": "⚠️ Stock faible pour :",
        "unknown_location": "❌ Ville/Pays non reconnu. Veuillez vérifier.",
        "select_piece": "Sélectionnez une pièce"
    },
    "en": {
        "title": "AeroRoute Optimizer",
        "login": "Login",
        "access_denied": "Access denied",
        "username": "Username",
        "password": "Password",
        "supplier": "Supplier: Hamburg – Germany 🇩🇪",
        "optimize": "Optimize transport cost",
        "results": "View results",
        "history": "Order history",
        "add_client": "Add client",
        "client_name": "Client name",
        "city": "City",
        "country": "Country",
        "part": "Part",
        "weight_kg": "Weight (kg)",
        "sla_value": "Lead time value",
        "sla_unit": "Unit",
        "urgent": "Urgent?",
        "add_order": "Add order",
        "delete_order": "Delete",
        "map_before": "Logistics map",
        "map_after": "Optimized results",
        "urgent_alert": "⚠️ Unprocessed urgent order!",
        "stock": "Parts inventory",
        "part_name": "Part",
        "quantity": "Available quantity",
        "finish_optimization": "Finish optimization",
        "total_cost": "Total cost",
        "total_co2": "Total CO₂ (kg)",
        "sla_respected_pct": "% SLA met",
        "export_history": "Export history to Excel",
        "client": "Client",
        "city_country": "City, Country",
        "distance_km": "Distance (km)",
        "mode": "Mode",
        "cost_eur": "Cost (€)",
        "co2_kg": "CO₂ (kg)",
        "delay": "Lead time",
        "delivery_date": "Delivery date",
        "sla_respected": "SLA met?",
        "group_id": "Group",
        "type": "Type",
        "pending_orders": "Pending orders",
        "no_optimization": "No optimization launched.",
        "savings": "Total savings",
        "before_opt": "Before optimization",
        "after_opt": "After optimization",
        "low_stock": "⚠️ Low stock for:",
        "unknown_location": "❌ City/Country not recognized. Please check.",
        "select_piece": "Select a part"
    }
}

t = txt["fr"] if LANG == "Français" else txt["en"]

# Initialisation de l'état
for key, val in {
    "logged_in": False,
    "orders": [],
    "optimized": False,
    "optimized_results": [],
    "history": [],
    "urgent_pending": False,
    "urgent_alert_time": None,
    "selected_result": None,
    "total_savings": 0.0,
    "stock_df": pd.DataFrame({
        "piece": ["Turbine", "Pompe hydraulique", "Aileron"],
        "poids_unitaire_kg": [150, 80, 200],
        "quantite": [12, 8, 5]
    })
}.items():
    if key not in st.session_state:
        st.session_state[key] = val

HAMBURG_COORDS = (53.5511, 9.9937)

MODES = {
    "Aérien": {"max_weight": 10000, "speed_kmh": 800, "cost_per_kg_km": 0.03, "co2_per_kg_km": 0.25},
    "Routier": {"max_weight": 24000, "speed_kmh": 80, "cost_per_kg_km": 0.01, "co2_per_kg_km": 0.1},
    "Maritime": {"max_weight": 50000, "speed_kmh": 40, "cost_per_kg_km": 0.002, "co2_per_kg_km": 0.01}
}

# ----------------------------
# Fonctions utilitaires
# ----------------------------
def geocode_simple(city, country):
    city_country = f"{city.lower()}, {country.lower()}"
    coords_map = {
        "hamburg, allemagne": (53.5511, 9.9937),
        "paris, france": (48.8566, 2.3522),
        "casablanca, maroc": (33.5731, -7.5898),
        "toulouse, france": (43.6047, 1.4442),
        "rabat, maroc": (34.0209, -6.8416),
        "berlin, allemagne": (52.5200, 13.4050),
        "madrid, espagne": (40.4168, -3.7038),
        "rome, italie": (41.9028, 12.4964),
        "amsterdam, pays-bas": (52.3676, 4.9041),
        "bruxelles, belgique": (50.8503, 4.3517),
        "vienna, autriche": (48.2082, 16.3738),
        "zurich, suisse": (47.3769, 8.5417),
        "stockholm, suède": (59.3293, 18.0686),
        "copenhague, danemark": (55.6761, 12.5683),
        "dublin, irlande": (53.3498, -6.2603),
        "le caire, égypte": (30.0444, 31.2357),
        "alexandrie, égypte": (31.2001, 29.9187),
        "dubaï, émirats arabes unis": (25.2048, 55.2708),
        "doha, qatar": (25.2854, 51.5310),
        "singapour, singapour": (1.3521, 103.8198),
        "tokyo, japon": (35.6895, 139.6917),
        "atlanta, états-unis": (33.7490, -84.3880),
        "são paulo, brésil": (-23.5505, -46.6333)
    }
    return coords_map.get(city_country)

def calculate_distance(coord1, coord2):
    if coord1 and coord2:
        from geopy.distance import geodesic
        return geodesic(coord1, coord2).km
    return 0

def hours_to_days_hours(hours):
    if hours < 1:
        hours = 1
    days = int(hours // 24)
    hrs = int(hours % 24)
    if days > 0 and hrs > 0:
        return f"{days} j {hrs} h" if LANG == "Français" else f"{days} d {hrs} h"
    elif days > 0:
        return f"{days} j" if LANG == "Français" else f"{days} d"
    else:
        return f"{hrs} h"

# ✅ FONCTION CORRIGÉE : temps réaliste avec overhead
def get_realistic_travel_time(mode, distance_km):
    base_h = distance_km / MODES[mode]["speed_kmh"]
    min_hours = {"Aérien": 24, "Routier": 8, "Maritime": 72}
    return max(base_h, min_hours[mode])

def select_best_mode(distance, weight, sla_hours):
    best_mode = None
    best_cost = float('inf')
    for mode_name, props in MODES.items():
        if weight > props["max_weight"]:
            continue
        travel_time_h = get_realistic_travel_time(mode_name, distance)
        if travel_time_h <= sla_hours:
            cost = distance * weight * props["cost_per_kg_km"]
            if cost < best_cost:
                best_cost = cost
                best_mode = mode_name
    return best_mode if best_mode else "Aérien"

# ----------------------------
# Authentification
# ----------------------------
if not st.session_state.logged_in:
    st.markdown(f"<h1 style='text-align: center; color: #0057b8;'>✈️ {t['title']}</h1>", unsafe_allow_html=True)
    st.title("🔐 " + t["login"])
    username = st.text_input(t["username"])
    password = st.text_input(t["password"], type="password")
    if st.button(t["login"]):
        if username == "Dream Team" and password == "666666":
            st.session_state.logged_in = True
            st.rerun()
        else:
            st.error(t["access_denied"])
    st.stop()

# ----------------------------
# Barre supérieure
# ----------------------------
col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
with col1:
    st.title(f"✈️ {t['title']}")
with col2:
    if st.button(t["optimize"]):
        if not st.session_state.orders:
            st.warning(t["no_optimization"])
        else:
            # Coût "avant" – avec temps réaliste
            total_cost_before = 0
            for order in st.session_state.orders:
                mode = select_best_mode(order["distance"], order["weight"], order["sla_hours"])
                props = MODES[mode]
                cost = order["distance"] * order["weight"] * props["cost_per_kg_km"]
                total_cost_before += cost

            # Regroupement
            groups = []
            urgent_orders = [o for o in st.session_state.orders if o["urgent"]]
            standard_orders = [o for o in st.session_state.orders if not o["urgent"]]
            used_u = set()
            for i, o1 in enumerate(urgent_orders):
                if i in used_u:
                    continue
                group = [o1]
                used_u.add(i)
                for j, o2 in enumerate(urgent_orders):
                    if j in used_u or j == i:
                        continue
                    if o1["city"].lower() == o2["city"].lower():
                        group.append(o2)
                        used_u.add(j)
                groups.append(("Urgent", group))

            used_s = set()
            for i, o1 in enumerate(standard_orders):
                if i in used_s:
                    continue
                group = [o1]
                used_s.add(i)
                for j, o2 in enumerate(standard_orders):
                    if j in used_s or j == i:
                        continue
                    dist = calculate_distance(o1["coords"], o2["coords"])
                    if dist < 300 and o1["distance"] < 1000 and o2["distance"] < 1000:
                        group.append(o2)
                        used_s.add(j)
                groups.append(("Standard", group))

            # Traitement
            results = []
            total_cost_after = 0
            total_co2 = 0
            sla_respected = 0
            today = datetime.today().date()
            group_counter = 1

            for group_type, group in groups:
                if group_type == "Urgent":
                    mode = "Aérien"
                    total_weight = sum(o["weight"] for o in group)
                    rep_order = group[0]
                    distance = rep_order["distance"]
                    sla_h = min(o["sla_hours"] for o in group)
                    props = MODES[mode]
                    travel_h = get_realistic_travel_time(mode, distance)
                    cost_total = distance * total_weight * props["cost_per_kg_km"]
                    co2_total = distance * total_weight * props["co2_per_kg_km"]
                    sla_ok = travel_h <= sla_h
                    delivery_date = today + timedelta(days=math.ceil(travel_h / 24))
                    if sla_ok:
                        sla_respected += len(group)
                    for o in group:
                        share = o["weight"] / total_weight
                        results.append({
                            "client": o["client"],
                            "city": o["city"],
                            "country": o["country"],
                            "mode": mode,
                            "distance": round(distance, 1),
                            "weight": o["weight"],
                            "cost": round(cost_total * share, 2),
                            "co2": round(co2_total * share, 2),
                            "delay_h": travel_h,
                            "delivery_date": delivery_date,
                            "sla_respected": sla_ok,
                            "group_id": f"G{group_counter}",
                            "type": "Urgent consolidé" if len(group) > 1 else "Urgent isolé",
                            "coords": o["coords"]
                        })
                    total_cost_after += cost_total
                    total_co2 += co2_total
                    group_counter += 1

                else:
                    if len(group) == 1:
                        order = group[0]
                        # ✅ Multimodal si enclavé (ex: Le Caire)
                        if order["country"].lower() in ["égypte", "egypt"] and order["city"].lower() == "le caire":
                            port_coords = (31.2001, 29.9187)  # Alexandrie
                            dist_maritime = calculate_distance(HAMBURG_COORDS, port_coords)
                            dist_routier = calculate_distance(port_coords, order["coords"])
                            total_dist = dist_maritime + dist_routier
                            mode = "Maritime + Routier"
                            cost = (dist_maritime * order["weight"] * MODES["Maritime"]["cost_per_kg_km"] +
                                    dist_routier * order["weight"] * MODES["Routier"]["cost_per_kg_km"])
                            co2 = (dist_maritime * order["weight"] * MODES["Maritime"]["co2_per_kg_km"] +
                                   dist_routier * order["weight"] * MODES["Routier"]["co2_per_kg_km"])
                            travel_h = (dist_maritime / MODES["Maritime"]["speed_kmh"] +
                                        dist_routier / MODES["Routier"]["speed_kmh"])
                            sla_ok = travel_h <= order["sla_hours"]
                            delivery_date = today + timedelta(days=math.ceil(travel_h / 24))
                            if sla_ok:
                                sla_respected += 1
                            results.append({
                                "client": order["client"],
                                "city": order["city"],
                                "country": order["country"],
                                "mode": mode,
                                "distance": round(total_dist, 1),
                                "weight": order["weight"],
                                "cost": round(cost, 2),
                                "co2": round(co2, 2),
                                "delay_h": travel_h,
                                "delivery_date": delivery_date,
                                "sla_respected": sla_ok,
                                "group_id": f"G{group_counter}",
                                "type": "Multimodal",
                                "coords": order["coords"]
                            })
                            total_cost_after += cost
                            total_co2 += co2
                        else:
                            mode = select_best_mode(order["distance"], order["weight"], order["sla_hours"])
                            props = MODES[mode]
                            travel_h = get_realistic_travel_time(mode, order["distance"])
                            cost = order["distance"] * order["weight"] * props["cost_per_kg_km"]
                            co2 = order["distance"] * order["weight"] * props["co2_per_kg_km"]
                            sla_ok = travel_h <= order["sla_hours"]
                            delivery_date = today + timedelta(days=math.ceil(travel_h / 24))
                            if sla_ok:
                                sla_respected += 1
                            results.append({
                                "client": order["client"],
                                "city": order["city"],
                                "country": order["country"],
                                "mode": mode,
                                "distance": round(order["distance"], 1),
                                "weight": order["weight"],
                                "cost": round(cost, 2),
                                "co2": round(co2, 2),
                                "delay_h": travel_h,
                                "delivery_date": delivery_date,
                                "sla_respected": sla_ok,
                                "group_id": f"G{group_counter}",
                                "type": "Isolé",
                                "coords": order["coords"]
                            })
                            total_cost_after += cost
                            total_co2 += co2
                        group_counter += 1

                    else:
                        if all(o["distance"] < 1000 for o in group):
                            mode = "Routier"
                            coords_list = [o["coords"] for o in group]
                            unvisited = coords_list[:]
                            route = [HAMBURG_COORDS]
                            current = HAMBURG_COORDS
                            while unvisited:
                                next_point = min(unvisited, key=lambda x: calculate_distance(current, x))
                                route.append(next_point)
                                unvisited.remove(next_point)
                                current = next_point
                            total_dist = 0
                            for i in range(len(route)-1):
                                total_dist += calculate_distance(route[i], route[i+1])
                            total_weight = sum(o["weight"] for o in group)
                            sla_h = min(o["sla_hours"] for o in group)
                            props = MODES[mode]
                            travel_h = get_realistic_travel_time(mode, total_dist)
                            cost_total = total_dist * total_weight * props["cost_per_kg_km"]
                            co2_total = total_dist * total_weight * props["co2_per_kg_km"]
                            sla_ok = travel_h <= sla_h
                            delivery_date = today + timedelta(days=math.ceil(travel_h / 24))
                            if sla_ok:
                                sla_respected += len(group)
                            for o in group:
                                share = o["weight"] / total_weight
                                results.append({
                                    "client": o["client"],
                                    "city": o["city"],
                                    "country": o["country"],
                                    "mode": mode,
                                    "distance": round(total_dist, 1),
                                    "weight": o["weight"],
                                    "cost": round(cost_total * share, 2),
                                    "co2": round(co2_total * share, 2),
                                    "delay_h": travel_h,
                                    "delivery_date": delivery_date,
                                    "sla_respected": sla_ok,
                                    "group_id": f"G{group_counter}",
                                    "type": "Routier consolidé",
                                    "coords": o["coords"],
                                    "route": route
                                })
                            total_cost_after += cost_total
                            total_co2 += co2_total
                        else:
                            rep_order = group[0]
                            distance = rep_order["distance"]
                            total_weight = sum(o["weight"] for o in group)
                            sla_h = min(o["sla_hours"] for o in group)
                            mode = select_best_mode(distance, total_weight, sla_h)
                            props = MODES[mode]
                            travel_h = get_realistic_travel_time(mode, distance)
                            cost_total = distance * total_weight * props["cost_per_kg_km"]
                            co2_total = distance * total_weight * props["co2_per_kg_km"]
                            sla_ok = travel_h <= sla_h
                            delivery_date = today + timedelta(days=math.ceil(travel_h / 24))
                            if sla_ok:
                                sla_respected += len(group)
                            for o in group:
                                share = o["weight"] / total_weight
                                results.append({
                                    "client": o["client"],
                                    "city": o["city"],
                                    "country": o["country"],
                                    "mode": mode,
                                    "distance": round(distance, 1),
                                    "weight": o["weight"],
                                    "cost": round(cost_total * share, 2),
                                    "co2": round(co2_total * share, 2),
                                    "delay_h": travel_h,
                                    "delivery_date": delivery_date,
                                    "sla_respected": sla_ok,
                                    "group_id": f"G{group_counter}",
                                    "type": "Consolidé",
                                    "coords": o["coords"]
                                })
                            total_cost_after += cost_total
                            total_co2 += co2_total
                        group_counter += 1

            st.session_state.optimized_results = results
            st.session_state.optimized = True
            st.session_state.total_cost_after = total_cost_after
            st.session_state.total_co2 = total_co2
            st.session_state.sla_respected_pct = round((sla_respected / len(st.session_state.orders)) * 100, 1)
            savings = total_cost_before - total_cost_after
            st.session_state.total_savings += max(0, savings)  # ✅ Évite les économies négatives
            st.session_state.urgent_pending = False
            st.success("Optimisation terminée !" if LANG == "Français" else "Optimization completed!")

with col3:
    if st.button(t["results"]):
        if st.session_state.optimized:
            st.session_state.view = "results"
        else:
            st.warning(t["no_optimization"])
with col4:
    if st.button(t["history"]):
        st.session_state.view = "history"

st.markdown(f"**{t['supplier']}**")

# ----------------------------
# Vues
# ----------------------------
if "view" not in st.session_state:
    st.session_state.view = "main"

if st.session_state.view == "results":
    st.header(" 📊 " + t["map_after"])
    df_res = pd.DataFrame(st.session_state.optimized_results)
    df_res[t["delay"]] = df_res["delay_h"].apply(hours_to_days_hours)
    df_res[t["delivery_date"]] = df_res["delivery_date"].apply(lambda x: x.strftime("%Y-%m-%d"))
    df_res[t["sla_respected"]] = df_res["sla_respected"].map({True: "✅", False: "❌"})
    df_res[t["city_country"]] = df_res["city"] + ", " + df_res["country"]
    display_cols = ["client", t["city_country"], "group_id", "type", "mode", "distance", "weight", "cost", "co2", t["delay"], t["delivery_date"], t["sla_respected"]]
    df_res_display = df_res[display_cols].copy()
    df_res_display.columns = [t["client"], t["city_country"], t["group_id"], t["type"], t["mode"], t["distance_km"], t["weight_kg"], t["cost_eur"], t["co2_kg"], t["delay"], t["delivery_date"], t["sla_respected"]]
    st.dataframe(df_res_display, hide_index=True, use_container_width=True)

    st.subheader(t["map_after"])
    m = folium.Map(location=HAMBURG_COORDS, zoom_start=4)
    folium.Marker(HAMBURG_COORDS, popup="Fournisseur: Hamburg", icon=folium.Icon(color="red", icon="industry")).add_to(m)
    for idx, row in df_res.iterrows():
        if st.button(f" 📍 Voir sur carte: {row['client']}", key=f"map_btn_{idx}"):
            st.session_state.selected_result = row.to_dict()
    if st.session_state.selected_result is not None:
        res = st.session_state.selected_result
        color = {"Aérien": "red", "Routier": "green", "Maritime": "blue"}.get(str(res["mode"]).split()[0], "gray")
        folium.Marker(
            res["coords"],
            popup=f"{res['client']}<br>{res['city']}, {res['country']}<br>Mode: {res['mode']}",
            icon=folium.Icon(color="orange")
        ).add_to(m)
        folium.PolyLine([HAMBURG_COORDS, res["coords"]], color=color, weight=3).add_to(m)
    st_folium(m, width=700, height=450)

    col1, col2, col3 = st.columns(3)
    col1.metric(t["total_cost"], f"€{st.session_state.total_cost_after:,.0f}")
    col2.metric(t["total_co2"], f"{st.session_state.total_co2:,.0f} kg")
    col3.metric(t["sla_respected_pct"], f"{st.session_state.sla_respected_pct}%")

    if st.button(" ◀️ " + ("Retour au dashboard" if LANG == "Français" else "Back to dashboard")):
        st.session_state.view = "main"
        st.rerun()
    st.stop()

elif st.session_state.view == "history":
    st.header(" 🗃️ " + t["history"])
    if st.session_state.history:
        df_hist = pd.DataFrame(st.session_state.history)
        st.dataframe(df_hist, hide_index=True, use_container_width=True)
        st.metric(t["savings"], f"€{st.session_state.total_savings:,.0f}")
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df_hist.to_excel(writer, index=False, sheet_name='Historique')
        st.download_button(
            label=t["export_history"],
            data=output.getvalue(),
            file_name="historique_aeroroute.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )
    else:
        st.info("Aucun historique disponible." if LANG == "Français" else "No history available.")
    if st.button(" ◀️ " + ("Retour au dashboard" if LANG == "Français" else "Back to dashboard")):
        st.session_state.view = "main"
        st.rerun()
    st.stop()

# ----------------------------
# Dashboard principal
# ----------------------------
col_left, col_right = st.columns([1, 2])
with col_left:
    st.subheader("🧾 " + t["add_client"])
    with st.form("add_order_form", clear_on_submit=True):
        client_name = st.text_input(t["client_name"])
        city = st.text_input(t["city"])
        country = st.text_input(t["country"])
        part = st.selectbox(t["part"], st.session_state.stock_df["piece"].tolist())
        poids_unit = st.session_state.stock_df.loc[st.session_state.stock_df["piece"] == part, "poids_unitaire_kg"].values[0]
        weight = poids_unit
        st.info(f"Poids unitaire de {part} : {weight} kg")
        sla_val = st.number_input(t["sla_value"], min_value=1, value=2)
        sla_unit = st.selectbox(t["sla_unit"], ["Jours", "Heures"] if LANG == "Français" else ["Days", "Hours"])
        urgent = st.checkbox(t["urgent"])
        submitted = st.form_submit_button(t["add_order"])
        if submitted:
            if not client_name or not city or not country:
                st.error("Veuillez remplir tous les champs." if LANG == "Français" else "Please fill all fields.")
            else:
                current_qty = st.session_state.stock_df.loc[st.session_state.stock_df["piece"] == part, "quantite"].values[0]
                if current_qty <= 0:
                    st.error(f"Stock épuisé pour {part}." if LANG == "Français" else f"Out of stock for {part}.")
                else:
                    coords = geocode_simple(city, country)
                    if coords is None:
                        st.error(t["unknown_location"])
                    else:
                        distance = calculate_distance(HAMBURG_COORDS, coords)
                        sla_hours = sla_val * 24 if sla_unit in ["Jours", "Days"] else sla_val
                        order = {
                            "client": client_name,
                            "city": city,
                            "country": country,
                            "part": part,
                            "weight": weight,
                            "sla_hours": sla_hours,
                            "sla_unit": sla_unit,
                            "sla_val": sla_val,
                            "urgent": urgent,
                            "coords": coords,
                            "distance": distance
                        }
                        st.session_state.orders.append(order)
                        idx = st.session_state.stock_df.index[st.session_state.stock_df["piece"] == part].tolist()[0]
                        st.session_state.stock_df.at[idx, "quantite"] -= 1
                        if urgent:
                            st.session_state.urgent_pending = True
                            st.session_state.urgent_alert_time = time.time()
                        st.success("Commande ajoutée !" if LANG == "Français" else "Order added!")

    # Stock
    st.subheader(" 📦 " + t["stock"])
    stock_df_display = st.session_state.stock_df[["piece", "quantite"]].rename(columns={"piece": t["part_name"], "quantite": t["quantity"]})
    st.dataframe(stock_df_display, hide_index=True)
    low_stock = st.session_state.stock_df[st.session_state.stock_df["quantite"] <= 2]
    if not low_stock.empty:
        st.warning(f"{t['low_stock']} {', '.join(low_stock['piece'].tolist())}")

    # Commandes en attente
    if st.session_state.orders:
        st.subheader(" 📥 " + t["pending_orders"])
        pending_df = pd.DataFrame(st.session_state.orders)
        pending_df_display = pending_df[["client", "city", "country", "part", "weight", "urgent"]].copy()
        pending_df_display["urgent"] = pending_df_display["urgent"].map({True: "✅", False: "❌"})
        pending_df_display.columns = ["Client", "Ville", "Pays", "Pièce", "Poids (kg)", "Urgent"]
        for i, row in pending_df_display.iterrows():
            col1, col2 = st.columns([4, 1])
            col1.write(f"{row['Client']} ({row['Ville']}, {row['Pays']}) - {row['Pièce']}")
            if col2.button(t["delete_order"], key=f"del_{i}"):
                # Remettre le stock
                part_name = st.session_state.orders[i]["part"]
                idx = st.session_state.stock_df.index[st.session_state.stock_df["piece"] == part_name].tolist()[0]
                st.session_state.stock_df.at[idx, "quantite"] += 1
                st.session_state.orders.pop(i)
                st.rerun()

    if st.session_state.optimized:
        if st.button(" ✅ " + t["finish_optimization"]):
            for res in st.session_state.optimized_results:
                st.session_state.history.append({
                    t["client"]: res["client"],
                    t["city_country"]: f"{res['city']}, {res['country']}",
                    t["part"]: res.get("part", "N/A"),
                    t["weight_kg"]: res["weight"],
                    t["mode"]: res["mode"],
                    t["cost_eur"]: res["cost"],
                    t["delay"]: hours_to_days_hours(res["delay_h"]),
                    t["delivery_date"]: res["delivery_date"].strftime("%Y-%m-%d"),
                    t["co2_kg"]: res["co2"],
                    t["sla_respected"]: "✅" if res["sla_respected"] else "❌",
                    t["group_id"]: res["group_id"]
                })
            st.session_state.orders = []
            st.session_state.optimized = False
            st.session_state.optimized_results = []
            st.session_state.urgent_pending = False
            st.session_state.selected_result = None
            st.success("Optimisation finalisée et archivée !" if LANG == "Français" else "Optimization finalized and archived!")

with col_right:
    if st.session_state.urgent_pending:
        if st.session_state.urgent_alert_time and time.time() - st.session_state.urgent_alert_time > 120:
            st.error(t["urgent_alert"])
        else:
            st.warning(t["urgent_alert"])
    st.subheader(" 🗺️ " + t["map_before"])
    m = folium.Map(location=HAMBURG_COORDS, zoom_start=4)
    folium.Marker(HAMBURG_COORDS, popup="Fournisseur: Hamburg", icon=folium.Icon(color="red", icon="industry")).add_to(m)
    coords_count = {}
    for order in st.session_state.orders:
        key = (round(order["coords"][0], 3), round(order["coords"][1], 3))
        coords_count[key] = coords_count.get(key, 0) + 1
        if coords_count[key] > 1:
            jitter_lat = order["coords"][0] + (coords_count[key] - 1) * 0.01
            jitter_lon = order["coords"][1] + (coords_count[key] - 1) * 0.01
            display_coords = (jitter_lat, jitter_lon)
        else:
            display_coords = order["coords"]
        folium.Marker(
            display_coords,
            popup=f"{order['client']}<br>{order['city']}, {order['country']}<br>Distance: {order['distance']:.1f} km",
            icon=folium.Icon(color="blue", icon="plane")
        ).add_to(m)
        folium.PolyLine([HAMBURG_COORDS, display_coords], color="gray", weight=1).add_to(m)
    st_folium(m, width=700, height=500)
