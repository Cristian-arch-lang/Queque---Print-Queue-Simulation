"""
models.py
Clases del dominio: PrintTask y Printer.
"""

import random


# ---------------------------------------------------------------------------
# PrintTask
# ---------------------------------------------------------------------------

class PrintTask:
    """
    Representa un trabajo de impresión.

    Atributos
    ---------
    task_id   : identificador único del trabajo
    pages     : número de páginas a imprimir
    arrival   : segundo de simulación en que llegó a la cola
    start     : segundo en que comenzó a imprimirse (None mientras espera)
    end       : segundo en que terminó de imprimirse (None mientras imprime)
    """

    _counter = 0  # generador de IDs global

    def __init__(self, pages: int, arrival: int, task_id: str = None):
        if pages < 1:
            raise ValueError(f"El número de páginas debe ser >= 1, se recibió {pages}")
        if arrival < 0:
            raise ValueError(f"El tiempo de llegada debe ser >= 0, se recibió {arrival}")

        PrintTask._counter += 1
        self.task_id = task_id if task_id else f"T{PrintTask._counter:04d}"
        self.pages = pages
        self.arrival = arrival
        self.start: int | None = None
        self.end: int | None = None

    @classmethod
    def reset_counter(cls):
        cls._counter = 0

    # ------------------------------------------------------------------
    # Métricas calculadas
    # ------------------------------------------------------------------

    @property
    def wait_time(self) -> int | None:
        """Tiempo que esperó en la cola (segundos)."""
        if self.start is None:
            return None
        return self.start - self.arrival

    @property
    def processing_time(self) -> int | None:
        """Tiempo que tardó en imprimirse (segundos)."""
        if self.start is None or self.end is None:
            return None
        return self.end - self.start

    @property
    def total_time(self) -> int | None:
        """Tiempo total desde llegada hasta fin (espera + impresión)."""
        if self.end is None:
            return None
        return self.end - self.arrival

    def __repr__(self):
        return (f"PrintTask(id={self.task_id}, pages={self.pages}, "
                f"arrival={self.arrival}s, wait={self.wait_time}s)")


# ---------------------------------------------------------------------------
# Printer
# ---------------------------------------------------------------------------

class Printer:
    """
    Impresora que procesa un trabajo a la vez.

    Parámetros
    ----------
    pages_per_minute : velocidad de la impresora (páginas por minuto)
    name             : nombre de la impresora
    """

    def __init__(self, pages_per_minute: int = 10, name: str = "Impresora-1"):
        if pages_per_minute < 1:
            raise ValueError("pages_per_minute debe ser >= 1")
        self.pages_per_minute = pages_per_minute
        self.name = name
        self._current_task: PrintTask | None = None
        self._finish_time: int = 0   # segundo en que terminará el trabajo actual

    # ------------------------------------------------------------------
    # Estado
    # ------------------------------------------------------------------

    def is_busy(self, current_time: int) -> bool:
        """Retorna True si la impresora aún está ocupada en current_time."""
        return self._current_task is not None and current_time < self._finish_time

    def is_free(self, current_time: int) -> bool:
        return not self.is_busy(current_time)

    # ------------------------------------------------------------------
    # Operaciones
    # ------------------------------------------------------------------

    def start_task(self, task: PrintTask, current_time: int) -> int:
        """
        Comienza a imprimir 'task' en el segundo 'current_time'.
        Retorna el segundo en que terminará.
        """
        if self.is_busy(current_time):
            raise RuntimeError("La impresora está ocupada")

        seconds_needed = max(1, round((task.pages / self.pages_per_minute) * 60))
        task.start = current_time
        task.end = current_time + seconds_needed
        self._current_task = task
        self._finish_time = task.end
        return task.end

    def tick(self, current_time: int) -> PrintTask | None:
        """
        Avanza la simulación al segundo 'current_time'.
        Si el trabajo actual terminó, lo retorna y libera la impresora.
        """
        if self._current_task and current_time >= self._finish_time:
            finished = self._current_task
            self._current_task = None
            return finished
        return None

    def current_task(self) -> PrintTask | None:
        return self._current_task

    def __repr__(self):
        return f"Printer(name={self.name}, ppm={self.pages_per_minute})"


# ---------------------------------------------------------------------------
# Generador de trabajos aleatorios
# ---------------------------------------------------------------------------

def generate_random_tasks(
    total_seconds: int,
    arrival_probability: float = 0.25,
    min_pages: int = 1,
    max_pages: int = 20,
    seed: int | None = None,
) -> list[PrintTask]:
    """
    Genera una lista de PrintTask con llegadas aleatorias.

    Parámetros
    ----------
    total_seconds       : duración total de la simulación en segundos
    arrival_probability : probabilidad (0-1) de que llegue un trabajo cada segundo
    min_pages / max_pages: rango de páginas por trabajo
    seed                : semilla para reproducibilidad
    """
    if not (0.0 < arrival_probability <= 1.0):
        raise ValueError("arrival_probability debe estar en (0, 1]")
    if min_pages > max_pages:
        raise ValueError("min_pages no puede ser mayor que max_pages")

    rng = random.Random(seed)
    PrintTask.reset_counter()
    tasks = []

    for second in range(total_seconds):
        if rng.random() < arrival_probability:
            pages = rng.randint(min_pages, max_pages)
            tasks.append(PrintTask(pages=pages, arrival=second))

    return tasks
