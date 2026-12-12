# Planificación multiobjetivo de rutas de drones

Comparación de ramificación y poda (BB), construcción geométrica (Geo) y recocido simulado (SA). Python 3.13.7 en Windows 11. Se recomienda un entorno virtual. Desde esta carpeta, instalar una vez y ejecutar con el mismo intérprete.

```powershell
python -m pip install -r requirements.txt
python run.py
```

El comando genera las cuatro instancias de la memoria y ejecuta los tres métodos con cinco repeticiones por mapa. Cada ejecución crea una carpeta nueva en `runs` con los datos de entrada, las 60 mediciones en JSON, las tablas CSV y los gráficos PNG. Los tiempos y la memoria pueden variar entre equipos.

## Organización del código

| Método | Implementación |
| --- | --- |
| Ramificación y poda | `exact_bb/branch_and_bound.py` |
| Heurística geométrica | `geo_heuristic/geometrico.py` |
| Recocido simulado | `metaheuristic/recocido.py` |

Los módulos comunes están junto a `run.py`. Para ejecutar las pruebas, realizar una comprobación rápida o seleccionar un mapa concreto se pueden utilizar los siguientes comandos.

```powershell
python run.py --test
python run.py --quick
python generate.py
python run.py --instance data/n10.json
python run.py --help
```

La ejecución normal genera los mapas en memoria. El comando opcional `python generate.py` crea además los cuatro archivos independientes en `data` y reemplaza los del mismo nombre. Para reconstruir las figuras sin repetir un experimento, utilizar `python run.py --analyze` seguido de la ruta del resultado en `runs`.

Con --resume seguido de la ruta de una campaña interrumpida se reutilizan su configuración y sus mapas, omitiendo los registros terminados. Mantener el mismo código al reanudar. Un error del proceso queda en un fichero .err. La opción --quick usa una réplica, 5000 nodos y 200 pasos por cadena. Con --nodes 0 se agota el árbol, recomendable solo para mapas pequeños.

## Entrada

El ejemplo data/n10.json documenta la estructura. hub identifica la base. deliveries y stations son listas disjuntas de identificadores únicos de texto. Se admite una lista de estaciones vacía. coordinates asigna a cada nodo un par de enteros distintos de los demás pares. polygons contiene uno o más polígonos simples con vértices enteros en orden perimetral, sin repetir el inicial. Ni los puntos ni las aristas pueden tocar las zonas cerradas. capacity y energy_per_unit son positivos. Los campos informativos seed y unit no cambian el cálculo. La ciudad sintética usa unidades de 100 m, origen cartesiano y consumo unitario. La secuencia pseudoaleatoria con semilla 2212 añade destinos progresivamente en [5,95]². Se rechazan coincidencias y puntos en las zonas.

## Modelo y ejecución

Cada arco visible guarda longitud, riesgo 1/(1+separación mínima) y consumo. Se redondean por arco a enteros en escala 10¹² para evitar que el orden de suma altere la dominancia. En los triples value se dividen las dos primeras componentes por esa escala. La tercera cuenta paradas. Cada estación llena la batería. Entre dos entregas se prohíbe repetir estación porque el ciclo consume recursos sin mejorar el estado. Se valida el regreso. El primer frente mantiene una ruta por triple y minimiza las tres componentes.

- exact_bb explora en profundidad por longitud creciente. La clave de las etiquetas contiene posición, máscara de pendientes y estaciones usadas desde la última entrega. Solo se descarta un prefijo si otro permite las mismas continuaciones con carga al menos igual y costes iguales o menores, o si un testigo cubre la cota optimista de salidas. Se distinguen cortes con y sin rutas, frente certificado e inviabilidad probada.
- geo_heuristic combina energía relativa, riesgo y parada. Usa cuatro ponderaciones, perturbación uniforme y retroceso limitado. Cada réplica intenta 32 construcciones de hasta 300 expansiones.
- metaheuristic incluye su propia inicialización Geo con la misma semilla, seguida de cuatro cadenas de 4000 propuestas. El archivo recoge incluso candidatas válidas rechazadas por la cadena. Se usan intercambio, reubicación, inversión, inserción o eliminación de estaciones.
- model contiene geometría, simulación y archivo. analyze vuelve a calcular los costes desde las coordenadas y comprueba huellas, claves y no dominancia. metrics calcula el volumen por barrido y la distancia media entre pares. plots dibuja la unión filtrada por método y mapa y los indicadores medios con desviación típica muestral.

## Lectura de resultados

config.json fija entorno y presupuesto. Cada nN_METODO_REPLICA.json incluye semilla, estadísticas, tiempo del grafo y del algoritmo por separado, máximo del conjunto de trabajo del proceso hasta terminar el cálculo en MiB y rutas. En Windows se usa peak_wset. En Linux y macOS se consulta ru_maxrss. El pico incluye intérprete y grafo. Las figuras y la comprobación posterior quedan fuera.

replicas.csv contiene las observaciones y summary.csv sus medias, desviaciones (_sd), máximo de memoria (peak), éxitos y número de réplicas con pares (pairs_runs). Una celda vacía indica estadístico indefinido. bounds.json guarda los extremos por mapa de todos los frentes individuales, en escala entera. Se normaliza cada componente a [0,1], cero si es constante, y se mide la unión de cajas hasta (1.1,1.1,1.1). Frente vacío equivale a volumen cero. La diversidad exige dos triples distintos. Comparar métodos en el mismo mapa. Los cortes de BB no prueban optimalidad. En pareto.png los símbolos representan métodos y los colores indican recargas según legend.png.
