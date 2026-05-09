"""
simulation.py
Motor de simulación de la cola de impresión.
Toda la lógica está aquí — completamente desacoplada de la interfaz.
"""

from queue_ds import Queue
from models import PrintTask, Printer


# ---------------------------------------------------------------------------
# Resultado de simulación
# ---------------------------------------------------------------------------

class SimulationResult:
    """Encapsula todas las métricas al final de la simulación."""

    def __init__(self):
        self.processed: list[PrintTask] = []   # trabajos completados
        self.total_seconds: int = 0            # duración de la simulación
        self.max_queue_size: int = 0           # máximo tamaño de la cola

    # ------------------------------------------------------------------
    # Métricas calculadas
    # ------------------------------------------------------------------

    @property
    def total_jobs(self) -> int:
        return len(self.processed)

    @property
    def avg_wait_time(self) -> float:
        if not self.processed:
            return 0.0
        return sum(t.wait_time for t in self.processed) / len(self.processed)

    @property
    def max_wait_task(self) -> PrintTask | None:
        if not self.processed:
            return None
        return max(self.processed, key=lambda t: t.wait_time)

    @property
    def total_pages(self) -> int:
        return sum(t.pages for t in self.processed)

    def summary(self) -> str:
        """Resumen en texto plano."""
        if not self.processed:
            return "No se procesaron trabajos en la simulación."

        mw = self.max_wait_task
        lines = [
            "=" * 50,
            "       RESULTADO DE LA SIMULACIÓN",
            "=" * 50,
            f"  Duración simulada      : {self.total_seconds} s",
            f"  Trabajos procesados    : {self.total_jobs}",
            f"  Páginas totales        : {self.total_pages}",
            f"  Espera promedio        : {self.avg_wait_time:.1f} s",
            f"  Mayor espera           : {mw.task_id} ({mw.wait_time} s, {mw.pages} pág.)",
            f"  Tamaño máx. de cola    : {self.max_queue_size}",
            "=" * 50,
        ]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Motor de simulación
# ---------------------------------------------------------------------------

class Simulation:
    """
    Simula la cola de impresión segundo a segundo.

    Uso típico
    ----------
    sim = Simulation(tasks, printer, total_seconds)
    result = sim.run()
    """

    def __init__(
        self,
        tasks: list[PrintTask],
        printer: Printer,
        total_seconds: int,
    ):
        if total_seconds < 1:
            raise ValueError("total_seconds debe ser >= 1")

        self.tasks = sorted(tasks, key=lambda t: t.arrival)   # orden de llegada
        self.printer = printer
        self.total_seconds = total_seconds

        # índice para iterar los trabajos por segundo de llegada
        self._task_index = 0

    def run(self, progress_callback=None) -> SimulationResult:
        """
        Ejecuta la simulación completa.

        progress_callback(second, queue_snapshot, event_log)
            Función opcional llamada cada segundo con el estado actual.
            Útil para actualizar una UI en tiempo real.

        Retorna SimulationResult con las métricas finales.
        """
        result = SimulationResult()
        result.total_seconds = self.total_seconds

        queue: Queue = Queue()

        for second in range(self.total_seconds):
            event_log: list[str] = []

            # 1. Verificar si el trabajo actual terminó
            finished = self.printer.tick(second)
            if finished:
                result.processed.append(finished)
                event_log.append(
                    f"[{second:>5}s] ✔ Terminado: {finished.task_id} "
                    f"({finished.pages} pág., esperó {finished.wait_time}s)"
                )

            # 2. Agregar trabajos que llegan en este segundo
            while (self._task_index < len(self.tasks)
                   and self.tasks[self._task_index].arrival == second):
                task = self.tasks[self._task_index]
                queue.enqueue(task)
                event_log.append(
                    f"[{second:>5}s] → Llegó: {task.task_id} ({task.pages} pág.)"
                )
                self._task_index += 1

            # 3. Si la impresora está libre y hay trabajos, asignar el siguiente
            if self.printer.is_free(second) and not queue.is_empty():
                next_task = queue.dequeue()
                finish_at = self.printer.start_task(next_task, second)
                event_log.append(
                    f"[{second:>5}s] 🖨  Imprimiendo: {next_task.task_id} "
                    f"({next_task.pages} pág.) — termina en {finish_at}s"
                )

            # 4. Actualizar tamaño máximo de cola
            current_q_size = queue.size()
            if current_q_size > result.max_queue_size:
                result.max_queue_size = current_q_size

            # 5. Notificar progreso (para la UI)
            if progress_callback:
                # Snapshot de la cola (solo IDs para no mutarla)
                snapshot = _queue_snapshot(queue)
                progress_callback(second, snapshot, event_log)

        # Finalizar trabajos que aún estaban en proceso al acabar la simulación
        if self.printer.current_task():
            task = self.printer.current_task()
            if task.end is None:
                task.end = self.total_seconds
            result.processed.append(task)

        return result


# ---------------------------------------------------------------------------
# Utilidades internas
# ---------------------------------------------------------------------------

def _queue_snapshot(q: Queue) -> list[str]:
    """Retorna lista de task_ids en la cola sin modificarla."""
    items = []
    current = q._head
    while current:
        items.append(current.data.task_id)
        current = current.next
    return items
