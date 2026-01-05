"""
Descarga los modelos requeridos de Ollama para desarrollo y produccion.
"""

import os
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Tuple

try:
    from dotenv import load_dotenv
except ImportError:  # Fallback si no esta instalado
    load_dotenv = None


class Colors:
    HEADER = "\033[95m"
    OKBLUE = "\033[94m"
    OKCYAN = "\033[96m"
    OKGREEN = "\033[92m"
    WARNING = "\033[93m"
    FAIL = "\033[91m"
    ENDC = "\033[0m"
    BOLD = "\033[1m"


def print_header(text: str) -> None:
    print(f"\n{Colors.HEADER}{Colors.BOLD}{'=' * 60}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{text.center(60)}{Colors.ENDC}")
    print(f"{Colors.HEADER}{Colors.BOLD}{'=' * 60}{Colors.ENDC}\n")


def print_success(text: str) -> None:
    print(f"{Colors.OKGREEN}[OK]{Colors.ENDC} {text}")


def print_error(text: str) -> None:
    print(f"{Colors.FAIL}[ERROR]{Colors.ENDC} {text}")


def print_warning(text: str) -> None:
    print(f"{Colors.WARNING}[WARN]{Colors.ENDC} {text}")


def print_info(text: str) -> None:
    print(f"{Colors.OKCYAN}[INFO]{Colors.ENDC} {text}")


def load_environment() -> None:
    """Carga el archivo .env si python-dotenv esta disponible."""
    if load_dotenv is None:
        print_warning("python-dotenv no esta instalado; se omite carga de .env")
        return

    project_root = Path(__file__).parent.parent
    env_path = project_root / ".env"

    if env_path.exists():
        load_dotenv(env_path)
        print_success("Variables de entorno cargadas desde .env")
    else:
        print_warning("No se encontro .env; se usaran valores por defecto")


def get_models_to_download() -> List[Tuple[str, str]]:
    """Obtiene la lista de modelos a descargar (nombre legible, modelo)."""
    defaults: Dict[str, str] = {
        "Entidad DEV": "llama3.2:3b",
        "Sentimiento DEV": "llama3.2:3b",
        "Eventos DEV": "llama3.2:3b",
        "Entidad PROD": "mistral:7b",
        "Sentimiento PROD": "llama3.1:8b",
        "Eventos PROD": "mistral:7b",
        "Embedding": "nomic-embed-text",
    }

    mapping = {
        "Entidad DEV": os.getenv("OLLAMA_MODEL_ENTITY_DEV"),
        "Sentimiento DEV": os.getenv("OLLAMA_MODEL_SENTIMENT_DEV"),
        "Eventos DEV": os.getenv("OLLAMA_MODEL_EVENT_DEV"),
        "Entidad PROD": os.getenv("OLLAMA_MODEL_ENTITY_PROD"),
        "Sentimiento PROD": os.getenv("OLLAMA_MODEL_SENTIMENT_PROD"),
        "Eventos PROD": os.getenv("OLLAMA_MODEL_EVENT_PROD"),
        "Embedding": os.getenv("OLLAMA_MODEL_EMBEDDING"),
    }

    final: List[Tuple[str, str]] = []
    seen = set()

    for friendly_name, value in mapping.items():
        model_name = value or defaults[friendly_name]
        if not model_name:
            print_warning(f"Modelo no definido para {friendly_name}, se omite")
            continue
        if model_name in seen:
            continue  # evita descargas duplicadas
        seen.add(model_name)
        final.append((friendly_name, model_name))

    return final


def run_command(command: List[str], env: Dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        command,
        capture_output=True,
        text=True,
        env=env,
    )


def check_ollama_cli() -> bool:
    print_info("Verificando que Ollama CLI este instalada...")
    result = run_command(["ollama", "--version"])
    if result.returncode == 0:
        print_success(result.stdout.strip() or "Ollama CLI detectada")
        return True

    print_error("Ollama CLI no esta disponible. Instalala o usa el contenedor Docker.")
    return False


def check_ollama_service(env: Dict[str, str]) -> bool:
    print_info("Verificando que el servicio de Ollama este corriendo...")
    result = run_command(["ollama", "list"], env=env)
    if result.returncode == 0:
        print_success("Servicio Ollama accesible")
        return True

    print_error("No se pudo contactar con Ollama. Asegurate de que el contenedor o servicio este activo.")
    if result.stderr:
        print_warning(result.stderr.strip())
    return False


def pull_model(model: str, env: Dict[str, str]) -> bool:
    print_info(f"Descargando modelo: {model} ...")
    result = run_command(["ollama", "pull", model], env=env)

    if result.returncode == 0:
        print_success(f"Modelo '{model}' descargado correctamente")
        return True

    print_error(f"Fallo al descargar '{model}'")
    if result.stderr:
        print_warning(result.stderr.strip())
    return False


def main() -> None:
    print_header("DESCARGA DE MODELOS OLLAMA")

    load_environment()
    env = os.environ.copy()
    ollama_host = env.get("OLLAMA_HOST")
    if ollama_host:
        print_info(f"Usando OLLAMA_HOST={ollama_host}")

    if not check_ollama_cli():
        sys.exit(1)

    models = get_models_to_download()
    if not models:
        print_error("No se encontraron modelos para descargar")
        sys.exit(1)

    if not check_ollama_service(env):
        print_warning("Inicia el contenedor con 'docker-compose up -d ollama' y reintenta.")
        sys.exit(1)

    print_info("Modelos a descargar:")
    for friendly, model in models:
        print(f"  - {friendly}: {model}")

    failures = []
    for _, model in models:
        if not pull_model(model, env):
            failures.append(model)

    print_header("RESUMEN")
    if not failures:
        print_success(f"Todos los modelos descargados: {', '.join(m for _, m in models)}")
        sys.exit(0)

    print_warning("Algunos modelos no se descargaron correctamente:")
    for model in failures:
        print(f"  - {model}")
    sys.exit(1)


if __name__ == "__main__":
    main()
