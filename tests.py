"""
tests.py  –  Pruebas unitarias para la simulación de cola de impresión.
Ejecutar: python tests.py  (o  python -m pytest tests.py -v)
"""

import sys
import unittest

from queue_ds import Queue
from models import PrintTask, Printer, generate_random_tasks
from simulation import Simulation, SimulationResult


# ============================================================
#  Tests: Queue
# ============================================================
class TestQueue(unittest.TestCase):

    def test_empty_on_creation(self):
        q = Queue()
        self.assertTrue(q.is_empty())
        self.assertEqual(q.size(), 0)

    def test_enqueue_increases_size(self):
        q = Queue()
        q.enqueue("a")
        q.enqueue("b")
        self.assertEqual(q.size(), 2)

    def test_fifo_order(self):
        """Los elementos deben salir en el mismo orden que entraron (FIFO)."""
        q = Queue()
        items = [10, 20, 30, 40, 50]
        for i in items:
            q.enqueue(i)
        result = []
        while not q.is_empty():
            result.append(q.dequeue())
        self.assertEqual(result, items)

    def test_dequeue_empty_raises(self):
        q = Queue()
        with self.assertRaises(IndexError):
            q.dequeue()

    def test_peek_does_not_remove(self):
        q = Queue()
        q.enqueue("x")
        self.assertEqual(q.peek(), "x")
        self.assertEqual(q.size(), 1)

    def test_peek_empty_raises(self):
        q = Queue()
        with self.assertRaises(IndexError):
            q.peek()

    def test_clear(self):
        q = Queue()
        for i in range(5):
            q.enqueue(i)
        q.clear()
        self.assertTrue(q.is_empty())
        self.assertEqual(len(q), 0)

    def test_len_magic_method(self):
        q = Queue()
        for i in range(7):
            q.enqueue(i)
        self.assertEqual(len(q), 7)

    def test_single_element(self):
        q = Queue()
        q.enqueue("solo")
        self.assertEqual(q.dequeue(), "solo")
        self.assertTrue(q.is_empty())


# ============================================================
#  Tests: PrintTask
# ============================================================
class TestPrintTask(unittest.TestCase):

    def setUp(self):
        PrintTask.reset_counter()

    def test_creation_valid(self):
        t = PrintTask(pages=5, arrival=10)
        self.assertEqual(t.pages, 5)
        self.assertEqual(t.arrival, 10)
        self.assertIsNone(t.start)
        self.assertIsNone(t.end)

    def test_invalid_pages(self):
        with self.assertRaises(ValueError):
            PrintTask(pages=0, arrival=0)
        with self.assertRaises(ValueError):
            PrintTask(pages=-3, arrival=0)

    def test_invalid_arrival(self):
        with self.assertRaises(ValueError):
            PrintTask(pages=1, arrival=-1)

    def test_wait_time_none_before_start(self):
        t = PrintTask(pages=3, arrival=5)
        self.assertIsNone(t.wait_time)

    def test_wait_time_calculated(self):
        t = PrintTask(pages=3, arrival=5)
        t.start = 15
        t.end   = 30
        self.assertEqual(t.wait_time, 10)      # 15 - 5
        self.assertEqual(t.processing_time, 15) # 30 - 15
        self.assertEqual(t.total_time, 25)      # 30 - 5

    def test_auto_id_generation(self):
        t1 = PrintTask(pages=1, arrival=0)
        t2 = PrintTask(pages=2, arrival=0)
        self.assertNotEqual(t1.task_id, t2.task_id)

    def test_custom_id(self):
        t = PrintTask(pages=1, arrival=0, task_id="CUSTOM-01")
        self.assertEqual(t.task_id, "CUSTOM-01")


# ============================================================
#  Tests: Printer
# ============================================================
class TestPrinter(unittest.TestCase):

    def test_initially_free(self):
        p = Printer(pages_per_minute=10)
        self.assertTrue(p.is_free(0))
        self.assertFalse(p.is_busy(0))

    def test_start_task_makes_busy(self):
        p = Printer(pages_per_minute=10)
        PrintTask.reset_counter()
        t = PrintTask(pages=10, arrival=0)
        p.start_task(t, 0)
        self.assertTrue(p.is_busy(0))

    def test_finish_time_correct(self):
        """10 pág a 10 ppm → 60 segundos."""
        p = Printer(pages_per_minute=10)
        PrintTask.reset_counter()
        t = PrintTask(pages=10, arrival=0)
        finish = p.start_task(t, 0)
        self.assertEqual(finish, 60)

    def test_tick_returns_none_while_busy(self):
        p = Printer(pages_per_minute=10)
        PrintTask.reset_counter()
        t = PrintTask(pages=10, arrival=0)
        p.start_task(t, 0)
        self.assertIsNone(p.tick(30))   # aún en proceso

    def test_tick_returns_task_when_done(self):
        p = Printer(pages_per_minute=10)
        PrintTask.reset_counter()
        t = PrintTask(pages=10, arrival=0)
        p.start_task(t, 0)
        finished = p.tick(60)
        self.assertIsNotNone(finished)
        self.assertEqual(finished.task_id, t.task_id)
        self.assertTrue(p.is_free(60))

    def test_start_busy_raises(self):
        p = Printer(pages_per_minute=10)
        PrintTask.reset_counter()
        t1 = PrintTask(pages=10, arrival=0)
        t2 = PrintTask(pages=5, arrival=0)
        p.start_task(t1, 0)
        with self.assertRaises(RuntimeError):
            p.start_task(t2, 0)

    def test_invalid_ppm(self):
        with self.assertRaises(ValueError):
            Printer(pages_per_minute=0)


