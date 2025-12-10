"""
Utilidades para manejo de archivos Excel.
Funciones para leer, escribir y manipular archivos .xlsx
"""

import os
import sys
import pandas as pd


def to_number(s):
    """
    Convierte un string a número (float).
    Maneja formatos como: S/100, $100, 1,000.50, 1.000,50
    
    Args:
        s: String o número a convertir
        
    Returns:
        float o None si no se puede convertir
    """
    if s is None:
        return None
    
    s = str(s).strip()
    if s == "":
        return None
    
    # Remover símbolos de moneda y espacios
    s = s.replace("S/", "").replace("s/", "").replace("$", "").replace(" ", "")
    
    # Detectar formato: si tiene tanto coma como punto
    if "," in s and "." in s:
        # El último separador es el decimal
        if s.rfind(",") > s.rfind("."):
            # Formato europeo: 1.000,50
            s = s.replace(".", "").replace(",", ".")
        else:
            # Formato americano: 1,000.50
            s = s.replace(",", "")
    elif "," in s and "." not in s:
        # Solo coma: asumir decimal
        s = s.replace(",", ".")
    elif s.count(".") > 1:
        # Múltiples puntos: asumir separador de miles
        parts = s.split(".")
        s = "".join(parts[:-1]) + "." + parts[-1]
    
    try:
        return float(s)
    except:
        return None


def read_excel_safe(filepath, dtype=None):
    """
    Lee un archivo Excel de forma segura.
    
    Args:
        filepath (str): Ruta del archivo
        dtype (dict): Tipos de datos para columnas específicas
        
    Returns:
        pandas.DataFrame o DataFrame vacío si hay error
    """
    try:
        if dtype:
            df = pd.read_excel(filepath, dtype=dtype)
        else:
            df = pd.read_excel(filepath)
        return df
    except FileNotFoundError:
        return pd.DataFrame()
    except Exception as e:
        print(f"Error leyendo {filepath}: {e}")
        return pd.DataFrame()


def write_excel_safe(df, filepath, columns=None):
    """
    Escribe un DataFrame a Excel de forma segura.
    
    Args:
        df (pandas.DataFrame): DataFrame a escribir
        filepath (str): Ruta del archivo
        columns (list): Orden específico de columnas (opcional)
        
    Returns:
        bool: True si se escribió correctamente
    """
    try:
        if columns:
            df = df.reindex(columns=columns)
        df.to_excel(filepath, index=False)
        return True
    except Exception as e:
        print(f"Error escribiendo {filepath}: {e}")
        return False


def append_rows_to_excel(filepath, new_rows, headers):
    """
    Agrega filas a un archivo Excel existente.
    
    Args:
        filepath (str): Ruta del archivo
        new_rows (list): Lista de diccionarios con las filas
        headers (list): Headers esperados
        
    Returns:
        bool: True si se agregó correctamente
    """
    try:
        # Leer archivo existente o crear vacío
        if os.path.exists(filepath):
            df_exist = pd.read_excel(filepath)
        else:
            df_exist = pd.DataFrame(columns=headers)
        
        df_exist = df_exist.reindex(columns=headers)
        
        # Crear DataFrame con nuevas filas
        df_new = pd.DataFrame(new_rows, columns=headers)
        
        # Convertir columnas numéricas
        for col in ("CANTIDAD", "PRECIO UNITARIO", "PRECIO TOTAL"):
            if col in df_new.columns:
                df_new[col] = pd.to_numeric(df_new[col], errors="coerce").fillna(0)
        
        # Concatenar
        df_out = pd.concat([df_exist, df_new], ignore_index=True)
        
        # Guardar
        df_out.to_excel(filepath, index=False)
        return True
        
    except Exception as e:
        print(f"Error agregando filas a {filepath}: {e}")
        return False


def list_excel_files(directory):
    """
    Lista todos los archivos .xlsx en un directorio.
    
    Args:
        directory (str): Ruta del directorio
        
    Returns:
        list: Lista de nombres de archivos ordenados
    """
    try:
        if not os.path.exists(directory):
            return []
        
        files = [f for f in os.listdir(directory) if f.lower().endswith(".xlsx")]
        files.sort()
        return files
    except Exception as e:
        print(f"Error listando archivos en {directory}: {e}")
        return []


def open_file_with_default_app(path):
    """
    Abre un archivo o directorio con la aplicación predeterminada del sistema.
    
    Args:
        path (str): Ruta del archivo o directorio
        
    Returns:
        bool: True si se abrió correctamente
    """
    try:
        if sys.platform.startswith("win"):
            os.startfile(path)
        elif sys.platform.startswith("darwin"):
            os.system(f'open "{path}"')
        else:
            os.system(f'xdg-open "{path}"')
        return True
    except Exception as e:
        print(f"Error abriendo {path}: {e}")
        return False


def create_excel_if_not_exists(filepath, columns):
    """
    Crea un archivo Excel vacío si no existe.
    
    Args:
        filepath (str): Ruta del archivo
        columns (list): Columnas del archivo
        
    Returns:
        bool: True si se creó o ya existía
    """
    try:
        if not os.path.exists(filepath):
            df = pd.DataFrame(columns=columns)
            df.to_excel(filepath, index=False)
        return True
    except Exception as e:
        print(f"Error creando {filepath}: {e}")
        return False


def normalize_dataframe_columns(df, column_types):
    """
    Normaliza columnas de un DataFrame según tipos especificados.
    
    Args:
        df (pandas.DataFrame): DataFrame a normalizar
        column_types (dict): Diccionario {columna: tipo}
            Tipos soportados: 'str', 'float', 'int', 'upper', 'lower'
        
    Returns:
        pandas.DataFrame: DataFrame normalizado
    """
    df_copy = df.copy()
    
    for col, col_type in column_types.items():
        if col not in df_copy.columns:
            continue
        
        if col_type == 'str':
            df_copy[col] = df_copy[col].astype(str).str.strip()
        elif col_type == 'upper':
            df_copy[col] = df_copy[col].astype(str).str.upper().str.strip()
        elif col_type == 'lower':
            df_copy[col] = df_copy[col].astype(str).str.lower().str.strip()
        elif col_type == 'float':
            df_copy[col] = pd.to_numeric(df_copy[col], errors='coerce').fillna(0.0)
        elif col_type == 'int':
            df_copy[col] = pd.to_numeric(df_copy[col], errors='coerce').fillna(0).astype(int)
    
    return df_copy