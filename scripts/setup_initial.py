"""
Script de configuración inicial del proyecto.
Crea estructura de carpetas, verifica dependencias y configura servicios.
"""

import os
import sys
import subprocess
import shutil
import secrets
from pathlib import Path
from typing import List, Tuple

# Colores para output
class Colors:
    HEADER = '\033[95m'
    OKBLUE = '\033[94m'
    OKCYAN = '\033[96m'
    OKGREEN = '\033[92m'
    WARNING = '\033[93m'
    FAIL = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

def print_header(text: str):
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'='*60}{Colors.ENDC}\n")

def print_success(text: str):
    print(f"{Colors.OKGREEN}✓{Colors.ENDC} {text}")

def print_error(text: str):
    print(f"{Colors.FAIL}✗{Colors.ENDC} {text}")

def print_warning(text: str):
    print(f"{Colors.WARNING}⚠{Colors.ENDC} {text}")

def print_info(text: str):
    print(f"{Colors.OKCYAN}ℹ{Colors.ENDC} {text}")

def check_python_version() -> bool:
    """Verifica que la versión de Python sea compatible."""
    print_info("Verificando versión de Python...")
    version = sys.version_info
    
    if version.major == 3 and version.minor >= 11:
        print_success(f"Python {version.major}.{version.minor}.{version.micro} ✓")
        return True
    else:
        print_error(f"Python {version.major}.{version.minor}.{version.micro} no es compatible")
        print_error("Se requiere Python 3.11 o superior")
        return False

