"""
Gestor de Ventas V2 - Con sistema de estados completo.
Estados: COTIZADA → VALIDADA → PENDIENTE/ENTREGADA → CANCELADA
"""

import os
import uuid
import pandas as pd
from datetime import datetime

from config.settings import projects_dir_for
from utils.excel_utils import read_excel_safe, write_excel_safe
from utils.file_lock import FileLock


# Estados posibles de una venta
class EstadoVenta:
    COTIZADA = "COTIZADA"        # Creada, editable
    VALIDADA = "VALIDADA"        # Bloqueada, lista para entrega
    PENDIENTE = "PENDIENTE"      # Entrega parcial en proceso
    ENTREGADA = "ENTREGADA"      # Completada, stock descontado
    CANCELADA = "CANCELADA"      # Anulada


# Headers actualizados con nuevas columnas
VENTAS_V2_HEADERS = [
    "ID_VENTA",           # UUID único
    "FECHA",              # Fecha de creación
    "VENDEDOR",
    "CLIENTE",
    "RUC",
    "DIRECCIÓN",
    "IMPORTE",
    "STATUS",             # Estado actual
    "BLOQUEADA",          # True/False
    "FORMA DE PAGO",
    "EFECTIVO",
    "DEPÓSITO",
    "DEBE",
    "FECHA_VALIDACION",   # Cuándo se validó
    "FECHA_ENTREGA",      # Cuándo se entregó completamente
    "SINCRONIZADO"        # Para cobranza
]

# Headers para detalle de productos por venta
VENTA_DETALLE_HEADERS = [
    "ID_VENTA",
    "ID_PRODUCTO",
    "PRODUCTO",
    "CANTIDAD_PEDIDA",
    "CANTIDAD_ENTREGADA",
    "CANTIDAD_PENDIENTE",
    "UNIDAD",
    "PRECIO_UNITARIO",
    "PRECIO_TOTAL"
]


