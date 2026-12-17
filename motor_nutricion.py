import pandas as pd


RECETAS_DB = [
    {
        "id": "des_1",
        "momento": "DESAYUNO",
        "titulo": "Bagel pequeño tostado con queso crema",
        "extra": "+ Jugo de frutas",
        "dieta": ["Estándar", "Omnívora", "Vegetariana"],
        "tiempo_min": 10,
        "presupuesto": "$$",
        "complejidad": "Baja",
        "kcal": 342, "p": 14, "g": 11, "c": 46, "f": 4,
        "ingredientes_base": ["pan integral", "queso crema", "jugo de naranja"],
        "img": "https://images.unsplash.com/photo-1509440159596-0249088772ff?w=300",
        "ingredientes": [
            {"nombre": "Bagel o pan integral", "cantidad": 85, "unidad": "g", "categoria": "Cereales y carbohidratos"},
            {"nombre": "Queso crema", "cantidad": 35, "unidad": "g", "categoria": "Lácteos y huevos"},
            {"nombre": "Jugo de naranja", "cantidad": 200, "unidad": "ml", "categoria": "Frutas y jugos"}
        ]
    },
    {
        "id": "des_2",
        "momento": "DESAYUNO",
        "titulo": "Avena proteica con banano y canela",
        "extra": "+ 2 huevos revueltos",
        "dieta": ["Estándar", "Omnívora", "Alta proteína", "Vegetariana"],
        "tiempo_min": 12,
        "presupuesto": "$",
        "complejidad": "Baja",
        "kcal": 380, "p": 24, "g": 12, "c": 44, "f": 6,
        "ingredientes_base": ["avena", "huevo", "banano"],
        "img": "https://images.unsplash.com/photo-1517673132405-a56a62b18caf?w=300",
        "ingredientes": [
            {"nombre": "Avena en hojuelas", "cantidad": 60, "unidad": "g", "categoria": "Cereales y carbohidratos"},
            {"nombre": "Huevo", "cantidad": 100, "unidad": "g", "categoria": "Lácteos y huevos"},
            {"nombre": "Banano", "cantidad": 110, "unidad": "g", "categoria": "Frutas y jugos"}
        ]
    },
    {
        "id": "des_3",
        "momento": "DESAYUNO",
        "titulo": "Tofu revuelto con espinacas y palta",
        "extra": "+ Pan de masa madre",
        "dieta": ["Vegana", "Vegetariana", "Plant-based", "Alta proteína"],
        "tiempo_min": 15,
        "presupuesto": "$$",
        "complejidad": "Media",
        "kcal": 360, "p": 22, "g": 16, "c": 30, "f": 7,
        "ingredientes_base": ["tofu", "espinacas", "palta", "pan"],
        "img": "https://images.unsplash.com/photo-1525351484163-7529414344d8?w=300",
        "ingredientes": [
            {"nombre": "Tofu firme", "cantidad": 140, "unidad": "g", "categoria": "Verduras y hortalizas"},
            {"nombre": "Espinacas", "cantidad": 50, "unidad": "g", "categoria": "Verduras y hortalizas"},
            {"nombre": "Aguacate / palta", "cantidad": 60, "unidad": "g", "categoria": "Frutas y jugos"}
        ]
    },
    {
        "id": "alm_1",
        "momento": "ALMUERZO",
        "titulo": "Muslos de pollo con champiñones",
        "extra": "+ Lentejas + Ensalada griega de pepino y feta",
        "dieta": ["Estándar", "Omnívora", "Alta proteína", "Paleo"],
        "tiempo_min": 25,
        "presupuesto": "$$",
        "complejidad": "Media",
        "kcal": 532, "p": 38, "g": 18, "c": 52, "f": 9,
        "ingredientes_base": ["pollo", "champiñones", "lentejas", "pepino", "queso feta"],
        "img": "https://images.unsplash.com/photo-1598103442097-8b74394b95c6?w=300",
        "ingredientes": [
            {"nombre": "Pollo", "cantidad": 160, "unidad": "g", "categoria": "Carnes y proteínas"},
            {"nombre": "Champiñones", "cantidad": 100, "unidad": "g", "categoria": "Verduras y hortalizas"},
            {"nombre": "Lentejas cocidas", "cantidad": 120, "unidad": "g", "categoria": "Cereales y carbohidratos"}
        ]
    },
    {
        "id": "alm_2",
        "momento": "ALMUERZO",
        "titulo": "Salmón o pescado al horno con espárragos",
        "extra": "+ Arroz jazmín o camote asado",
        "dieta": ["Pescetariana", "Alta proteína", "Low carb", "Keto"],
        "tiempo_min": 20,
        "presupuesto": "$$$",
        "complejidad": "Media",
        "kcal": 510, "p": 36, "g": 22, "c": 38, "f": 6,
        "ingredientes_base": ["pescado", "salmón", "espárragos", "arroz"],
        "img": "https://images.unsplash.com/photo-1467003909585-2f8a72700288?w=300",
        "ingredientes": [
            {"nombre": "Filete de pescado / salmón", "cantidad": 160, "unidad": "g", "categoria": "Carnes y proteínas"},
            {"nombre": "Verduras verdes", "cantidad": 150, "unidad": "g", "categoria": "Verduras y hortalizas"},
            {"nombre": "Arroz", "cantidad": 70, "unidad": "g", "categoria": "Cereales y carbohidratos"}
        ]
    },
    {
        "id": "cen_1",
        "momento": "CENA",
        "titulo": "Bocados de filete teriyaki",
        "extra": "+ Coles de Bruselas asadas + Cuscús",
        "dieta": ["Estándar", "Omnívora", "Alta proteína"],
        "tiempo_min": 20,
        "presupuesto": "$$$",
        "complejidad": "Media",
        "kcal": 351, "p": 31, "g": 12, "c": 30, "f": 5,
        "ingredientes_base": ["carne", "res", "coles", "cuscús"],
        "img": "https://images.unsplash.com/photo-1544025162-d76694265947?w=300",
        "ingredientes": [
            {"nombre": "Carne magra", "cantidad": 140, "unidad": "g", "categoria": "Carnes y proteínas"},
            {"nombre": "Verduras asadas", "cantidad": 130, "unidad": "g", "categoria": "Verduras y hortalizas"},
            {"nombre": "Cuscús o arroz", "cantidad": 60, "unidad": "g", "categoria": "Cereales y carbohidratos"}
        ]
    },
    {
        "id": "cen_2",
        "momento": "CENA",
        "titulo": "Ensalada mediterránea proteica",
        "extra": "+ Huevo cocido, espinacas y tomate",
        "dieta": ["Estándar", "Omnívora", "Vegetariana", "Low carb", "Keto"],
        "tiempo_min": 12,
        "presupuesto": "$",
        "complejidad": "Baja",
        "kcal": 340, "p": 24, "g": 18, "c": 18, "f": 6,
        "ingredientes_base": ["tomates", "espinacas", "huevo"],
        "img": "https://images.unsplash.com/photo-1512621776951-a57141f2eefd?w=300",
        "ingredientes": [
            {"nombre": "Tomates", "cantidad": 150, "unidad": "g", "categoria": "Verduras y hortalizas"},
            {"nombre": "Espinacas", "cantidad": 60, "unidad": "g", "categoria": "Verduras y hortalizas"},
            {"nombre": "Huevo cocido", "cantidad": 100, "unidad": "g", "categoria": "Lácteos y huevos"}
        ]
    },
    {
        "id": "mer_1",
        "momento": "MERIENDAS",
        "titulo": "Bowl de cheesecake proteico de arándanos y chía",
        "extra": "+ Mezcla de frutos secos (trail mix)",
        "dieta": ["Estándar", "Omnívora", "Vegetariana", "Alta proteína"],
        "tiempo_min": 8,
        "presupuesto": "$$",
        "complejidad": "Baja",
        "kcal": 332, "p": 22, "g": 14, "c": 28, "f": 7,
        "ingredientes_base": ["arándanos", "chía", "frutos secos", "yogur"],
        "img": "https://images.unsplash.com/photo-1488477181946-6428a0291777?w=300",
        "ingredientes": [
            {"nombre": "Arándanos", "cantidad": 100, "unidad": "g", "categoria": "Frutas y jugos"},
            {"nombre": "Frutos secos", "cantidad": 25, "unidad": "g", "categoria": "Frutas y jugos"},
            {"nombre": "Yogur o queso fresco", "cantidad": 150, "unidad": "g", "categoria": "Lácteos y huevos"}
        ]
    }
]