# ============================================================
#  Tests: Simulation + métricas
# ============================================================
class TestSimulation(unittest.TestCase):

    def setUp(self):
        PrintTask.reset_counter()

    def test_empty_simulation(self):
        """Sin trabajos → resultado vacío, no error."""
        p = Printer(pages_per_minute=10)
        sim = Simulation([], p, 60)
        result = sim.run()
        self.assertEqual(result.total_jobs, 0)
        self.assertEqual(result.avg_wait_time, 0.0)
        self.assertIsNone(result.max_wait_task)

    def test_single_task(self):
        PrintTask.reset_counter()
        task = PrintTask(pages=5, arrival=0)
        p = Printer(pages_per_minute=10)
        sim = Simulation([task], p, 60)
        result = sim.run()
        self.assertEqual(result.total_jobs, 1)
        self.assertEqual(result.avg_wait_time, 0.0)  # llega en 0, comienza en 0

    def test_fifo_processing_order(self):
        """Los trabajos deben procesarse en orden de llegada."""
        PrintTask.reset_counter()
        t1 = PrintTask(pages=1, arrival=0)
        t2 = PrintTask(pages=1, arrival=1)
        t3 = PrintTask(pages=1, arrival=2)
        p = Printer(pages_per_minute=60)  # 1 pág = 1 s
        sim = Simulation([t1, t2, t3], p, 30)
        result = sim.run()
        ids = [t.task_id for t in result.processed]
        self.assertEqual(ids, sorted(ids))  # FIFO → IDs en orden ascendente

    def test_avg_wait_time(self):
        PrintTask.reset_counter()
        # Con 60 ppm, cada página tarda 1 segundo
        t1 = PrintTask(pages=5, arrival=0)   # espera 0s
        t2 = PrintTask(pages=5, arrival=0)   # espera 5s (t1 termina en seg 5)
        p = Printer(pages_per_minute=60)
        sim = Simulation([t1, t2], p, 30)
        result = sim.run()
        self.assertEqual(result.total_jobs, 2)
        self.assertAlmostEqual(result.avg_wait_time, 2.5, delta=1)

    def test_max_queue_size(self):
        PrintTask.reset_counter()
        # Muchos trabajos llegan al mismo tiempo → la cola crece
        tasks = [PrintTask(pages=10, arrival=0) for _ in range(5)]
        p = Printer(pages_per_minute=10)  # lenta
        sim = Simulation(tasks, p, 300)
        result = sim.run()
        self.assertGreater(result.max_queue_size, 0)

    def test_invalid_total_seconds(self):
        p = Printer()
        with self.assertRaises(ValueError):
            Simulation([], p, 0)

    def test_random_generation(self):
        """Misma semilla → mismos trabajos."""
        t1 = generate_random_tasks(100, 0.3, seed=42)
        t2 = generate_random_tasks(100, 0.3, seed=42)
        self.assertEqual(len(t1), len(t2))
        for a, b in zip(t1, t2):
            self.assertEqual(a.pages, b.pages)
            self.assertEqual(a.arrival, b.arrival)

    def test_metrics_max_wait_task(self):
        PrintTask.reset_counter()
        t1 = PrintTask(pages=1, arrival=0)
        t2 = PrintTask(pages=20, arrival=0)  # t2 espera más (t1 va primero)
        p = Printer(pages_per_minute=60)
        sim = Simulation([t1, t2], p, 120)
        result = sim.run()
        self.assertIsNotNone(result.max_wait_task)
        self.assertGreater(result.max_wait_task.wait_time, 0)


# ============================================================
#  Runner
# ============================================================
if __name__ == "__main__":
    loader  = unittest.TestLoader()
    suite   = loader.loadTestsFromModule(sys.modules[__name__])
    runner  = unittest.TextTestRunner(verbosity=2)
    result  = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
