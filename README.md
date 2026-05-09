# 🖨 Simulador de Cola de Impresión

Simulación de una cola de impresión implementada en Python con interfaz gráfica Tkinter.

## Estructura del proyecto

```
print_queue_sim/
├── queue_ds.py      # Clase Queue (lista enlazada propia)
├── models.py        # Clases PrintTask y Printer
├── simulation.py    # Motor de simulación (lógica pura)
├── app.py           # Interfaz gráfica Tkinter
├── tests.py         # Pruebas unitarias
└── README.md
```

## Requisitos

- Python 3.10 o superior
- Tkinter (viene incluido con Python en Windows)

> No se requieren librerías externas.

## Cómo ejecutar

### Interfaz gráfica
```bash
python app.py
```

### Pruebas unitarias
```bash
python tests.py
```

## Clases implementadas

| Clase | Archivo | Descripción |
|-------|---------|-------------|
| `Node` | `queue_ds.py` | Nodo interno de la lista enlazada |
| `Queue` | `queue_ds.py` | Cola FIFO con enqueue/dequeue O(1) |
| `PrintTask` | `models.py` | Trabajo de impresión con métricas |
| `Printer` | `models.py` | Impresora que procesa un trabajo a la vez |
| `Simulation` | `simulation.py` | Motor de simulación segundo a segundo |
| `SimulationResult` | `simulation.py` | Resultado y métricas finales |
| `App` | `app.py` | Interfaz gráfica Tkinter |

## Métricas calculadas

- Total de trabajos procesados
- Tiempo promedio de espera
- Trabajo con mayor tiempo de espera
- Tamaño máximo alcanzado por la cola
- Total de páginas impresas

## Parámetros configurables

| Parámetro | Descripción | Default |
|-----------|-------------|---------|
| Duración (s) | Segundos simulados | 300 |
| Velocidad (ppm) | Páginas por minuto | 10 |
| Prob. llegada | Probabilidad de llegada por segundo | 0.20 |
| Páginas mín/máx | Rango de páginas por trabajo | 1 – 20 |
| Semilla | Semilla aleatoria para reproducibilidad | aleatorio |
