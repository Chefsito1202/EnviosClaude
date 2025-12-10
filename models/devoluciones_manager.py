"""
Gestor de Devoluciones - Maneja productos rechazados por clientes.
Incrementa el stock automáticamente al registrar devoluciones.
"""

import os
import uuid
import pandas as pd
from datetime import datetime
from models.ventas_manager_v2 import VENTA_DETALLE_HEADERS, VENTAS_V2_HEADERS
from config.settings import projects_dir_for
from utils.excel_utils import read_excel_safe, write_excel_safe
from utils.file_lock import FileLock


# Headers para historial de devoluciones
DEVOLUCIONES_HEADERS = [
    "ID_DEVOLUCION",
    "ID_VENTA",
    "FECHA_DEVOLUCION",
    "MOTIVO",
    "USUARIO",
    "TIPO",  # PARCIAL / TOTAL
    "NOTAS"
]

# Headers para detalle de productos devueltos
DEVOLUCION_DETALLE_HEADERS = [
    "ID_DEVOLUCION",
    "ID_PRODUCTO",
    "PRODUCTO",
    "CANTIDAD_DEVUELTA",
    "UNIDAD"
]


class DevolucionesManager:
    """
    Gestor de devoluciones de productos.
    
    Funcionalidades:
    - Registrar productos devueltos
    - Incrementar stock automáticamente
    - Actualizar detalle de venta
    - Mantener historial de devoluciones
    """
    
    def __init__(self, project_name):
        """
        Args:
            project_name (str): Nombre del proyecto
        """
        self.project_name = project_name
        self.devoluciones_file = self._get_devoluciones_filepath()
        self.detalle_file = self._get_detalle_filepath()
        self._ensure_files_exist()
    
    def _get_devoluciones_filepath(self):
        """Ruta del archivo de devoluciones."""
        return os.path.join(
            projects_dir_for("salidas"),
            f"DEVOLUCIONES_{self.project_name}.xlsx"
        )
    
    def _get_detalle_filepath(self):
        """Ruta del detalle de devoluciones."""
        return os.path.join(
            projects_dir_for("salidas"),
            f"DEVOLUCIONES_DETALLE_{self.project_name}.xlsx"
        )
    
    def _ensure_files_exist(self):
        """Crea archivos si no existen."""
        if not os.path.exists(self.devoluciones_file):
            df = pd.DataFrame(columns=DEVOLUCIONES_HEADERS)
            write_excel_safe(df, self.devoluciones_file, columns=DEVOLUCIONES_HEADERS)
        
        if not os.path.exists(self.detalle_file):
            df = pd.DataFrame(columns=DEVOLUCION_DETALLE_HEADERS)
            write_excel_safe(df, self.detalle_file, columns=DEVOLUCION_DETALLE_HEADERS)
    
    def procesar_devolucion(self, id_venta, productos_devueltos, motivo, 
                           stock_manager, ventas_manager, notas=""):
        """
        Procesa una devolución de productos.
        
        Args:
            id_venta (str): ID de la venta
            productos_devueltos (list): Lista de dicts con {id_producto, cantidad}
            motivo (str): Motivo de la devolución
            stock_manager: Instancia de StockManager
            ventas_manager: Instancia de VentasManagerV2
            notas (str): Notas adicionales
            
        Returns:
            tuple: (success: bool, id_devolucion: str, message: str)
        """
        try:
            # 1. Validar que la venta existe
            df_venta_detalle = ventas_manager.get_detalle_venta(id_venta)
            
            if df_venta_detalle.empty:
                return False, None, "No se encontró detalle de la venta"
            
            # 2. Validar cantidades y preparar actualizaciones
            updates_stock = []
            productos_detalle = []
            es_devolucion_total = True
            
            for prod_devuelto in productos_devueltos:
                id_prod = prod_devuelto['id_producto']
                cant_devolver = prod_devuelto['cantidad']
                
                # Buscar en detalle de venta
                prod_venta = df_venta_detalle[df_venta_detalle['ID_PRODUCTO'] == id_prod]
                
                if prod_venta.empty:
                    return False, None, f"Producto {id_prod} no está en la venta"
                
                cant_entregada = prod_venta.iloc[0]['CANTIDAD_ENTREGADA']
                
                # Validar que no se devuelva más de lo entregado
                if cant_devolver > cant_entregada:
                    return False, None, (
                        f"Cantidad a devolver ({cant_devolver}) excede "
                        f"la cantidad entregada ({cant_entregada})"
                    )
                
                # Si hay productos que no se devuelven, es parcial
                if cant_devolver < cant_entregada:
                    es_devolucion_total = False
                
                # Preparar actualización de stock (INCREMENTAR)
                unidad = prod_venta.iloc[0]['UNIDAD']
                producto_nombre = prod_venta.iloc[0]['PRODUCTO']
                
                # Obtener ID de producto maestro y cantidad base
                product_id, _ = stock_manager.get_product_master_info(producto_nombre)
                
                if product_id:
                    base_qty, _ = stock_manager.get_base_quantity(
                        product_id, unidad, cant_devolver
                    )
                    
                    if base_qty:
                        # IMPORTANTE: Para devolución, usamos modo 'entradas'
                        # porque estamos SUMANDO al stock
                        updates_stock.append({'id': product_id, 'qty': base_qty})
                
                # Preparar detalle de devolución
                productos_detalle.append({
                    'id_producto': id_prod,
                    'producto': producto_nombre,
                    'cantidad': cant_devolver,
                    'unidad': unidad
                })
            
            # 3. Crear ID de devolución
            id_devolucion = f"D{uuid.uuid4().hex[:8].upper()}"
            
            # 4. Incrementar stock (modo 'entradas' para sumar)
            if updates_stock:
                stock_manager.apply_batch_updates(updates_stock, mode='entradas')
            
            # 5. Actualizar detalle de venta (reducir cantidades entregadas)
            with FileLock(ventas_manager.detalle_file):
                df_detalle = read_excel_safe(ventas_manager.detalle_file)
                
                for prod_devuelto in productos_devueltos:
                    id_prod = prod_devuelto['id_producto']
                    cant_devolver = prod_devuelto['cantidad']
                    
                    mask = (df_detalle['ID_VENTA'] == id_venta) & \
                           (df_detalle['ID_PRODUCTO'] == id_prod)
                    idx = df_detalle[mask].index[0]
                    
                    # Reducir cantidad entregada
                    cant_actual = df_detalle.at[idx, 'CANTIDAD_ENTREGADA']
                    df_detalle.at[idx, 'CANTIDAD_ENTREGADA'] = cant_actual - cant_devolver
                    
                    # Incrementar cantidad pendiente
                    cant_pendiente = df_detalle.at[idx, 'CANTIDAD_PENDIENTE']
                    df_detalle.at[idx, 'CANTIDAD_PENDIENTE'] = cant_pendiente + cant_devolver
                
                write_excel_safe(
                    df_detalle, 
                    ventas_manager.detalle_file,
                    columns=VENTA_DETALLE_HEADERS
                )
            
            # 6. Actualizar estado de venta si es necesario
            # Si había sido ENTREGADA y ahora hay productos pendientes, pasa a PENDIENTE
            with FileLock(ventas_manager.ventas_file):
                df_ventas = read_excel_safe(ventas_manager.ventas_file)
                
                mask = df_ventas['ID_VENTA'] == id_venta
                idx = df_ventas[mask].index[0]
                
                estado_actual = df_ventas.at[idx, 'STATUS']
                
                # Si estaba ENTREGADA y la devolución es parcial, cambiar a PENDIENTE
                if estado_actual == 'ENTREGADA' and not es_devolucion_total:
                    df_ventas.at[idx, 'STATUS'] = 'PENDIENTE'
                
                write_excel_safe(
                    df_ventas,
                    ventas_manager.ventas_file,
                    columns=VENTAS_V2_HEADERS
                )
            
            # 7. Registrar devolución en historial
            self._registrar_devolucion_historial(
                id_devolucion,
                id_venta,
                motivo,
                "TOTAL" if es_devolucion_total else "PARCIAL",
                productos_detalle,
                notas
            )
            
            tipo = "total" if es_devolucion_total else "parcial"
            mensaje = (
                f"Devolución {tipo} procesada: {id_devolucion}\n"
                f"• {len(productos_devueltos)} productos devueltos\n"
                f"• Stock incrementado correctamente\n"
                f"• Motivo: {motivo}"
            )
            
            return True, id_devolucion, mensaje
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            return False, None, f"Error procesando devolución: {e}"
    
    def _registrar_devolucion_historial(self, id_devolucion, id_venta, 
                                       motivo, tipo, productos, notas):
        """
        Registra la devolución en el historial.
        
        Args:
            id_devolucion (str): ID de la devolución
            id_venta (str): ID de la venta
            motivo (str): Motivo de la devolución
            tipo (str): PARCIAL o TOTAL
            productos (list): Lista de productos devueltos
            notas (str): Notas adicionales
        """
        try:
            # Registro de devolución
            devolucion = {
                'ID_DEVOLUCION': id_devolucion,
                'ID_VENTA': id_venta,
                'FECHA_DEVOLUCION': datetime.now().strftime("%d/%m/%Y %H:%M"),
                'MOTIVO': motivo,
                'USUARIO': os.getenv('USERNAME', 'Unknown'),
                'TIPO': tipo,
                'NOTAS': notas
            }
            
            with FileLock(self.devoluciones_file):
                df = read_excel_safe(self.devoluciones_file)
                if df.empty:
                    df = pd.DataFrame(columns=DEVOLUCIONES_HEADERS)
                
                df = pd.concat([df, pd.DataFrame([devolucion])], ignore_index=True)
                write_excel_safe(df, self.devoluciones_file, columns=DEVOLUCIONES_HEADERS)
            
            # Detalle de productos
            detalles = []
            for prod in productos:
                detalle = {
                    'ID_DEVOLUCION': id_devolucion,
                    'ID_PRODUCTO': prod['id_producto'],
                    'PRODUCTO': prod['producto'],
                    'CANTIDAD_DEVUELTA': prod['cantidad'],
                    'UNIDAD': prod['unidad']
                }
                detalles.append(detalle)
            
            with FileLock(self.detalle_file):
                df = read_excel_safe(self.detalle_file)
                if df.empty:
                    df = pd.DataFrame(columns=DEVOLUCION_DETALLE_HEADERS)
                
                df = pd.concat([df, pd.DataFrame(detalles)], ignore_index=True)
                write_excel_safe(df, self.detalle_file, columns=DEVOLUCION_DETALLE_HEADERS)
            
        except Exception as e:
            print(f"Error registrando historial de devolución: {e}")
    
    def get_devoluciones_venta(self, id_venta):
        """
        Obtiene el historial de devoluciones de una venta.
        
        Args:
            id_venta (str): ID de la venta
            
        Returns:
            pandas.DataFrame
        """
        df = read_excel_safe(self.devoluciones_file)
        
        if df.empty:
            return pd.DataFrame(columns=DEVOLUCIONES_HEADERS)
        
        return df[df['ID_VENTA'] == id_venta]
    
    def get_detalle_devolucion(self, id_devolucion):
        """
        Obtiene el detalle de productos de una devolución.
        
        Args:
            id_devolucion (str): ID de la devolución
            
        Returns:
            pandas.DataFrame
        """
        df = read_excel_safe(self.detalle_file)
        
        if df.empty:
            return pd.DataFrame(columns=DEVOLUCION_DETALLE_HEADERS)
        
        return df[df['ID_DEVOLUCION'] == id_devolucion]
    
    def get_estadisticas_devoluciones(self):
        """
        Retorna estadísticas de devoluciones.
        
        Returns:
            dict: Estadísticas
        """
        try:
            df = read_excel_safe(self.devoluciones_file)
            
            if df.empty:
                return {
                    'total': 0,
                    'parciales': 0,
                    'totales': 0,
                    'por_motivo': {}
                }
            
            total = len(df)
            parciales = len(df[df['TIPO'] == 'PARCIAL'])
            totales = len(df[df['TIPO'] == 'TOTAL'])
            
            # Contar por motivo
            por_motivo = df['MOTIVO'].value_counts().to_dict()
            
            return {
                'total': total,
                'parciales': parciales,
                'totales': totales,
                'por_motivo': por_motivo
            }
            
        except Exception as e:
            print(f"Error obteniendo estadísticas: {e}")
            return {}


# ==================== MOTIVOS COMUNES ====================

class MotivoDevolucion:
    """Motivos predefinidos para devoluciones."""
    PRODUCTO_DEFECTUOSO = "Producto defectuoso"
    PRODUCTO_INCORRECTO = "Producto incorrecto"
    CAMBIO_PEDIDO = "Cliente cambió de opinión"
    CANTIDAD_INCORRECTA = "Cantidad incorrecta"
    CALIDAD_NO_ESPERADA = "Calidad no esperada"
    OTRO = "Otro"
    
    @classmethod
    def get_motivos(cls):
        """Retorna lista de motivos disponibles."""
        return [
            cls.PRODUCTO_DEFECTUOSO,
            cls.PRODUCTO_INCORRECTO,
            cls.CAMBIO_PEDIDO,
            cls.CANTIDAD_INCORRECTA,
            cls.CALIDAD_NO_ESPERADA,
            cls.OTRO
        ]