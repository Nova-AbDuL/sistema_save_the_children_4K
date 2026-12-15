# Lo que el controlador le devuelve a la vista
from dataclasses import dataclass, field


@dataclass
class Respuesta:
    ok: bool
    titulo: str = ""
    mensaje: str = ""
    tipo: str = "aviso"
    datos: object = None
    errores: dict = field(default_factory=dict)
