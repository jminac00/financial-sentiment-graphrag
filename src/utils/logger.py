"""
Sistema de logging centralizado.
"""

import logging
import sys
from pathlib import Path
from typing import Optional
from src.config.settings import settings


class ColoredFormatter(logging.Formatter):
    """Formatter con colores para la consola"""
    
    COLORS = {
        'DEBUG': '\033[36m',     # Cyan
        'INFO': '\033[32m',      # Green
        'WARNING': '\033[33m',   # Yellow
        'ERROR': '\033[31m',     # Red
        'CRITICAL': '\033[35m',  # Magenta
    }
    RESET = '\033[0m'
    
    def format(self, record):
        # Intentar aplicar colores, si falla (Windows), usar sin colores
        try:
            log_color = self.COLORS.get(record.levelname, self.RESET)
            record.levelname = f"{log_color}{record.levelname}{self.RESET}"
        except:
            pass  # Si falla, usar sin colores
        
        return super().format(record)


def setup_logger(
    name: str,
    log_file: Optional[Path] = None,
    level: Optional[str] = None
) -> logging.Logger:
    """
    Configura y retorna un logger.
    
    Args:
        name: Nombre del logger
        log_file: Archivo de log (opcional, usa settings si no se especifica)
        level: Nivel de log (opcional, usa settings si no se especifica)
    
    Returns:
        Logger configurado
    """
    logger = logging.getLogger(name)
    
    # Evitar duplicar handlers
    if logger.handlers:
        return logger
    
    # Nivel de log
    log_level = level or settings.LOG_LEVEL
    logger.setLevel(getattr(logging, log_level.upper()))
    
    # Formato
    log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    date_format = '%Y-%m-%d %H:%M:%S'
    
    # Handler para consola (con colores)
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.DEBUG)
    # En Windows, intentar usar UTF-8
    try:
        if sys.platform == 'win32':
            # Reconfigurar stdout para UTF-8 (llamar solo si existe)
            reconfig = getattr(sys.stdout, "reconfigure", None)
            if reconfig is not None:
                reconfig(encoding="utf-8")
    except:
        pass  # Si falla, continuar con encoding por defecto
    
    console_formatter = ColoredFormatter(log_format, datefmt=date_format)
    console_handler.setFormatter(console_formatter)
    logger.addHandler(console_handler)
    
    # Handler para archivo
    file_path = log_file or settings.LOG_FILE
    file_path.parent.mkdir(parents=True, exist_ok=True)
    
    file_handler = logging.FileHandler(file_path, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(log_format, datefmt=date_format)
    file_handler.setFormatter(file_formatter)
    logger.addHandler(file_handler)
    
    return logger


# Logger por defecto del proyecto
logger = setup_logger("financial_sentiment")