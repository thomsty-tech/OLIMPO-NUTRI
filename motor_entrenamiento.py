RUTINAS_DB = {
    "Fuerza Gimnasio · Torso/Pierna (4 días)": {
        "entorno": "Gimnasio",
        "enfoque": "Fuerza e hipertrofia",
        "periodizacion": "Acumulación → Intensificación → Deload",
        "img": "https://images.unsplash.com/photo-1534438327276-14e5300c3a48?w=800",
        "ejercicios": [
            {"nombre": "Press banca ", "metodo": "Series rectas", "1rm_pct": 75, "rpe": 8, "series_base": 4, "reps_base": 8, "peso_base_kg": 50.0, "video_url": "https://www.youtube.com/results?search_query=press+banca+tecnica"},
            {"nombre": "Press en máquina", "metodo": "Series rectas", "1rm_pct": 75, "rpe": 8, "series_base": 4, "reps_base": 8, "peso_base_kg": 50.0, "video_url": "https://www.youtube.com/results?search_query=press+en+maquina+tecnica"},
            {"nombre": "Sentadilla libre", "metodo": "Sobrecarga progresiva", "1rm_pct": 75, "rpe": 8, "series_base": 4, "reps_base": 8, "peso_base_kg": 70.0, "video_url": "https://www.youtube.com/results?search_query=sentadilla+libre+tecnica"},
            {"nombre": "Remo con barra o polea ", "metodo": "Superserie", "1rm_pct": 70, "rpe": 8, "series_base": 3, "reps_base": 10, "peso_base_kg": 45.0, "video_url": "https://www.youtube.com/results?search_query=remo+con+barra+tecnica"},
            {"nombre": "Jalón al pecho ", "metodo": "Superserie", "1rm_pct": 70, "rpe": 8, "series_base": 3, "reps_base": 10, "peso_base_kg": 45.0, "video_url": "https://www.youtube.com/results?search_query=remo+con+barra+tecnica"},
            {"nombre": "Elevaciones laterales ", "metodo": "Serie descendente", "1rm_pct": 60, "rpe": 9, "series_base": 3, "reps_base": 15, "peso_base_kg": 10.0, "video_url": "https://www.youtube.com/results?search_query=elevaciones+laterales+tecnica"},
            {"nombre": "face pull", "metodo": "Serie descendente", "1rm_pct": 60, "rpe": 9, "series_base": 3, "reps_base": 15, "peso_base_kg": 10.0, "video_url": "https://www.youtube.com/results?search_query=elevaciones+laterales+tecnica"}
        ]
    },
    "Calistenia en Casa · Cuerpo Completo (3 días)": {
        "entorno": "Casa",
        "enfoque": "Calistenia y control corporal",
        "periodizacion": "Progresión de volumen y densidad",
        "img": "https://images.unsplash.com/photo-1571019613454-1cb2f99b2d8b?w=800",
        "ejercicios": [
            {"nombre": "Flexiones declinadas", "metodo": "Circuito", "1rm_pct": 70, "rpe": 8, "series_base": 4, "reps_base": 12, "peso_base_kg": 0.0, "video_url": "https://www.youtube.com/results?search_query=flexiones+progresion+calistenia"},
            {"nombre": "Sentadilla búlgara ", "metodo": "Sobrecarga progresiva", "1rm_pct": 72, "rpe": 8, "series_base": 4, "reps_base": 12, "peso_base_kg": 0.0, "video_url": "https://www.youtube.com/results?search_query=sentadilla+bulgara+tecnica"},
            {"nombre": "Dominadas ", "metodo": "Series rectas", "1rm_pct": 75, "rpe": 8, "series_base": 3, "reps_base": 8, "peso_base_kg": 0.0, "video_url": "https://www.youtube.com/results?search_query=remo+invertido+calistenia"},
            {"nombre": "Plancha abdominal ", "metodo": "Circuito", "1rm_pct": 65, "rpe": 7, "series_base": 3, "reps_base": 15, "peso_base_kg": 0.0, "video_url": "https://www.youtube.com/results?search_query=plancha+abdominal+tecnica"}
        ]
    },
    "Cardio e Intervalos · Resistencia (3 días)": {
        "entorno": "Aire libre / Casa",
        "enfoque": "Cardio zona 2 + HIIT",
        "periodizacion": "Base aeróbica → Intervalos",
        "img": "https://images.unsplash.com/photo-1538805060514-97d9cc17730c?w=800",
        "ejercicios": [
            {"nombre": "Cardio 30 minutos", "metodo": "Continuo","series_base": 1,"reps_base": 1, "peso_base_kg": 0.0, "video_url": "https://www.youtube.com/watch?v=QhuMeVnn_qU"},
            {"nombre": "Calistenia", "metodo": "Circuito HIIT","series_base": 1, "reps_base": 1,"peso_base_kg": 0.0, "video_url": "https://www.youtube.com/results?search_query=hiit+intervalos+principiantes"}
        ]
    }
}

ALTERNATIVAS_EJERCICIO = {
    "Press banca ": "Press banca",
    "Press en máquina": "Press en máquina",
    "Sentadilla libre": "Sentadilla libre",
    "Press banca": "press banca con mancuernas",
    "Remo con barra o polea": "Remo con mancuerna a un brazo",
    "Flexiones declinadas": "Press de pecho con banda elástica"
}


def calcular_prescripcion_ejercicio(ejercicio: dict, semana_num: int = 1, es_deload: bool = False) -> dict:
    series = int(ejercicio["series_base"])
    reps = int(ejercicio["reps_base"])
    peso = float(ejercicio["peso_base_kg"])

    if es_deload:
        series = max(2, series - 1)
        peso = round(peso * 0.75, 1)
        rpe_obj = max(5, int(ejercicio["rpe"]) - 2)
        nota = "Semana de descarga (deload) para recuperación"
    else:
        incremento_semana = max(0, semana_num - 1)
        reps = reps + min(4, incremento_semana)
        if peso > 0:
            peso = round(peso + (incremento_semana * 2.5), 1)
        rpe_obj = min(9, int(ejercicio["rpe"]) + (1 if incremento_semana >= 2 else 0))
        nota = f"Sobrecarga progresiva · Semana {semana_num}"

    return {
        "series": series,
        "reps": reps,
        "peso_kg": peso,
        "rpe": rpe_obj,
        "pct_1rm": ejercicio["1rm_pct"],
        "metodo": ejercicio["metodo"],
        "nota": nota,
        "video_url": ejercicio["video_url"]
    }