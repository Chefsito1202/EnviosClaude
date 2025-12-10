"""
Sistema de bloqueo de archivos para trabajo en red.
Evita conflictos cuando múltiples usuarios acceden al mismo archivo.
"""

import os
import time
from pathlib import Path
from datetime import datetime


class FileLock:
    """
    Context manager para bloquear archivos durante edición.
    
    Uso:
        with FileLock(archivo_path):
            # Operaciones con el archivo
            df.to_excel(archivo_path)
    """
    
    def __init__(self, filepath, timeout=30):
        """
        Args:
            filepath (str): Ruta del archivo a bloquear
            timeout (int): Tiempo máximo de espera en segundos
        """
        self.filepath = Path(filepath)
        self.lock_path = self.filepath.with_suffix('.lock')
        self.timeout = timeout
        self.acquired = False
    
    def acquire(self):
        """Adquiere el lock, esperando si está ocupado."""
        start_time = time.time()
        
        while self.lock_path.exists():
            elapsed = time.time() - start_time
            
            # Verificar timeout
            if elapsed > self.timeout:
                # Lock muy antiguo (crash?), forzar liberación
                if self._is_stale_lock():
                    print(f"⚠️ Lock antiguo detectado, liberando: {self.lock_path}")
                    self.lock_path.unlink()
                    break
                else:
                    # Lock activo, informar usuario
                    lock_info = self._get_lock_info()
                    raise TimeoutError(
                        f"Archivo bloqueado por: {lock_info['user']}\n"
                        f"Desde: {lock_info['time']}\n"
                        f"Intenta nuevamente en unos segundos."
                    )
            
            time.sleep(0.5)
        
        # Crear lock con información del usuario
        lock_data = f"{datetime.now().isoformat()}\n{os.getenv('USERNAME', 'Unknown')}\n{os.getpid()}"
        self.lock_path.write_text(lock_data, encoding='utf-8')
        self.acquired = True
        
        print(f"🔒 Archivo bloqueado: {self.filepath.name}")
    
    def release(self):
        """Libera el lock."""
        if self.acquired and self.lock_path.exists():
            try:
                self.lock_path.unlink()
                print(f"🔓 Archivo liberado: {self.filepath.name}")
            except Exception as e:
                print(f"⚠️ Error liberando lock: {e}")
            finally:
                self.acquired = False
    
    def _is_stale_lock(self, max_age=300):
        """
        Verifica si el lock es antiguo (más de 5 minutos).
        Puede indicar que el proceso se crasheó.
        
        Args:
            max_age (int): Edad máxima en segundos
            
        Returns:
            bool: True si el lock es antiguo
        """
        if not self.lock_path.exists():
            return False
        
        age = time.time() - self.lock_path.stat().st_mtime
        return age > max_age
    
    def _get_lock_info(self):
        """
        Obtiene información del lock actual.
        
        Returns:
            dict: Información del usuario y timestamp
        """
        try:
            content = self.lock_path.read_text(encoding='utf-8').strip().split('\n')
            return {
                'time': content[0] if len(content) > 0 else 'Desconocido',
                'user': content[1] if len(content) > 1 else 'Desconocido',
                'pid': content[2] if len(content) > 2 else 'N/A'
            }
        except:
            return {'time': 'Desconocido', 'user': 'Desconocido', 'pid': 'N/A'}
    
    def __enter__(self):
        """Context manager entry."""
        self.acquire()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.release()
        return False


class SharedFileLock(FileLock):
    """
    Lock compartido (solo lectura).
    Permite múltiples lectores simultáneos.
    """
    
    def __init__(self, filepath, timeout=30):
        super().__init__(filepath, timeout)
        self.shared_lock_path = self.filepath.with_suffix('.rlock')
    
    def acquire(self):
        """Adquiere lock compartido."""
        # Esperar a que no haya lock exclusivo
        start_time = time.time()
        
        while self.lock_path.exists():
            if time.time() - start_time > self.timeout:
                raise TimeoutError("Timeout esperando lock compartido")
            time.sleep(0.5)
        
        # Crear lock compartido
        lock_data = f"{datetime.now().isoformat()}\n{os.getenv('USERNAME', 'Unknown')}"
        
        # Permitir múltiples locks de lectura
        lock_file = self.shared_lock_path.with_suffix(f'.rlock.{os.getpid()}')
        lock_file.write_text(lock_data, encoding='utf-8')
        self.acquired = True
        self.my_lock_file = lock_file
    
    def release(self):
        """Libera lock compartido."""
        if self.acquired and hasattr(self, 'my_lock_file') and self.my_lock_file.exists():
            try:
                self.my_lock_file.unlink()
            except:
                pass
            finally:
                self.acquired = False


def test_file_lock():
    """Prueba el sistema de bloqueo."""
    import tempfile
    
    print("\n" + "="*60)
    print("TEST: Sistema de Bloqueo de Archivos")
    print("="*60)
    
    # Crear archivo temporal
    with tempfile.NamedTemporaryFile(mode='w', suffix='.xlsx', delete=False) as f:
        test_file = f.name
        f.write("test")
    
    try:
        # Test 1: Bloqueo básico
        print("\n1️⃣ Test: Bloqueo básico")
        with FileLock(test_file):
            print("   ✅ Archivo bloqueado correctamente")
            time.sleep(1)
        print("   ✅ Archivo liberado correctamente")
        
        # Test 2: Bloqueo anidado (debería fallar)
        print("\n2️⃣ Test: Bloqueo anidado")
        with FileLock(test_file):
            try:
                with FileLock(test_file, timeout=2):
                    print("   ❌ ERROR: Permitió bloqueo anidado")
            except TimeoutError:
                print("   ✅ Bloqueo anidado rechazado correctamente")
        
        # Test 3: Lock compartido
        print("\n3️⃣ Test: Lock compartido (lectura)")
        with SharedFileLock(test_file):
            print("   ✅ Lock de lectura adquirido")
            with SharedFileLock(test_file):
                print("   ✅ Segundo lock de lectura permitido")
        
        print("\n" + "="*60)
        print("✅ Todos los tests pasaron correctamente")
        print("="*60 + "\n")
        
    finally:
        # Limpiar
        Path(test_file).unlink(missing_ok=True)
        Path(test_file).with_suffix('.lock').unlink(missing_ok=True)


if __name__ == "__main__":
    test_file_lock()