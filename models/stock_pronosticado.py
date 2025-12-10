"""
Calculador de Stock Pronosticado.
Calcula: STOCK_ACTUAL - PEDIDOS_PENDIENTES
"""

import os
import pandas as pd
from collections import defaultdict

from config.settings import projects_dir_for, EstadoVenta, STOCK_FILE
from utils.excel_utils import read_excel_safe, write_excel_safe


class StockPronosticadoCalculator:
    """
    Calcula el stock pronosticado considerando pedidos pendientes.
    
    Stock Pronosticado = Stock Actual - Suma(Productos en ventas VALIDADAS y PENDIENTES)
    """
    
    def __init__(self, stock_manager):
        """
        Args:
            stock_manager: Instancia de StockManager
        """
        self.stock_manager = stock_manager
    
    def calcular_pedidos_pendientes_por_producto(self, project_name):
        """
        Calcula cuántas unidades están comprometidas en pedidos pendientes.
        
        Args:
            project_name (str): Nombre del proyecto
            
        Returns:
            dict: {id_producto: cantidad_pendiente_base}
        """
        pendientes = defaultdict(float)
        
        try:
            # Archivo de detalle de ventas
            detalle_file = os.path.join(
                projects_dir_for("salidas"),
                f"VENTAS_DETALLE_{project_name}.xlsx"
            )
            
            if not os.path.exists(detalle_file):
                return pendientes
            
            # Leer detalle
            df_detalle = read_excel_safe(detalle_file)
            if df_detalle.empty:
                return pendientes
            
            # Archivo de ventas para filtrar por estado
            ventas_file = os.path.join(
                projects_dir_for("salidas"),
                f"VENTAS_{project_name}.xlsx"
            )
            
            if not os.path.exists(ventas_file):
                return pendientes
            
            df_ventas = read_excel_safe(ventas_file)
            if df_ventas.empty:
                return pendientes
            
            # Filtrar ventas en estado VALIDADA o PENDIENTE
            estados_pendientes = [EstadoVenta.VALIDADA, EstadoVenta.PENDIENTE]
            ventas_pendientes = df_ventas[df_ventas['STATUS'].isin(estados_pendientes)]
            
            if ventas_pendientes.empty:
                return pendientes
            
            # Obtener IDs de ventas pendientes
            ids_pendientes = ventas_pendientes['ID_VENTA'].tolist()
            
            # Filtrar detalle solo de esas ventas
            df_detalle_pendiente = df_detalle[df_detalle['ID_VENTA'].isin(ids_pendientes)]
            
            # Agrupar por producto y sumar cantidades pendientes
            for idx, row in df_detalle_pendiente.iterrows():
                id_producto = row['ID_PRODUCTO']
                cantidad_pendiente = pd.to_numeric(row.get('CANTIDAD_PENDIENTE', 0), errors='coerce') or 0
                producto_nombre = row.get('PRODUCTO', '')
                unidad = row.get('UNIDAD', '')
                
                if cantidad_pendiente > 0:
                    # Convertir a unidad base usando el stock manager
                    product_id, _ = self.stock_manager.get_product_master_info(producto_nombre)
                    
                    if product_id:
                        base_qty, _ = self.stock_manager.get_base_quantity(
                            product_id, unidad, cantidad_pendiente
                        )
                        
                        if base_qty:
                            pendientes[product_id] += base_qty
            
            return pendientes
            
        except Exception as e:
            print(f"Error calculando pedidos pendientes: {e}")
            return pendientes
    
    def actualizar_stock_pronosticado(self, project_name):
        """
        Actualiza la columna STOCK_PRONOSTICADO en STOCK_MAESTRO.xlsx
        
        Args:
            project_name (str): Nombre del proyecto actual
            
        Returns:
            tuple: (success: bool, message: str)
        """
        try:
            # Calcular pedidos pendientes
            pendientes = self.calcular_pedidos_pendientes_por_producto(project_name)
            
            # Leer stock maestro
            df_stock = read_excel_safe(STOCK_FILE, dtype={
                'ID_PRODUCTO': str,
                'STOCK_ACTUAL': float
            })
            
            if df_stock.empty:
                return False, "STOCK_MAESTRO.xlsx está vacío"
            
            # Asegurar que existe la columna STOCK_PRONOSTICADO
            if 'STOCK_PRONOSTICADO' not in df_stock.columns:
                df_stock['STOCK_PRONOSTICADO'] = 0.0
            
            # Calcular stock pronosticado para cada producto
            for idx, row in df_stock.iterrows():
                product_id = row['ID_PRODUCTO']
                stock_actual = pd.to_numeric(row.get('STOCK_ACTUAL', 0), errors='coerce') or 0
                
                # Cantidad pendiente de este producto
                cantidad_pendiente = pendientes.get(product_id, 0)
                
                # Stock pronosticado = actual - pendiente
                stock_pronosticado = stock_actual - cantidad_pendiente
                
                df_stock.at[idx, 'STOCK_PRONOSTICADO'] = round(stock_pronosticado, 2)
            
            # Guardar
            headers = df_stock.columns.tolist()
            write_excel_safe(df_stock, STOCK_FILE, columns=headers)
            
            # Contar productos con stock bajo
            bajo_stock = len(df_stock[df_stock['STOCK_PRONOSTICADO'] < 50])
            critico = len(df_stock[df_stock['STOCK_PRONOSTICADO'] < 0])
            
            mensaje = (
                f"Stock pronosticado actualizado:\n"
                f"• {len(df_stock)} productos procesados\n"
                f"• {len(pendientes)} productos con pedidos pendientes\n"
                f"• {bajo_stock} productos con stock bajo (<50)\n"
                f"• {critico} productos en negativo (crítico)"
            )
            
            return True, mensaje
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return False, f"Error actualizando stock pronosticado: {e}"
    
    def get_productos_criticos(self, umbral_bajo=50, umbral_critico=0):
        """
        Retorna productos con stock pronosticado bajo o negativo.
        
        Args:
            umbral_bajo (float): Stock considerado bajo
            umbral_critico (float): Stock considerado crítico (negativo)
            
        Returns:
            dict: {
                'criticos': DataFrame de productos en negativo,
                'bajos': DataFrame de productos con stock bajo
            }
        """
        try:
            df_stock = read_excel_safe(STOCK_FILE)
            
            if df_stock.empty or 'STOCK_PRONOSTICADO' not in df_stock.columns:
                return {'criticos': pd.DataFrame(), 'bajos': pd.DataFrame()}
            
            # Productos críticos (stock negativo)
            criticos = df_stock[df_stock['STOCK_PRONOSTICADO'] < umbral_critico].copy()
            criticos = criticos.sort_values('STOCK_PRONOSTICADO')
            
            # Productos con stock bajo (pero no negativos)
            bajos = df_stock[
                (df_stock['STOCK_PRONOSTICADO'] >= umbral_critico) & 
                (df_stock['STOCK_PRONOSTICADO'] < umbral_bajo)
            ].copy()
            bajos = bajos.sort_values('STOCK_PRONOSTICADO')
            
            return {
                'criticos': criticos,
                'bajos': bajos
            }
            
        except Exception as e:
            print(f"Error obteniendo productos críticos: {e}")
            return {'criticos': pd.DataFrame(), 'bajos': pd.DataFrame()}
    
    def get_resumen_pronostico(self):
        """
        Retorna un resumen del estado del stock pronosticado.
        
        Returns:
            dict: Estadísticas del stock
        """
        try:
            df_stock = read_excel_safe(STOCK_FILE)
            
            if df_stock.empty or 'STOCK_PRONOSTICADO' not in df_stock.columns:
                return {}
            
            total_productos = len(df_stock)
            
            # Convertir a numérico
            df_stock['STOCK_PRONOSTICADO'] = pd.to_numeric(
                df_stock['STOCK_PRONOSTICADO'], 
                errors='coerce'
            ).fillna(0)
            
            criticos = len(df_stock[df_stock['STOCK_PRONOSTICADO'] < 0])
            bajos = len(df_stock[
                (df_stock['STOCK_PRONOSTICADO'] >= 0) & 
                (df_stock['STOCK_PRONOSTICADO'] < 50)
            ])
            normales = total_productos - criticos - bajos
            
            return {
                'total': total_productos,
                'criticos': criticos,
                'bajos': bajos,
                'normales': normales,
                'porcentaje_criticos': round((criticos / total_productos * 100), 1) if total_productos > 0 else 0,
                'porcentaje_bajos': round((bajos / total_productos * 100), 1) if total_productos > 0 else 0
            }
            
        except Exception as e:
            print(f"Error obteniendo resumen: {e}")
            return {}