def check_docker() -> bool:
    """Verifica que Docker esté instalado y funcionando."""
    print_info("Verificando Docker...")
    
    try:
        result = subprocess.run(
            ["docker", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        print_success(f"Docker instalado: {result.stdout.strip()}")
        
        # Verificar que Docker está corriendo
        result = subprocess.run(
            ["docker", "ps"],
            capture_output=True,
            text=True,
            check=True
        )
        print_success("Docker daemon está corriendo ✓")
        return True
        
    except (subprocess.CalledProcessError, FileNotFoundError):
        print_error("Docker no está instalado o no está corriendo")
        print_info("Instala Docker desde: https://www.docker.com/get-started")
        return False

def check_docker_compose() -> bool:
    """Verifica que Docker Compose esté instalado."""
    print_info("Verificando Docker Compose...")
    
    try:
        result = subprocess.run(
            ["docker-compose", "--version"],
            capture_output=True,
            text=True,
            check=True
        )
        print_success(f"Docker Compose instalado: {result.stdout.strip()}")
        return True
        
    except (subprocess.CalledProcessError, FileNotFoundError):
        # Intentar con 'docker compose' (nueva sintaxis)
        try:
            result = subprocess.run(
                ["docker", "compose", "version"],
                capture_output=True,
                text=True,
                check=True
            )
            print_success(f"Docker Compose instalado: {result.stdout.strip()}")
            return True
        except:
            print_error("Docker Compose no está instalado")
            return False

def create_directory_structure():
    """Crea la estructura de directorios del proyecto."""
    print_info("Creando estructura de directorios...")
    
    directories = [
        "src/config",
        "src/data_sources",
        "src/graph",
        "src/llm",
        "src/processors",
        "src/rag",
        "src/reports",
        "src/reports/templates",
        "src/scheduler",
        "src/cli",
        "src/utils",
        "tests/unit",
        "tests/integration",
        "tests/data",
        "evaluation/datasets",
        "docker",
        "docs",
        "scripts",
        "logs",
        ".cache",
        "data/raw",
        "data/processed",
        "data/neo4j_data",
        "data/neo4j_import",
        "data/ollama",
        "backups",
    ]
    
    project_root = Path(__file__).parent.parent
    
    for directory in directories:
        dir_path = project_root / directory
        dir_path.mkdir(parents=True, exist_ok=True)
        
        # Crear __init__.py en paquetes Python
        if directory.startswith("src/") or directory.startswith("tests/"):
            init_file = dir_path / "__init__.py"
            if not init_file.exists():
                init_file.touch()
    
    print_success(f"Creados {len(directories)} directorios")

def generate_secret_key() -> str:
    """Genera una clave secreta segura."""
    return secrets.token_urlsafe(32)

def create_env_file():
    """Crea el archivo .env desde .env.example con valores seguros."""
    print_info("Verificando archivo .env...")
    
    project_root = Path(__file__).parent.parent
    env_file = project_root / ".env"
    env_example = project_root / ".env.example"
    
    if env_file.exists():
        print_warning(".env ya existe (no se sobrescribe)")
        return
    
    if env_example.exists():
        # Copiar .env.example a .env
        shutil.copy(env_example, env_file)
        
        # Generar SECRET_KEY aleatorio
        secret_key = generate_secret_key()
        
        # Leer y modificar el archivo
        content = env_file.read_text()
        content = content.replace(
            "SECRET_KEY=change_this_to_a_random_secret_key_minimum_32_characters",
            f"SECRET_KEY={secret_key}"
        )
        
        # Generar contraseña segura para Neo4j
        neo4j_password = secrets.token_urlsafe(24)
        content = content.replace(
            "NEO4J_PASSWORD=CHANGE_THIS",
            f"NEO4J_PASSWORD={neo4j_password}"
        )
        
        env_file.write_text(content)
        
        print_success(".env creado desde .env.example")
        print_success(f"SECRET_KEY generado aleatoriamente")
        print_success(f"Contraseña de Neo4j generada: {neo4j_password}")
        print_warning("⚠ IMPORTANTE: Guarda la contraseña de Neo4j en un lugar seguro")
        print_warning("⚠ IMPORTANTE: Edita .env y añade tus API keys")
    else:
        print_error(".env.example no encontrado")

def check_env_variables():
    """Verifica que las variables de entorno críticas estén configuradas."""
    print_info("Verificando variables de entorno...")
    
    try:
        from dotenv import load_dotenv
        load_dotenv()
        
        required_vars = [
            "FINNHUB_API_KEY",
            "NEO4J_PASSWORD",
        ]
        
        missing_vars = []
        for var in required_vars:
            if not os.getenv(var) or os.getenv(var) == f"your_{var.lower()}_here":
                missing_vars.append(var)
        
        if missing_vars:
            print_warning(f"Variables no configuradas: {', '.join(missing_vars)}")
            print_info("Edita el archivo .env con tus credenciales")
            return False
        else:
            print_success("Variables de entorno configuradas ✓")
            return True
            
    except ImportError:
        print_warning("python-dotenv no instalado aún")
        return False

def start_docker_services():
    """Inicia los servicios de Docker."""
    print_info("Iniciando servicios Docker...")
    
    project_root = Path(__file__).parent.parent
    
    try:
        subprocess.run(
            ["docker-compose", "up", "-d"],
            cwd=project_root,
            check=True
        )
        print_success("Servicios Docker iniciados ✓")
        print_info("Neo4j UI: http://localhost:7474")
        print_info("Ollama API: http://localhost:11434")
        return True
        
    except subprocess.CalledProcessError:
        # Intentar con 'docker compose'
        try:
            subprocess.run(
                ["docker", "compose", "up", "-d"],
                cwd=project_root,
                check=True
            )
            print_success("Servicios Docker iniciados ✓")
            return True
        except:
            print_error("Error al iniciar servicios Docker")
            return False

def create_sample_files():
    """Crea archivos de ejemplo para testing."""
    print_info("Creando archivos de ejemplo...")
    
    project_root = Path(__file__).parent.parent
    
    # Crear archivo de muestra para tests
    test_data_file = project_root / "tests/data/test_news_samples.json"
    if not test_data_file.exists():
        sample_data = """[
    {
        "title": "Apple Announces Strong Q4 Earnings",
        "summary": "Apple Inc. reported better-than-expected earnings...",
        "source": "Reuters",
        "published_date": "2024-01-15T10:30:00Z",
        "ticker": "AAPL"
    }
]"""
        test_data_file.write_text(sample_data)
        print_success("Archivo de test creado")

def main():
    """Función principal del script de setup."""
    print_header("SETUP INICIAL - FINANCIAL SENTIMENT GRAPHRAG")
    
    checks: List[Tuple[str, bool]] = []
    
    # 1. Verificar Python
    checks.append(("Python 3.11+", check_python_version()))
    
    # 2. Verificar Docker
    checks.append(("Docker", check_docker()))
    checks.append(("Docker Compose", check_docker_compose()))
    
    # 3. Crear estructura
    create_directory_structure()
    checks.append(("Estructura de directorios", True))
    
    # 4. Crear .env
    create_env_file()
    checks.append(("Archivo .env", True))
    
    # 5. Crear archivos de ejemplo
    create_sample_files()
    
    # Resumen
    print_header("RESUMEN DE VERIFICACIONES")
    
    all_passed = all(check[1] for check in checks)
    
    for check_name, passed in checks:
        if passed:
            print_success(f"{check_name}")
        else:
            print_error(f"{check_name}")
    
    print("\n")
    
    if all_passed:
        print_success("✓ Setup inicial completado exitosamente!")
        
        # Preguntar si iniciar Docker
        print("\n")
        response = input("¿Deseas iniciar los servicios Docker ahora? (s/n): ")
        
        if response.lower() in ['s', 'si', 'y', 'yes']:
            start_docker_services()
        
        print_header("PRÓXIMOS PASOS")
        print("1. Edita el archivo .env con tus API keys:")
        print("   - FINNHUB_API_KEY")
        print("   - ALPHA_VANTAGE_API_KEY")
        print("   - (Opcional) Configuración de email")
        print("\n2. Instala las dependencias:")
        print("   pip install -r requirements.txt")
        print("\n3. Descarga los modelos LLM:")
        print("   python scripts/download_models.py")
        print("\n4. Verifica la instalación:")
        print("   python main.py --help")
        
    else:
        print_error("✗ Setup incompleto. Revisa los errores anteriores.")
        sys.exit(1)

if __name__ == "__main__":
    main()
