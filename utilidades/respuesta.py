# Lo que el controlador le devuelve a la vista
# La vista solo muestra lo que dice el controlador

from dataclasses import dataclass, field


@dataclass
class Respuesta:
    ok: bool  # True si salió bien
    titulo: str = ""  # título del mensaje
    mensaje: str = ""  # texto del mensaje
    tipo: str = "aviso"  # aviso, error o info
    datos: object = None  # datos extra
    errores: dict = field(default_factory=dict)  # errores de cada campo