def calcular_macros_adaptativos(
    edad: int,
    estatura_cm: float,
    peso_kg: float,
    sexo: str,
    actividad: str,
    objetivo: str,
    ajuste_progreso_kcal: int = 0,
    estrategia_macros: str = "Equilibrado",
    dia_semana_idx: int = 0
) -> dict:
    tmb = (10 * peso_kg) + (6.25 * estatura_cm) - (5 * edad) + (-161 if sexo == "Mujer" else 5)
    factores = {
        "Sedentaria": 1.2, "Sedentario": 1.2,
        "Ligera": 1.375,
        "Moderada": 1.55,
        "Intensa": 1.725
    }
    gasto = tmb * factores.get(actividad, 1.2)
    if objetivo in ["Reducir grasa", "Perder grasa"]:
        kcal_base = gasto - 350
    elif objetivo in ["Ganar masa", "Ganar músculo"]:
        kcal_base = gasto + 300
    else:
        kcal_base = gasto

    kcal = max(1200, round(kcal_base + ajuste_progreso_kcal))

    # Porcentajes base o carb cycling (días altos en entreno vs días bajos)
    p_pct, g_pct, c_pct = 0.25, 0.35, 0.40
    if estrategia_macros == "Alta proteína":
        p_pct, g_pct, c_pct = 0.35, 0.30, 0.35
    elif estrategia_macros == "Keto / Low Carb":
        p_pct, g_pct, c_pct = 0.30, 0.55, 0.15
    elif estrategia_macros == "Carb Cycling":
        if dia_semana_idx in [0, 2, 4]:  # Días de carga
            p_pct, g_pct, c_pct = 0.25, 0.25, 0.50
        else:  # Días moderados/bajos en carbos
            p_pct, g_pct, c_pct = 0.32, 0.43, 0.25

    prot_g = round((kcal * p_pct) / 4)
    gras_g = round((kcal * g_pct) / 9)
    carb_g = round((kcal * c_pct) / 4)

    est_m = estatura_cm / 100
    p_min = round(18.5 * (est_m ** 2))
    p_max = round(24.9 * (est_m ** 2))

    return {
        "kcal": kcal,
        "proteina_g": prot_g,
        "grasa_g": gras_g,
        "carbos_g": carb_g,
        "fibra_g": 25,
        "peso_saludable": f"{p_min} - {p_max} kg"
    }


