"""
Gestor de Entregas - Maneja entregas parciales y totales.
Actualiza stock y estados de ventas.
"""

import os
import pandas as pd
from datetime import datetime

from config.settings import projects_dir_for
from models.ventas_manager_v2 import VENTA_DETALLE_HEADERS, VENTAS_V2_HEADERS
from utils.excel_utils import read_excel_safe, write_excel_safe
from utils.file_lock import FileLock


# Headers para historial de entregas
ENTREGAS_HEADERS = [
    "ID_ENTREGA",
    "ID_VENTA",
    "FECHA_ENTREGA",
    "TIPO",  # PARCIAL / TOTAL
    "USUARIO",
    "NOTAS"
]

# Headers para detalle de cada entrega
ENTREGA_DETALLE_HEADERS = [
    "ID_ENTREGA",
    "ID_PRODUCTO",
    "PRODUCTO",
    "CANTIDAD_ENTREGADA",
    "UNIDAD"
]


class EntregasManager:
    """
    Gestor de entregas de productos.
    """
    
    def __init__(self, project_name):
        """
        Args:
            project_name (str): Nombre del proyecto
        """
        self.project_name = project_name
        self.entregas_file = self._get_entregas_filepath()
        self.detalle_file = self._get_detalle_filepath()
        self._ensure_files_exist()
    
    def _get_entregas_filepath(self):
        """Ruta del archivo de entregas."""
        return os.path.join(
            projects_dir_for("salidas"),
            f"ENTREGAS_{self.project_name}.xlsx"
        )
    
    def _get_detalle_filepath(self):
        """Ruta del detalle de entregas."""
        return os.path.join(
            projects_dir_for("salidas"),
            f"ENTREGAS_DETALLE_{self.project_name}.xlsx"
        )
    
    def _ensure_files_exist(self):
        """Crea archivos si no existen."""
        if not os.path.exists(self.entregas_file):
            df = pd.DataFrame(columns=ENTREGAS_HEADERS)
            write_excel_safe(df, self.entregas_file, columns=ENTREGAS_HEADERS)
        
        if not os.path.exists(self.detalle_file):
            df = pd.DataFrame(columns=ENTREGA_DETALLE_HEADERS)
            write_excel_safe(df, self.detalle_file, columns=ENTREGA_DETALLE_HEADERS)
    
    def procesar_entrega(self, id_venta, productos_entregados, stock_manager, ventas_manager):
        """
        Procesa una entrega (parcial o total).
        
        Args:
            id_venta (str): ID de la venta
            productos_entregados (list): Lista de dicts con {id_producto, cantidad}
            stock_manager: Instancia de StockManager
            ventas_manager: Instancia de VentasManagerV2
            
        Returns:
            tuple: (success: bool, tipo_entrega: str, message: str)
        """
        try:
            # 1. Obtener detalle de la venta
            df_venta_detalle = ventas_manager.get_detalle_venta(id_venta)
            
            if df_venta_detalle.empty:
                return False, None, "No se encontró detalle de la venta"
            
            # 2. Validar cantidades
            es_entrega_parcial = False
            updates_stock = []
            productos_detalle = []
            
            for prod_entregado in productos_entregados:
                id_prod = prod_entregado['id_producto']
                cant_entregar = prod_entregado['cantidad']
                
                # Buscar en detalle de venta
                prod_venta = df_venta_detalle[df_venta_detalle['ID_PRODUCTO'] == id_prod]
                
                if prod_venta.empty:
                    return False, None, f"Producto {id_prod} no está en la venta"
                
                cant_pendiente = prod_venta.iloc[0]['CANTIDAD_PENDIENTE']
                
                if cant_entregar > cant_pendiente:
                    return False, None, f"Cantidad a entregar ({cant_entregar}) excede la pendiente ({cant_pendiente})"
                
                # Verificar si es parcial
                if cant_entregar < cant_pendiente:
                    es_entrega_parcial = True
                
                # Preparar actualización de stock
                unidad = prod_venta.iloc[0]['UNIDAD']
                producto_nombre = prod_venta.iloc[0]['PRODUCTO']
                
                # Obtener ID de producto maestro y cantidad base
                product_id, _ = stock_manager.get_product_master_info(producto_nombre)
                if product_id:
                    base_qty, _ = stock_manager.get_base_quantity(product_id, unidad, cant_entregar)
                    if base_qty:
                        updates_stock.append({'id': product_id, 'qty': base_qty})
                
                # Preparar detalle de entrega
                productos_detalle.append({
                    'id_producto': id_prod,
                    'producto': producto_nombre,
                    'cantidad': cant_entregar,
                    'unidad': unidad
                })
            
            # 3. Crear ID de entrega
            import uuid
            id_entrega = f"E{uuid.uuid4().hex[:8].upper()}"
            
            # 4. Actualizar stock (descontar)
            if updates_stock:
                stock_manager.apply_batch_updates(updates_stock, mode='salidas')
            
            # 5. Actualizar detalle de venta
            with FileLock(ventas_manager.detalle_file):
                df_detalle = read_excel_safe(ventas_manager.detalle_file)
                
                for prod_entregado in productos_entregados:
                    id_prod = prod_entregado['id_producto']
                    cant_entregar = prod_entregado['cantidad']
                    
                    mask = (df_detalle['ID_VENTA'] == id_venta) & (df_detalle['ID_PRODUCTO'] == id_prod)
                    idx = df_detalle[mask].index[0]
                    
                    cant_actual = df_detalle.at[idx, 'CANTIDAD_ENTREGADA']
                    df_detalle.at[idx, 'CANTIDAD_ENTREGADA'] = cant_actual + cant_entregar
                    
                    cant_pendiente = df_detalle.at[idx, 'CANTIDAD_PENDIENTE']
                    df_detalle.at[idx, 'CANTIDAD_PENDIENTE'] = cant_pendiente - cant_entregar
                
                write_excel_safe(df_detalle, ventas_manager.detalle_file, 
                               columns=VENTA_DETALLE_HEADERS)
            
            # 6. Actualizar estado de venta
            nuevo_estado = "PENDIENTE" if es_entrega_parcial else "ENTREGADA"
            
            with FileLock(ventas_manager.ventas_file):
                df_ventas = read_excel_safe(ventas_manager.ventas_file)
                
                mask = df_ventas['ID_VENTA'] == id_venta
                idx = df_ventas[mask].index[0]
                
                df_ventas.at[idx, 'STATUS'] = nuevo_estado
                
                if nuevo_estado == "ENTREGADA":
                    df_ventas.at[idx, 'FECHA_ENTREGA'] = datetime.now().strftime("%d/%m/%Y %H:%M")
                
                write_excel_safe(df_ventas, ventas_manager.ventas_file, 
                                columns=VENTAS_V2_HEADERS)
            
            # 7. Registrar entrega
            self._registrar_entrega_historial(
                id_entrega, 
                id_venta, 
                "PARCIAL" if es_entrega_parcial else "TOTAL",
                productos_detalle
            )
            
            tipo = "parcial" if es_entrega_parcial else "total"
            return True, tipo.upper(), f"Entrega {tipo} procesada correctamente: {id_entrega}"
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return False, None, f"Error procesando entrega: {e}"
    
    def _registrar_entrega_historial(self, id_entrega, id_venta, tipo, productos):
        """
        Registra la entrega en el historial.
        
        Args:
            id_entrega (str): ID de la entrega
            id_venta (str): ID de la venta
            tipo (str): PARCIAL o TOTAL
            productos (list): Lista de productos entregados
        """
        try:
            # Registro de entrega
            entrega = {
                'ID_ENTREGA': id_entrega,
                'ID_VENTA': id_venta,
                'FECHA_ENTREGA': datetime.now().strftime("%d/%m/%Y %H:%M"),
                'TIPO': tipo,
                'USUARIO': os.getenv('USERNAME', 'Unknown'),
                'NOTAS': ''
            }
            
            with FileLock(self.entregas_file):
                df = read_excel_safe(self.entregas_file)
                if df.empty:
                    df = pd.DataFrame(columns=ENTREGAS_HEADERS)
                
                df = pd.concat([df, pd.DataFrame([entrega])], ignore_index=True)
                write_excel_safe(df, self.entregas_file, columns=ENTREGAS_HEADERS)
            
            # Detalle de productos
            detalles = []
            for prod in productos:
                detalle = {
                    'ID_ENTREGA': id_entrega,
                    'ID_PRODUCTO': prod['id_producto'],
                    'PRODUCTO': prod['producto'],
                    'CANTIDAD_ENTREGADA': prod['cantidad'],
                    'UNIDAD': prod['unidad']
                }
                detalles.append(detalle)
            
            with FileLock(self.detalle_file):
                df = read_excel_safe(self.detalle_file)
                if df.empty:
                    df = pd.DataFrame(columns=ENTREGA_DETALLE_HEADERS)
                
                df = pd.concat([df, pd.DataFrame(detalles)], ignore_index=True)
                write_excel_safe(df, self.detalle_file, columns=ENTREGA_DETALLE_HEADERS)
            
        except Exception as e:
            print(f"Error registrando historial: {e}")
    
    def get_entregas_venta(self, id_venta):
        """
        Obtiene el historial de entregas de una venta.
        
        Args:
            id_venta (str): ID de la venta
            
        Returns:
            pandas.DataFrame
        """
        df = read_excel_safe(self.entregas_file)
        
        if df.empty:
            return pd.DataFrame(columns=ENTREGAS_HEADERS)
        
        return df[df['ID_VENTA'] == id_venta]