class VentasManagerV2:
    """
    Gestor de ventas con sistema de estados completo.
    """
    
    def __init__(self, project_name):
        """
        Args:
            project_name (str): Nombre del proyecto (ej. 'MARZO_2025')
        """
        self.project_name = project_name
        self.ventas_file = self._get_ventas_filepath()
        self.detalle_file = self._get_detalle_filepath()
        self._ensure_files_exist()
    
    def _get_ventas_filepath(self):
        """Retorna la ruta del archivo de ventas (resumen)."""
        return os.path.join(
            projects_dir_for("salidas"), 
            f"VENTAS_{self.project_name}.xlsx"
        )
    
    def _get_detalle_filepath(self):
        """Retorna la ruta del archivo de detalle de productos."""
        return os.path.join(
            projects_dir_for("salidas"), 
            f"VENTAS_DETALLE_{self.project_name}.xlsx"
        )
    
    def _ensure_files_exist(self):
        """Crea los archivos si no existen."""
        if not os.path.exists(self.ventas_file):
            df = pd.DataFrame(columns=VENTAS_V2_HEADERS)
            write_excel_safe(df, self.ventas_file, columns=VENTAS_V2_HEADERS)
        
        if not os.path.exists(self.detalle_file):
            df = pd.DataFrame(columns=VENTA_DETALLE_HEADERS)
            write_excel_safe(df, self.detalle_file, columns=VENTA_DETALLE_HEADERS)
    
    def crear_cotizacion(self, venta_data, productos):
        """
        Crea una nueva cotización (estado COTIZADA).
        
        Args:
            venta_data (dict): Datos de la venta (vendedor, cliente, etc.)
            productos (list): Lista de dicts con productos
            
        Returns:
            tuple: (success: bool, id_venta: str, message: str)
        """
        try:
            # Generar ID único
            id_venta = f"V{uuid.uuid4().hex[:8].upper()}"
            
            # Calcular importe total
            importe = sum(p['cantidad'] * p['precio_unitario'] for p in productos)
            
            # Preparar registro de venta
            nueva_venta = {
                "ID_VENTA": id_venta,
                "FECHA": venta_data.get('fecha', datetime.now().strftime("%d/%m/%Y")),
                "VENDEDOR": venta_data.get('vendedor', ''),
                "CLIENTE": venta_data.get('cliente', ''),
                "RUC": venta_data.get('ruc', ''),
                "DIRECCIÓN": venta_data.get('direccion', ''),
                "IMPORTE": round(importe, 2),
                "STATUS": EstadoVenta.COTIZADA,
                "BLOQUEADA": False,
                "FORMA DE PAGO": venta_data.get('forma_pago', ''),
                "EFECTIVO": '',
                "DEPÓSITO": '',
                "DEBE": '',
                "FECHA_VALIDACION": '',
                "FECHA_ENTREGA": '',
                "SINCRONIZADO": ''
            }
            
            # Preparar detalle de productos
            detalles = []
            for prod in productos:
                detalle = {
                    "ID_VENTA": id_venta,
                    "ID_PRODUCTO": prod.get('id_producto', ''),
                    "PRODUCTO": prod.get('producto', ''),
                    "CANTIDAD_PEDIDA": prod['cantidad'],
                    "CANTIDAD_ENTREGADA": 0,
                    "CANTIDAD_PENDIENTE": prod['cantidad'],
                    "UNIDAD": prod.get('unidad', ''),
                    "PRECIO_UNITARIO": prod['precio_unitario'],
                    "PRECIO_TOTAL": round(prod['cantidad'] * prod['precio_unitario'], 2)
                }
                detalles.append(detalle)
            
            # Guardar con lock
            with FileLock(self.ventas_file):
                df_ventas = read_excel_safe(self.ventas_file)
                if df_ventas.empty:
                    df_ventas = pd.DataFrame(columns=VENTAS_V2_HEADERS)
                
                df_ventas = pd.concat([df_ventas, pd.DataFrame([nueva_venta])], ignore_index=True)
                write_excel_safe(df_ventas, self.ventas_file, columns=VENTAS_V2_HEADERS)
            
            with FileLock(self.detalle_file):
                df_detalle = read_excel_safe(self.detalle_file)
                if df_detalle.empty:
                    df_detalle = pd.DataFrame(columns=VENTA_DETALLE_HEADERS)
                
                df_detalle = pd.concat([df_detalle, pd.DataFrame(detalles)], ignore_index=True)
                write_excel_safe(df_detalle, self.detalle_file, columns=VENTA_DETALLE_HEADERS)
            
            return True, id_venta, f"Cotización creada: {id_venta}"
            
        except Exception as e:
            return False, None, f"Error creando cotización: {e}"
    
    def validar_venta(self, id_venta):
        """
        Cambia estado de COTIZADA → VALIDADA.
        Bloquea la venta para edición.
        
        Args:
            id_venta (str): ID de la venta
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            with FileLock(self.ventas_file):
                df = read_excel_safe(self.ventas_file)
                
                # Buscar venta
                mask = df['ID_VENTA'] == id_venta
                if not mask.any():
                    return False, "Venta no encontrada"
                
                idx = df[mask].index[0]
                
                # Verificar estado actual
                estado_actual = df.at[idx, 'STATUS']
                if estado_actual != EstadoVenta.COTIZADA:
                    return False, f"La venta ya está en estado: {estado_actual}"
                
                # Cambiar estado
                df.at[idx, 'STATUS'] = EstadoVenta.VALIDADA
                df.at[idx, 'BLOQUEADA'] = True
                df.at[idx, 'FECHA_VALIDACION'] = datetime.now().strftime("%d/%m/%Y %H:%M")
                
                # Guardar
                write_excel_safe(df, self.ventas_file, columns=VENTAS_V2_HEADERS)
            
            return True, f"Venta {id_venta} validada correctamente"
            
        except Exception as e:
            return False, f"Error validando venta: {e}"
    
    def cancelar_venta(self, id_venta, motivo=""):
        """
        Cambia estado a CANCELADA.
        
        Args:
            id_venta (str): ID de la venta
            motivo (str): Motivo de cancelación
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            with FileLock(self.ventas_file):
                df = read_excel_safe(self.ventas_file)
                
                mask = df['ID_VENTA'] == id_venta
                if not mask.any():
                    return False, "Venta no encontrada"
                
                idx = df[mask].index[0]
                
                # Verificar que no esté entregada
                estado_actual = df.at[idx, 'STATUS']
                if estado_actual == EstadoVenta.ENTREGADA:
                    return False, "No se puede cancelar una venta ya entregada"
                
                # Cancelar
                df.at[idx, 'STATUS'] = EstadoVenta.CANCELADA
                df.at[idx, 'BLOQUEADA'] = True
                
                write_excel_safe(df, self.ventas_file, columns=VENTAS_V2_HEADERS)
            
            return True, f"Venta {id_venta} cancelada"
            
        except Exception as e:
            return False, f"Error cancelando venta: {e}"
    
    def get_ventas_df(self, filtro_estado=None):
        """
        Retorna el DataFrame de ventas, opcionalmente filtrado por estado.
        Ordena por FECHA descendente.
        
        Args:
            filtro_estado (str): Estado para filtrar (opcional)
            
        Returns:
            pandas.DataFrame
        """
        df = read_excel_safe(self.ventas_file)
        
        if df.empty:
            return pd.DataFrame(columns=VENTAS_V2_HEADERS)
        
        # Filtrar por estado si se especifica
        if filtro_estado:
            df = df[df['STATUS'] == filtro_estado]
        
        # Ordenar por fecha (descendente)
        if 'FECHA' in df.columns:
            df['FECHA_SORT'] = pd.to_datetime(df['FECHA'], format='%d/%m/%Y', errors='coerce')
            df = df.sort_values('FECHA_SORT', ascending=False)
            df = df.drop('FECHA_SORT', axis=1)
        
        return df
    
    def get_detalle_venta(self, id_venta):
        """
        Retorna los productos de una venta específica.
        
        Args:
            id_venta (str): ID de la venta
            
        Returns:
            pandas.DataFrame
        """
        df = read_excel_safe(self.detalle_file)
        
        if df.empty:
            return pd.DataFrame(columns=VENTA_DETALLE_HEADERS)
        
        return df[df['ID_VENTA'] == id_venta]
    
    def get_estadisticas(self):
        """
        Retorna estadísticas por estado.
        
        Returns:
            dict: Conteo por cada estado
        """
        df = self.get_ventas_df()
        
        if df.empty:
            return {
                EstadoVenta.COTIZADA: 0,
                EstadoVenta.VALIDADA: 0,
                EstadoVenta.PENDIENTE: 0,
                EstadoVenta.ENTREGADA: 0,
                EstadoVenta.CANCELADA: 0
            }
        
        stats = df['STATUS'].value_counts().to_dict()
        
        # Asegurar que todos los estados existan
        for estado in [EstadoVenta.COTIZADA, EstadoVenta.VALIDADA, 
                       EstadoVenta.PENDIENTE, EstadoVenta.ENTREGADA, 
                       EstadoVenta.CANCELADA]:
            if estado not in stats:
                stats[estado] = 0
        
        return stats
    
    def editar_venta(self, id_venta, nuevos_datos):
        """
        Edita una venta (solo si está en COTIZADA).
        
        Args:
            id_venta (str): ID de la venta
            nuevos_datos (dict): Campos a actualizar
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            with FileLock(self.ventas_file):
                df = read_excel_safe(self.ventas_file)
                
                mask = df['ID_VENTA'] == id_venta
                if not mask.any():
                    return False, "Venta no encontrada"
                
                idx = df[mask].index[0]
                
                # Verificar que sea editable
                if df.at[idx, 'BLOQUEADA']:
                    return False, "La venta está bloqueada y no se puede editar"
                
                # Actualizar campos
                for campo, valor in nuevos_datos.items():
                    if campo in df.columns:
                        df.at[idx, campo] = valor
                
                write_excel_safe(df, self.ventas_file, columns=VENTAS_V2_HEADERS)
            
            return True, f"Venta {id_venta} actualizada"
            
        except Exception as e:
            return False, f"Error editando venta: {e}"