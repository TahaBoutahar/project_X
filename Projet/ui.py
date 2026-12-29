import os
from pathlib import Path
from io import StringIO
from demo_meter import CITIES, filename, sample_csv
from household import read_meter, forecast_home
from datetime import date, timedelta

import altair as alt
import pandas as pd
import requests
import streamlit as st

st.set_page_config(page_title="EnergyForecast · Demande électrique", layout="wide", initial_sidebar_state="collapsed")
url = os.getenv("API_URL", "http://localhost:8000")
headers = {"X-API-Key": os.getenv("API_KEY", "")}


def energy(value):
    return "Sans relevé" if value is None else f"{value:.2f} kWh".replace(".", ",")


st.html("""
<style>
.stMainBlockContainer {max-width: 1060px; padding-top: 3.6rem;}
[data-testid="stToolbar"], [data-testid="stAppDeployButton"], #MainMenu {display:none;}
[data-testid="stMetric"] {background:#fff;border-radius:14px;}
[data-testid="stMetricValue"] {font-variant-numeric: tabular-nums;}
.forecast-card {background:#114c43;color:#fff;border-radius:16px;padding:1.3rem 1.6rem;}
.forecast-card p {color:#e0eee7;font-size:1rem;margin:0;}
.forecast-card strong {font-size:clamp(2.3rem,5vw,3.5rem);line-height:1.25;font-weight:650;}
.forecast-card small {font-size:1.25rem;margin-left:.4rem;}
</style>""")
st.sidebar.title("EnergyForecast")
scope = st.sidebar.selectbox("Territoire", ["Maroc · bâtiment résidentiel", "Maroc · demande nationale", "France · foyer UCI"])

