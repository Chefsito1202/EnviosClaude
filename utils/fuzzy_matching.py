"""
Utilidades para fuzzy matching (coincidencia aproximada).
Maneja errores ortográficos en alias, unidades, claves, etc.
"""

import difflib
import re


def normalize_text(text):
    """
    Normaliza un texto: minúsculas, sin espacios extra.
    
    Args:
        text (str): Texto a normalizar
        
    Returns:
        str: Texto normalizado
    """
    if not isinstance(text, str):
        text = str(text)
    
    text = text.lower().strip()
    text = re.sub(r'\s+', ' ', text)
    return text


def fuzzy_match(input_str, candidates, threshold=0.75):
    """
    Busca la mejor coincidencia aproximada de un string en una lista.
    
    Args:
        input_str (str): String a buscar
        candidates (list): Lista de candidatos
        threshold (float): Umbral mínimo de similitud (0.0 a 1.0)
        
    Returns:
        tuple: (matched_string, similarity_ratio) o (None, 0.0) si no hay match
    """
    if not input_str or not candidates:
        return None, 0.0
    
    input_normalized = normalize_text(input_str)
    candidates_normalized = [normalize_text(c) for c in candidates]
    
    # Coincidencia exacta primero
    if input_normalized in candidates_normalized:
        idx = candidates_normalized.index(input_normalized)
        return candidates[idx], 1.0
    
    # Fuzzy matching
    best_ratio = 0.0
    best_match = None
    
    for i, candidate_norm in enumerate(candidates_normalized):
        ratio = difflib.SequenceMatcher(None, input_normalized, candidate_norm).ratio()
        if ratio > best_ratio and ratio >= threshold:
            best_ratio = ratio
            best_match = candidates[i]
    
    return best_match, best_ratio


def fuzzy_match_with_plurals(input_str, candidates, threshold=0.75):
    """
    Fuzzy matching con tolerancia a plurales (S, ES).
    
    Args:
        input_str (str): String a buscar
        candidates (list): Lista de candidatos
        threshold (float): Umbral mínimo de similitud
        
    Returns:
        tuple: (matched_string, similarity_ratio) o (None, 0.0)
    """
    # 1. Intentar coincidencia directa
    match, ratio = fuzzy_match(input_str, candidates, threshold)
    if match:
        return match, ratio
    
    input_norm = normalize_text(input_str).upper()
    candidates_upper = [c.upper() for c in candidates]
    
    # 2. Variaciones de plural simple (S)
    if input_norm.endswith('S') and len(input_norm) > 1:
        singular = input_norm[:-1]
        if singular in candidates_upper:
            idx = candidates_upper.index(singular)
            return candidates[idx], 0.95
    else:
        plural = input_norm + 'S'
        if plural in candidates_upper:
            idx = candidates_upper.index(plural)
            return candidates[idx], 0.95
    
    # 3. Variaciones de plural complejo (ES)
    if input_norm.endswith('ES') and len(input_norm) > 2:
        singular_es = input_norm[:-2]
        if singular_es in candidates_upper:
            idx = candidates_upper.index(singular_es)
            return candidates[idx], 0.95
    
    return None, 0.0


def get_close_matches_ranked(word, possibilities, n=5, cutoff=0.6):
    """
    Similar a difflib.get_close_matches pero retorna también los ratios.
    
    Args:
        word (str): Palabra a buscar
        possibilities (list): Lista de posibilidades
        n (int): Número máximo de resultados
        cutoff (float): Umbral mínimo
        
    Returns:
        list: Lista de tuplas (match, ratio) ordenadas por ratio descendente
    """
    if not word or not possibilities:
        return []
    
    word_norm = normalize_text(word)
    
    results = []
    for possibility in possibilities:
        poss_norm = normalize_text(possibility)
        ratio = difflib.SequenceMatcher(None, word_norm, poss_norm).ratio()
        if ratio >= cutoff:
            results.append((possibility, ratio))
    
    # Ordenar por ratio descendente
    results.sort(key=lambda x: x[1], reverse=True)
    
    return results[:n]


def normalize_separators(text):
    """
    Normaliza separadores de clave:valor (tolera :, ;, .)
    
    Args:
        text (str): Texto con separadores
        
    Returns:
        str: Texto con separadores normalizados a ':'
    """
    # Reemplazar ; o . seguidos de espacio por :
    text = re.sub(r'\s*[;\.]\s*(?=\s)', ' : ', text)
    return text