def sugerir_ajuste_por_peso(pesos_registrados: list[float], objetivo: str) -> int:
    if len(pesos_registrados) < 2:
        return 0
    delta = pesos_registrados[-1] - pesos_registrados[0]
    if objetivo in ["Reducir grasa", "Perder grasa"] and delta >= 0.3:
        return -150
    if objetivo in ["Ganar masa", "Ganar músculo"] and delta <= -0.3:
        return 150
    return 0


def filtrar_recetas(
    momento: str,
    recetas_custom: list[dict],
    dieta: str = "Omnívora",
    restricciones: str = "Ninguna",
    tiempo_max: int = 60,
    presupuesto: str = "$$$$",
    presupuesto_max: float | None = None,
    comidas_dia: int = 4
) -> list[dict]:
    base_mom = [r for r in RECETAS_DB if r["momento"] == momento] + [
        r for r in recetas_custom if r["momento"] == momento
    ]
    if not base_mom:
        return RECETAS_DB[:1]

    excluidos = [x.strip().lower() for x in (restricciones or "").split(",") if x.strip() and x.strip().lower() != "ninguna"]
    filtradas = []

    for r in base_mom:
        dietas_r = [d.lower() for d in r.get("dieta", ["Omnívora"])]
        if dieta.lower() != "omnívora" and dieta.lower() not in dietas_r and "omnívora" not in dietas_r:
            continue
        if r.get("tiempo_min", 20) > tiempo_max:
            continue
        texto_receta = (r.get("titulo", "") + " " + " ".join(r.get("ingredientes_base", []))).lower()
        if any(ex in texto_receta for ex in excluidos):
            continue
        filtradas.append(r)

    if not filtradas:
        filtradas = base_mom

    if presupuesto_max is not None and presupuesto_max > 0:
        costo_estimado_comida = {"$": 2.5, "$$": 4.5, "$$$": 7.5, "$$$$": 11.5}
        tope_por_comida = float(presupuesto_max) / max(1, int(comidas_dia))
        ajustadas = [
            r for r in filtradas
            if costo_estimado_comida.get(r.get("presupuesto", "$$"), 4.5) <= tope_por_comida
        ]
        if ajustadas:
            filtradas = ajustadas
        else:
            # Si el presupuesto es muy ajustado, prioriza las opciones más económicas disponibles
            filtradas = sorted(
                filtradas,
                key=lambda r: costo_estimado_comida.get(r.get("presupuesto", "$$"), 4.5)
            )

    return filtradas