try:
    if scope == "Maroc · demande nationale":
        st.title("Demande électrique au Maroc")
        frequency = st.sidebar.radio("Échelle de temps", ["Douze mois", "Mois", "Année"], horizontal=True)
        year = st.sidebar.number_input("Année", min_value=2017 if frequency != "Année" else 2010,
                                       max_value=2100, value=2027, step=1)
        names = ["Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août",
                 "Septembre", "Octobre", "Novembre", "Décembre"]
        if frequency == "Douze mois":
            response = requests.get(f"{url}/morocco/months/{year}", headers=headers, timeout=10)
            response.raise_for_status()
            rows = response.json()["months"]
            values = [row["forecast"] for row in rows]
            st.subheader(f"Prévisions mensuelles · {year}")
            plot = pd.DataFrame({"Mois": names, "Prévision (TWh)": values})
            chart = alt.Chart(plot).mark_bar(color="#12675b", cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
                x=alt.X("Mois:N", sort=names, axis=alt.Axis(labelAngle=-35), title=None),
                y=alt.Y("Prévision (TWh):Q", title="Demande prévue (TWh)"),
                tooltip=["Mois:N", alt.Tooltip("Prévision (TWh):Q", format=".2f")])
            st.altair_chart(chart.properties(height=270), width="stretch")
            st.dataframe(plot, hide_index=True, width="stretch", height=458,
                         column_config={"Prévision (TWh)": st.column_config.NumberColumn(format="%.2f")})
            if all(v is not None for v in values):
                st.caption(f"Somme des douze prévisions mensuelles : {sum(values):.2f} TWh.")
            else:
                st.caption("Une cellule vide indique moins de trois années comparables.")
            st.stop()
        monthly = frequency == "Mois"
        month = st.sidebar.selectbox("Mois", range(1, 13), format_func=lambda i: names[i-1]) if monthly else 1
        response = requests.get(f"{url}/morocco/demand", headers=headers, timeout=10,
                                params={"target": date(year, month, 1).isoformat(),
                                        "frequency": "monthly" if frequency == "Mois" else "annual"})
        response.raise_for_status()
        result = response.json()
        period = f"{names[month-1]} {year}" if monthly else str(year)
        frame = pd.Series(result["history"], name="TWh").sort_index()
        if monthly:
            frame = frame[frame.index.str.endswith(f"-{month:02d}")]
        reference = frame[frame.index < result["period"]]
        left, right = st.columns([1.25, 1])
        estimate = result["forecast"]
        value = "—" if estimate is None else f"{estimate:.2f}".replace(".", ",")
        left.html(f'<div class="forecast-card"><p>Prévision · {period}</p><strong>{value}</strong><small>TWh</small></div>')
        if estimate is None:
            left.caption("Trois années antérieures au minimum sont nécessaires.")
        if result["actual"] is not None:
            right.metric(f"Demande publiée · {period}", f"{result['actual']:.2f} TWh".replace(".", ","), border=True)
        elif not reference.empty:
            label = reference.index[-1][:4]
            if monthly:
                label = f"{names[month-1].lower()} {label}"
            right.metric(f"Dernière valeur comparable · {label}", f"{reference.iloc[-1]:.2f} TWh".replace(".", ","), border=True)
        st.subheader(f"Demande en {names[month-1].lower()} au fil des années" if monthly else "Demande annuelle")
        history_frame = frame.rename_axis("period").reset_index()
        history_frame["Année"] = history_frame.period.str[:4].astype(int)
        def axes(chart):
            return chart.encode(x=alt.X("Année:Q", axis=alt.Axis(format="d", tickMinStep=1)),
                                y=alt.Y("TWh:Q", title="Électricité (TWh)", scale=alt.Scale(zero=True)),
                                tooltip=["Année:Q", alt.Tooltip("TWh:Q", format=".2f")])
        chart = axes(alt.Chart(history_frame)).mark_line(point=True, color="#12675b", strokeWidth=3)
        if estimate is not None:
            point = pd.DataFrame({"Année":[year], "TWh":[estimate]})
            chart += axes(alt.Chart(point)).mark_point(shape="diamond", filled=True, size=170, color="#ae511d")
        st.altair_chart(chart.properties(height=285), width="stretch")
        st.caption("● Courbe verte · demande publiée　 ◆ Losange ocre · prévision sélectionnée")
        with st.expander("Méthode et source des données"):
            st.write(f"Données publiées de {result['first']} à {result['last']}. La régression utilise jusqu’à six années antérieures. Pour un mois donné, elle compare uniquement ce mois au fil des ans.")
            st.markdown("[Données Ember via World Power Monitor](https://worldpowermonitor.com/countries/morocco/)")
        st.stop()
    building = scope == "Maroc · bâtiment résidentiel"
    site = {"site": "building" if building else "uci"}
    if building:
        st.title("Consommation des logements au Maroc")
        city = st.selectbox("Ville du logement", CITIES, accept_new_options=True)
        examples = {"Salé": "data/building.csv", "Tétouan": "data/tetouan.csv", "Rabat": "data/rabat.csv"}
        has_example = city in examples and Path(examples[city]).is_file()
        default_mode = "Logement témoin" if has_example else "Exemple simulé"
        selection = st.radio("Logement", [default_mode, "Mon logement"], horizontal=True, key=f"house-{city}")
        simulated = selection == "Exemple simulé"
        if selection != "Logement témoin" or city != "Salé":
            if selection == "Mon logement":
                st.subheader(f"Mon logement · {city}")
                st.write("Ajoutez les relevés horaires de votre compteur pour estimer la consommation de la prochaine heure.")
                st.caption("Fichier CSV : timestamp (début de l’heure locale) et kwh (consommation de l’heure).")
                source = st.file_uploader("Choisir les relevés du logement", type="csv", key=f"meter-{city}")
                if source is None:
                    st.stop()
            elif simulated:
                st.subheader(f"Logement simulé · {city}")
                st.caption("Démonstration sur 28 jours fictifs. Les valeurs illustrent les habitudes d’un logement et ne représentent pas la consommation locale.")
                demo = Path("data/demo") / filename(city) if city in CITIES else None
                contents = demo.read_text() if demo and demo.is_file() else sample_csv(city)
                source = StringIO(contents)
                st.download_button("Télécharger le CSV simulé", contents,
                                   file_name=filename(city) if city in CITIES else "simulation-logement.csv",
                                   mime="text/csv")
            else:
                st.subheader(f"Logement témoin · {city}")
                st.caption("Appartement résidentiel · compteur général MORED")
                source = examples[city]
            try:
                readings = read_meter(source)
                target, estimate, method = forecast_home(readings)
            except (ValueError, KeyError, TypeError, UnicodeError):
                st.error("Vérifiez les deux colonnes, les dates horaires uniques et les valeurs de consommation.")
                st.stop()
            st.subheader(f"{target:%d/%m/%Y} · {target:%H:%M} – {(target + timedelta(hours=1)):%H:%M}")
            left, right = st.columns(2)
            left.metric("Consommation prévue", energy(estimate), border=True)
            right.metric("Dernière heure simulée" if simulated else "Dernière heure mesurée", energy(readings.iloc[-1]), border=True)
            st.caption("Prévision calculée sur les données synthétiques." if simulated else method)
            st.subheader("Consommation des 24 heures précédentes")
            recent = readings.reindex(pd.date_range(end=readings.index[-1], periods=24, freq="h"))
            st.bar_chart(recent.rename("kWh"), color="#12675b", x_label="Heure locale", y_label="Consommation (kWh)")
            st.stop()
        st.caption("Maison jumelée de Salé · historique de consommation")
    else:
        st.title("Consommation du foyer français")
    mode = "Rejouer une heure mesurée" if building else st.radio("Mode de prévision", ["Autre date", "Rejouer une heure mesurée"], horizontal=True)
    if mode == "Autre date":
        left, right = st.columns(2)
        target = left.date_input("Date à estimer", date.today(), min_value=date(2010, 1, 1),
                                 max_value=date(2099, 12, 31), format="DD/MM/YYYY")
        hour = right.selectbox("Heure locale", range(24), index=18, format_func=lambda h: f"{h:02d}:00")
        stamp = f"{target}T{hour:02d}:00:00"
        response = requests.post(f"{url}/calendar", json={"timestamp": stamp}, headers=headers, timeout=10)
        response.raise_for_status()
        result = response.json()
        st.metric(f"Estimation du {target:%d/%m/%Y} à {hour:02d} h", energy(result["estimate"]), border=True)
        st.write(f"Médiane de {result['count']} relevés du foyer au même mois, au même jour de la semaine et à la même heure, dans les années précédentes.")
        st.caption("Les observations du foyer couvrent décembre 2006 à novembre 2010. Cette projection suppose que les habitudes du foyer sont restées stables.")
        st.stop()
    response = requests.get(f"{url}/hours", params=site, headers=headers, timeout=10)
    response.raise_for_status()
    hours = response.json()["hours"]
    days = list(dict.fromkeys(stamp[:10] for stamp in hours))
    default = hours[-2] if len(hours) > 1 else hours[-1]
    left, right = st.columns(2)
    day = left.selectbox("Date du relevé", days, index=days.index(default[:10]),
                         format_func=lambda d: pd.Timestamp(d).strftime("%d/%m/%Y"))
    choices = [stamp for stamp in hours if stamp.startswith(day)]
    stamp = right.selectbox("Début de l’heure", choices,
                            index=choices.index(default) if default in choices else 0,
                            format_func=lambda s: s[11:])
    response = requests.post(f"{url}/predict", params=site, json={"timestamp": stamp}, headers=headers, timeout=10)
    response.raise_for_status()
    data = response.json()
    start = pd.Timestamp(stamp)
    end = start + timedelta(hours=1)
    st.subheader(f"{start:%d/%m/%Y} · {start:%H:%M} – {end:%H:%M}")
    forecast, actual, previous = st.columns([1.2, 1, 1])
    forecast.html(f'<div class="forecast-card"><p>Consommation prévue</p><strong>{energy(data["forecast"]).split()[0]}</strong><small>kWh</small></div>')
    actual.metric("Consommation mesurée", energy(data["actual"]), border=True)
    previous.metric("La veille à la même heure", energy(data["baseline"]), border=True)
    if data["actual"] is not None:
        gap = data["forecast"] - data["actual"]
        direction = "au-dessus" if gap >= 0 else "au-dessous"
        st.write(f"La prévision se situe **{energy(abs(gap))} {direction}** du relevé réel.")
    st.subheader("Consommation des 24 heures précédentes")
    series = pd.Series(data["history"], name="kWh")
    series.index = pd.to_datetime(series.index)
    frame = series.reindex(pd.date_range(start - timedelta(hours=24), periods=24, freq="h")).rename_axis("Heure").reset_index()
    chart = alt.Chart(frame).mark_line(color="#18736c", point=True, strokeWidth=3).encode(
        x=alt.X("Heure:T", title="Heure du relevé", axis=alt.Axis(format="%H:%M", tickCount=6)),
        y=alt.Y("kWh:Q", title="Consommation (kWh)", scale=alt.Scale(zero=True)),
        tooltip=[alt.Tooltip("Heure:T", format="%d/%m %H:%M"), alt.Tooltip("kWh:Q", format=".2f")],
    ).properties(height=235)
    st.altair_chart(chart, width="stretch")
except requests.RequestException:
    st.error("La prévision est temporairement indisponible. Rechargez la page pour réessayer.")
