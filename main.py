# main.py
import subprocess
import sys

def run_script(script_name):
    print(f"--- Ejecutando {script_name} ---")
    result = subprocess.run([sys.executable, f"src/{script_name}"], capture_output=False, text=True)
    if result.returncode != 0:
        print(f"Error al ejecutar {script_name}. Abortando.")
        sys.exit(1)

if __name__ == "__main__":
    print("=== Iniciando Pipeline End-to-End: WindyCity Cabs ===")
    
    # 1. Ejecuta la Ingesta
    run_script("ingesta.py") 
    
    # 2. Ejecuta la Transformación
    run_script("process.py")
    
    print("=== Pipeline finalizado con éxito ===")