def escalar_ingredientes(ingredientes: list[dict], porciones: float = 1.0) -> list[dict]:
    out = []
    for ing in ingredientes:
        cant = round(float(ing["cantidad"]) * float(porciones), 1)
        if cant.is_integer():
            cant = int(cant)
        out.append({
            "nombre": ing["nombre"],
            "cantidad": cant,
            "unidad": ing["unidad"],
            "categoria": ing["categoria"],
            "comprado": bool(ing.get("comprado", False))
        })
    return out


def consolidar_lista_compras(lista_actual: list[dict], nuevos_items: list[dict]) -> list[dict]:
    resultado = [dict(x) for x in lista_actual]
    for ing in nuevos_items:
        encontrado = False
        for item in resultado:
            if item["nombre"].strip().lower() == ing["nombre"].strip().lower() and item["unidad"] == ing["unidad"]:
                item["cantidad"] = round(float(item["cantidad"]) + float(ing["cantidad"]), 1)
                if float(item["cantidad"]).is_integer():
                    item["cantidad"] = int(float(item["cantidad"]))
                encontrado = True
                break
        if not encontrado:
            resultado.append({
                "nombre": ing["nombre"],
                "cantidad": ing["cantidad"],
                "unidad": ing["unidad"],
                "categoria": ing["categoria"],
                "comprado": False
            })
    return resultado


def lista_a_texto_resumen(lista_items: list[dict]) -> str:
    if not lista_items:
        return "Lista de compras vacía."
    df = pd.DataFrame(lista_items)
    lineas = ["LISTA DE COMPRAS - MYFOODPLAN", "=" * 32]
    for cat, sub in df.groupby("categoria"):
        lineas.append(f"\n[{cat}]")
        for _, row in sub.iterrows():
            marca = "[x]" if row["comprado"] else "[ ]"
            lineas.append(f"{marca} {row['nombre']}: {row['cantidad']} {row['unidad']}")
    return "\n".join(lineas)
def consolidar_restricciones(sel_list: list[str], extra_txt: str) -> list[str]:
    extras = [x.strip() for x in (extra_txt or "").split(",") if x.strip()]
    out = []
    for item in list(sel_list or []) + extras:
        if item.lower() not in [y.lower() for y in out]:
            out.append(item)
    return out