# ==================== FUNCIONES HELPER ====================

def actualizar_stock_pronosticado_proyecto(project_name, stock_manager):
    """
    Función helper para actualizar stock pronosticado.
    
    Args:
        project_name (str): Nombre del proyecto
        stock_manager: Instancia de StockManager
        
    Returns:
        tuple: (success: bool, message: str)
    """
    calculator = StockPronosticadoCalculator(stock_manager)
    return calculator.actualizar_stock_pronosticado(project_name)


def obtener_alertas_stock(stock_manager):
    """
    Obtiene alertas de productos con stock crítico o bajo.
    
    Args:
        stock_manager: Instancia de StockManager
        
    Returns:
        list: Lista de mensajes de alerta
    """
    calculator = StockPronosticadoCalculator(stock_manager)
    productos = calculator.get_productos_criticos()
    
    alertas = []
    
    # Alertas críticas (stock negativo)
    if not productos['criticos'].empty:
        for idx, row in productos['criticos'].iterrows():
            alertas.append({
                'nivel': 'CRITICO',
                'producto': row['PRODUCTO_MAESTRO'],
                'stock_actual': row['STOCK_ACTUAL'],
                'stock_pronosticado': row['STOCK_PRONOSTICADO'],
                'mensaje': f"⚠️ CRÍTICO: {row['PRODUCTO_MAESTRO']} - Stock pronosticado: {row['STOCK_PRONOSTICADO']}"
            })
    
    # Alertas de stock bajo
    if not productos['bajos'].empty:
        for idx, row in productos['bajos'].iterrows():
            alertas.append({
                'nivel': 'BAJO',
                'producto': row['PRODUCTO_MAESTRO'],
                'stock_actual': row['STOCK_ACTUAL'],
                'stock_pronosticado': row['STOCK_PRONOSTICADO'],
                'mensaje': f"⚡ BAJO: {row['PRODUCTO_MAESTRO']} - Stock pronosticado: {row['STOCK_PRONOSTICADO']}"
            })
    
    return alertas