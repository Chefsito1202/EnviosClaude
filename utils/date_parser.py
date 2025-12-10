"""
Parser inteligente de fechas con tolerancia a errores.
Soporta múltiples formatos: dd/mm/yy, dd de mes, dd-mm-yy, etc.
"""

import re
from datetime import datetime
from utils.fuzzy_matching import fuzzy_match


# Mapeo de nombres de meses (con variaciones comunes)
MESES = {
    'enero': 1, 'ene': 1,
    'febrero': 2, 'feb': 2,
    'marzo': 3, 'mar': 3,
    'abril': 4, 'abr': 4,
    'mayo': 5, 'may': 5,
    'junio': 6, 'jun': 6,
    'julio': 7, 'jul': 7,
    'agosto': 8, 'ago': 8, 'agos': 8,
    'septiembre': 9, 'sep': 9, 'sept': 9, 'setiembre': 9,
    'octubre': 10, 'oct': 10,
    'noviembre': 11, 'nov': 11,
    'diciembre': 12, 'dic': 12, 'dciembre': 12, 'dicembre': 12
}


def normalize_date_string(date_str):
    """
    Normaliza un string de fecha eliminando espacios extra y caracteres raros.
    
    Args:
        date_str (str): String de fecha
        
    Returns:
        str: String normalizado
    """
    if not date_str:
        return ""
    
    # Convertir a minúsculas y quitar espacios extra
    s = str(date_str).lower().strip()
    
    # Quitar múltiples espacios
    s = re.sub(r'\s+', ' ', s)
    
    return s


def parse_numeric_date(date_str):
    """
    Parsea fechas numéricas: dd/mm/yy, dd-mm-yy, dd.mm.yy, etc.
    Tolera espacios: "3 /12 / 25" → "03/12/2025"
    
    Args:
        date_str (str): String de fecha
        
    Returns:
        str: Fecha en formato dd/mm/yyyy o None
    """
    # Quitar espacios alrededor de separadores
    s = re.sub(r'\s*([/\-\.])\s*', r'\1', date_str)
    
    # Intentar extraer números: dd/mm/yy o dd/mm/yyyy
    # Patrón: 1-2 dígitos + separador + 1-2 dígitos + separador + 2-4 dígitos
    pattern = r'(\d{1,2})[/\-\.](\d{1,2})[/\-\.](\d{2,4})'
    match = re.search(pattern, s)
    
    if not match:
        return None
    
    day = int(match.group(1))
    month = int(match.group(2))
    year = int(match.group(3))
    
    # Validar rangos
    if not (1 <= day <= 31):
        return None
    if not (1 <= month <= 12):
        return None
    
    # Convertir año de 2 dígitos a 4 dígitos
    if year < 100:
        # Asumimos que 00-49 es 2000-2049, y 50-99 es 1950-1999
        if year < 50:
            year += 2000
        else:
            year += 1900
    
    # Formatear con ceros a la izquierda
    return f"{day:02d}/{month:02d}/{year:04d}"


def parse_text_date(date_str):
    """
    Parsea fechas en texto: "3 de diciembre", "12 de dic", etc.
    Tolera errores ortográficos en nombres de meses.
    
    Args:
        date_str (str): String de fecha
        
    Returns:
        str: Fecha en formato dd/mm/yyyy o None
    """
    s = normalize_date_string(date_str)
    
    # Patrón: número + "de" (opcional) + mes
    # Ejemplos: "3 de diciembre", "12 dic", "5 de dciembre"
    pattern = r'(\d{1,2})\s+(?:de\s+)?([a-záéíóúñ]+)'
    match = re.search(pattern, s)
    
    if not match:
        return None
    
    day = int(match.group(1))
    mes_str = match.group(2).strip()
    
    # Validar día
    if not (1 <= day <= 31):
        return None
    
    # Buscar mes con fuzzy matching
    month = None
    
    # Primero intentar coincidencia exacta
    if mes_str in MESES:
        month = MESES[mes_str]
    else:
        # Fuzzy matching con nombres de meses
        matched_mes, ratio = fuzzy_match(
            mes_str, 
            list(MESES.keys()), 
            threshold=0.70
        )
        if matched_mes:
            month = MESES[matched_mes]
            print(f"DateParser: Mes fuzzy match: '{mes_str}' -> '{matched_mes}' (ratio: {ratio:.2f})")
    
    if month is None:
        return None
    
    # Usar año actual
    year = datetime.now().year
    
    return f"{day:02d}/{month:02d}/{year:04d}"


def parse_date_smart(date_str):
    """
    Parser inteligente de fechas que intenta múltiples formatos.
    
    Soporta:
    - Fechas numéricas: "3/12/25", "03/12/2025", "3-12-25", "3.12.25"
    - Con espacios: "3 /12 / 25", "3 / 12 /25"
    - Fechas en texto: "3 de diciembre", "12 de dic", "5 dciembre"
    - Con errores: "3 de dcembre", "12 de diciemre"
    
    Args:
        date_str (str): String de fecha
        
    Returns:
        str: Fecha en formato dd/mm/yyyy o fecha actual si no se puede parsear
    """
    if not date_str or not str(date_str).strip():
        # Si no hay fecha, usar hoy
        return datetime.now().strftime("%d/%m/%Y")
    
    s = normalize_date_string(date_str)
    
    # Intento 1: Fecha numérica
    result = parse_numeric_date(s)
    if result:
        return result
    
    # Intento 2: Fecha en texto
    result = parse_text_date(s)
    if result:
        return result
    
    # Si todo falla, usar fecha actual
    print(f"⚠️ DateParser: No se pudo parsear '{date_str}', usando fecha actual")
    return datetime.now().strftime("%d/%m/%Y")


def validate_date(date_str):
    """
    Valida que una fecha sea válida.
    
    Args:
        date_str (str): Fecha en formato dd/mm/yyyy
        
    Returns:
        bool: True si es válida
    """
    if not date_str:
        return False
    
    try:
        datetime.strptime(date_str, "%d/%m/%Y")
        return True
    except:
        return False


# ============== TESTS ==============
def test_date_parser():
    """Tests del parser de fechas."""
    test_cases = [
        # Fechas numéricas
        ("3/12/25", "03/12/2025"),
        ("03/12/25", "03/12/2025"),
        ("3/12/2025", "03/12/2025"),
        ("3-12-25", "03/12/2025"),
        ("3.12.25", "03/12/2025"),
        ("3 /12 / 25", "03/12/2025"),
        ("3 / 12 /25", "03/12/2025"),
        
        # Fechas en texto
        ("3 de diciembre", f"03/12/{datetime.now().year}"),
        ("12 de dic", f"12/12/{datetime.now().year}"),
        ("5 diciembre", f"05/12/{datetime.now().year}"),
        ("15 de enero", f"15/01/{datetime.now().year}"),
        
        # Con errores ortográficos
        ("3 de dciembre", f"03/12/{datetime.now().year}"),
        ("12 de diciemre", f"12/12/{datetime.now().year}"),
        ("5 de dcembre", f"05/12/{datetime.now().year}"),
    ]
    
    print("\n" + "="*60)
    print("TESTS DEL PARSER DE FECHAS")
    print("="*60)
    
    passed = 0
    failed = 0
    
    for input_date, expected in test_cases:
        result = parse_date_smart(input_date)
        status = "✓" if result == expected else "✗"
        
        if result == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"{status} '{input_date}' → '{result}' (esperado: '{expected}')")
    
    print(f"\n{passed} pasaron, {failed} fallaron")
    print("="*60 + "\n")


if __name__ == "__main__":
    test_date_parser()